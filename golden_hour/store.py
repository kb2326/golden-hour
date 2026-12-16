"""SQLite: one row per case, plus an append-only audit log with IDs masked."""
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
            create table if not exists audit(n integer primary key, at text, case_id text, event text, detail text);""")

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
