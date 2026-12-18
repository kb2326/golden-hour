"""The agent as a LangGraph graph:  choose -> act -> (choose again | ask_user | end).

LangGraph keeps the position (case id and chosen step) and pauses for the user, for days if needed. The case itself
stays in our own table, so there is one true copy and no personal data in LangGraph's tables. Any node may run twice
after a crash, so each one reads the case fresh and is safe to repeat.
"""
import sqlite3
import threading
from contextlib import contextmanager
from typing import TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

import logging

from . import agent, money, observe
from .ports import AI
from .store import Store


log = logging.getLogger(__name__)


class Position(TypedDict, total=False):
    case_id: str
    choice: str


class CaseFlow:
    def __init__(self, store: Store, ai: AI, now=money.now):
        self.store, self.ai, self.now = store, ai, now
        self.saver = SqliteSaver(sqlite3.connect(store.path, check_same_thread=False))
        self._busy, self._guard = {}, threading.Lock()
        g = StateGraph(Position)
        g.add_node("choose", self._choose)
        g.add_node("act", self._act)
        g.add_node("ask_user", self._ask_user)
        g.add_conditional_edges(START, self._next, ["choose", "ask_user", END])
        g.add_edge("choose", "act")
        g.add_conditional_edges("act", self._next, ["choose", "ask_user", END])
        g.add_conditional_edges("ask_user", self._next, ["choose", "ask_user", END])
        self.graph = g.compile(checkpointer=self.saver)

    # ---- nodes
    def _choose(self, at: Position) -> Position:
        with observe.case(at["case_id"]):
            return {"choice": agent.choose(self.store.get(at["case_id"]), self.ai)}

    def _act(self, at: Position) -> Position:
        with self.store.edit(at["case_id"]) as case:
            step = agent.act(case, at["choice"], self.now())
        if step:
            self.store.log(at["case_id"], "agent step", f"{step.tool}: {'done' if step.ok else 'not allowed'}")
        return {}

    def _ask_user(self, at: Position) -> Position:
        reply = interrupt("waiting for the user")  # stops here; continues when answer() is called
        with self.store.edit(at["case_id"]) as case:
            agent.answer(case, reply["kind"], reply["yes"])
        return {}

    def _next(self, at: Position) -> str:
        follow = self.store.get(at["case_id"]).follow
        return {"working": "choose", "waiting": "ask_user"}.get(follow.state if follow else "done", END)

    # ---- what the web app calls
    def _config(self, case_id: str) -> dict:
        return {"configurable": {"thread_id": case_id}, "recursion_limit": 4 * agent.MAX_STEPS}

    @contextmanager
    def _only_one(self, case_id: str, wait: bool):
        """One worker per case, so two taps or two open pages cannot run the same case together."""
        with self._guard:
            lock = self._busy.setdefault(case_id, threading.Lock())
        got = lock.acquire(blocking=wait)
        try:
            yield got
        finally:
            if got:
                lock.release()

    def _go(self, case_id: str, given) -> None:
        self.graph.invoke(given, self._config(case_id), durability="sync")
        if not self.graph.get_state(self._config(case_id)).next:
            self.saver.delete_thread(case_id)  # finished, so the position is no longer needed

    def running(self, case_id: str) -> bool:
        lock = self._busy.get(case_id)
        return bool(lock and lock.locked())

    def running_count(self) -> int:
        return sum(lock.locked() for lock in list(self._busy.values()))

    def resume_stuck(self) -> list[str]:
        """At start-up: carry on any case the agent was part-way through when the server stopped.
        Each node is safe to run twice, so a step that was half done is done once."""
        done = []
        for case_id in self.store.working_ids():
            try:
                self.run(case_id)
                done.append(case_id)
            except Exception:  # one bad case must not stop the others; it stays "working" for a person to see
                log.exception("could not resume a case")
        return done

    def paused(self, case_id: str) -> bool:
        return self.graph.get_state(self._config(case_id)).next == ("ask_user",)

    def run(self, case_id: str) -> None:
        """Start, or carry on from the last saved position. Returns when the agent pauses or finishes."""
        with self._only_one(case_id, wait=False) as mine:
            if mine and not self.paused(case_id):
                started = bool(self.graph.get_state(self._config(case_id)).next)
                self._go(case_id, None if started else {"case_id": case_id})

    def answer(self, case_id: str, kind: str, yes: bool) -> bool:
        with self._only_one(case_id, wait=True):
            case = self.store.get(case_id)
            if not agent.is_waiting(case, kind):
                return False
            if not self.paused(case_id):  # the position was lost, so walk back to the pause; the AI is not needed for that
                self._go(case_id, {"case_id": case_id})
            self._go(case_id, Command(resume={"kind": kind, "yes": yes}))
            return True

    def reset(self, case_id: str) -> None:
        """Something new happened in the case, so the old position no longer fits."""
        with self._only_one(case_id, wait=True):
            self.saver.delete_thread(case_id)
