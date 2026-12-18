"""The LangGraph wiring: pausing, resuming after a restart, and failing safely. The rules are tested in test_agent.py."""
import sqlite3
import threading

import pytest

from golden_hour import agent
from golden_hour.adapters.fakes import FakeAI
from golden_hour.flow import CaseFlow
from golden_hour.models import Letter
from golden_hour.ports import ProviderError
from golden_hour.store import Store
from tests.test_agent import FULL, NOW, case, kinds


def flow(path, *names, ai=None):
    store = Store(str(path))
    ai = ai or FakeAI(actions=[(n, {}) for n in names])
    return CaseFlow(store, ai, lambda: NOW), store, ai


def test_it_pauses_for_the_user_and_continues_after_a_restart(tmp_path):
    db = tmp_path / "a.db"
    f, store, _ = flow(db, *FULL)
    store.save(case())
    f.run("c")
    assert f.paused("c") and store.get("c").follow.state == "waiting"

    f, store, ai = flow(db)  # a new process, days later: nothing in memory
    assert f.paused("c")
    assert f.answer("c", "refund_request", True) and f.paused("c")  # one paper is still waiting
    assert f.answer("c", "attach_to_claim", False)
    got = store.get("c").follow
    assert {p.kind: p.status for p in got.proposals} == {"refund_request": "approved", "attach_to_claim": "declined"}
    assert got.state == "done" and not f.paused("c") and ai.calls == []  # the AI is not asked again


def test_same_answer_twice_counts_once(tmp_path):
    f, store, _ = flow(tmp_path / "a.db", *FULL)
    store.save(case())
    f.run("c")
    assert f.answer("c", "refund_request", True) is True
    assert f.answer("c", "refund_request", False) is False
    assert store.get("c").follow.proposals[1].status == "approved"


def test_ai_failure_keeps_finished_steps_and_can_continue(tmp_path):
    class Flaky(FakeAI):
        def pick_step(self, messages, tools):
            if len(self.offered) == 2 and "down" not in self.fail:
                self.fail.add("down")
                raise ProviderError("The AI service did not answer.")
            return super().pick_step(messages, tools)
    f, store, ai = flow(tmp_path / "a.db", ai=Flaky(actions=[(n, {}) for n in FULL]))
    store.save(case())
    with pytest.raises(ProviderError):
        f.run("c")
    assert [s.tool for s in store.get("c").follow.steps] == list(FULL[:2]) and store.get("c").follow.state == "working"
    f.run("c")
    assert [s.tool for s in store.get("c").follow.steps] == list(FULL[:5]) and f.paused("c")


def test_a_step_that_runs_again_after_a_crash_makes_no_second_paper(tmp_path):
    """The case is saved, then the server dies before LangGraph notes it. On restart the same step runs again."""
    f, store, _ = flow(tmp_path / "a.db")
    store.save(case())
    for _ in range(2):
        with store.edit("c") as c:
            agent.act(c, "check_frozen_money", NOW)
    for _ in range(2):
        with store.edit("c") as c:
            agent.act(c, "prepare_refund_request", NOW)
    assert kinds(store.get("c")) == ["refund_request"]


def test_new_letter_while_waiting_starts_a_new_round(tmp_path):
    f, store, ai = flow(tmp_path / "a.db", *FULL)
    store.save(case())
    f.run("c")
    with store.edit("c") as c:
        agent.receive(c, Letter(sender="insurer", outcome="needs_document"), day=30)
    f.reset("c")
    ai.actions = [(n, {}) for n in FULL[:3]] + [("finish", {})]
    f.run("c")
    got = store.get("c").follow
    assert got.day == 30 and len(got.steps) == 3 and len(got.proposals) == 2 and f.paused("c")


def test_two_runs_at_once_do_not_repeat_steps(tmp_path):
    gate = threading.Event()

    class Slow(FakeAI):
        def pick_step(self, messages, tools):
            gate.wait(5)
            return super().pick_step(messages, tools)
    f, store, ai = flow(tmp_path / "a.db", ai=Slow(actions=[(n, {}) for n in FULL]))
    store.save(case())
    first = threading.Thread(target=f.run, args=("c",))
    first.start()
    while not f.running("c"):
        pass
    f.run("c")  # returns at once: the case is already being worked on
    gate.set()
    first.join(10)
    assert [s.tool for s in store.get("c").follow.steps] == list(FULL[:5])


def test_saved_position_holds_no_personal_data(tmp_path):
    db = tmp_path / "a.db"
    f, store, _ = flow(db, *FULL)
    store.save(case())
    f.run("c")
    con = sqlite3.connect(db)
    tables = [t for (t,) in con.execute("select name from sqlite_master where type='table'") if t not in ("cases", "audit")]
    saved = b" ".join(str(row).encode() for t in tables for row in con.execute(f"select * from {t}"))
    assert len(tables) >= 2 and b"635099887766" not in saved and b"fakebank" not in saved and b"Help Desk" not in saved
    f.answer("c", "refund_request", True), f.answer("c", "attach_to_claim", True)
    assert sum(con.execute(f"select count(*) from {t}").fetchone()[0] for t in tables) == 0  # cleaned up when done


def test_a_server_stop_mid_run_is_finished_when_the_server_starts_again(tmp_path):
    class Crash(FakeAI):
        def pick_step(self, messages, tools):
            if len(self.offered) == 2:
                raise RuntimeError("the server stopped")
            return super().pick_step(messages, tools)
    db = tmp_path / "a.db"
    f, store, _ = flow(db, ai=Crash(actions=[(n, {}) for n in FULL]))
    store.save(case())
    with pytest.raises(RuntimeError):
        f.run("c")
    assert store.get("c").follow.state == "working" and len(store.get("c").follow.steps) == 2

    f, store, ai = flow(db, *FULL[2:])  # the new server
    assert f.resume_stuck() == ["c"]
    got = store.get("c").follow
    assert got.state == "waiting" and kinds(store.get("c")) == ["attach_to_claim", "refund_request"]
    assert [s.tool for s in got.steps] == list(FULL[:-1])  # nothing done twice
    assert f.resume_stuck() == []  # nothing left part-way


def test_one_broken_case_does_not_stop_the_others_resuming(tmp_path):
    f, store, _ = flow(tmp_path / "a.db", ai=FakeAI(fail={"pick_step"}))
    store.save(case())
    assert f.resume_stuck() == [] and store.get("c").follow.state == "working"  # left for a person to see
