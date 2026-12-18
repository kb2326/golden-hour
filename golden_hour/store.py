"""SQLite: one row per case, an append-only audit log with IDs masked, and the AI call log (no text)."""
import re
import sqlite3
import threading
from contextlib import contextmanager

from . import money
from .models import CaseFile


def mask(text: str) -> str:
    text = re.sub(r"[\w.\-]+@[\w.\-]+", "***@***", text)
    return re.sub(r"\d{6,}", lambda m: "*" * (len(m.group()) - 2) + m.group()[-2:], re.sub(r"(?<=\d)[ \-](?=\d)", "", text))


class Store:
    def __init__(self, path: str):
        self.path, self.db = path, sqlite3.connect(path, check_same_thread=False)
        self.lock = threading.RLock()
        self.db.executescript("""create table if not exists cases(id text primary key, body text not null);
            create table if not exists audit(n integer primary key, at text, case_id text, event text, detail text);
            create table if not exists ai_calls(n integer primary key, at text, case_ref text, job text, operation text,
                provider text, model text, prompt_version text, duration_ms integer, ok integer, error_type text,
                input_tokens integer, output_tokens integer, check_result text);""")

    def get(self, case_id: str) -> CaseFile | None:
        with self.lock:
            row = self.db.execute("select body from cases where id=?", (case_id,)).fetchone()
        return CaseFile.model_validate_json(row[0]) if row else None

    def save(self, case: CaseFile) -> None:
        with self.lock, self.db:
            self.db.execute("insert or replace into cases values(?,?)", (case.id, case.model_dump_json()))

    @contextmanager
    def edit(self, case_id: str):
        """Load, change and save one case without losing a change made at the same time."""
        with self.lock:
            case = self.get(case_id)
            yield case
            if case:
                self.save(case)

    def log(self, case_id: str, event: str, detail: str = "") -> None:
        with self.lock, self.db:
            self.db.execute("insert into audit(at,case_id,event,detail) values(?,?,?,?)",
                            (money.now().isoformat(timespec="seconds"), case_id, event, mask(detail)))

    def events(self, case_id: str) -> list[tuple[str, str]]:
        with self.lock:
            return self.db.execute("select event, detail from audit where case_id=? order by n", (case_id,)).fetchall()

    CALL = ("case_ref", "job", "operation", "provider", "model", "prompt_version", "duration_ms", "ok", "error_type",
            "input_tokens", "output_tokens", "check_result")

    def record_call(self, **row) -> None:
        values = [money.now().isoformat(timespec="seconds"), *(row.get(k) for k in self.CALL)]
        with self.lock, self.db:
            self.db.execute(f"insert into ai_calls(at,{','.join(self.CALL)}) values({','.join('?' * len(values))})", values)

    def calls(self, limit: int = 2000) -> list[dict]:
        """Newest first."""
        with self.lock:
            cur = self.db.execute("select * from ai_calls order by n desc limit ?", (limit,))
            names = [c[0] for c in cur.description]
            return [dict(zip(names, r)) for r in cur.fetchall()]

    def working_ids(self) -> list[str]:
        """Cases where the agent was part-way through when the server stopped."""
        with self.lock:
            return [r[0] for r in self.db.execute("select id from cases where json_extract(body, '$.follow.state') = 'working'")]

    def count_cases(self) -> int:
        with self.lock:
            return self.db.execute("select count(*) from cases").fetchone()[0]
