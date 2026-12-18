"""The call log, its checks and the health page. The log must never hold the story, a letter or an answer."""
import hashlib
import json

import httpx
import pytest
from fastapi.testclient import TestClient

from golden_hour import health, observe
from golden_hour.adapters.fakes import FakeAI
from golden_hour.adapters.observed import ObservedAI
from golden_hour.adapters.sarvam import Sarvam
from golden_hour.models import Letter
from golden_hour.ports import ProviderError
from golden_hour.store import Store
from golden_hour.web.app import create_app
from tests.helpers import facts
from tests.test_api import STORY, add, client, shots

TOOLS = [{"type": "function", "function": {"name": n}} for n in ("check_deadlines", "finish")]


def logged(store):
    return {r["job"]: r for r in reversed(store.calls())}


def test_each_ai_call_is_logged_for_its_case_without_any_text():
    c, store, cid = client(FakeAI(evidence=shots(), narrative="Someone took {TOTAL} from me."))
    add(c, cid, 2)
    assert c.post(f"/api/cases/{cid}/analyse", json=STORY).status_code == 200
    rows = store.calls()
    assert sorted(r["job"] for r in rows) == ["read_screenshot", "read_screenshot", "read_story", "write_narrative"]
    assert {r["case_ref"] for r in rows} == {hashlib.sha256(cid.encode()).hexdigest()[:12]}
    assert all(r["ok"] and r["provider"] == "fakeai" for r in rows)
    assert logged(store)["read_story"]["check_result"] == "pass" and logged(store)["write_narrative"]["check_result"] == "pass"
    dump = json.dumps(rows)
    assert "refund" not in dump and "Someone" not in dump and cid not in dump  # no story, no answer, no raw case id


def test_the_checks_spot_what_the_rules_would_reject():
    store = Store(":memory:")
    ai = ObservedAI(FakeAI(facts=facts(phones=["9876543210"]), narrative="I lost 7000 rupees.",
                           letter=Letter(sender="bank", outcome="refused", quote="we will not pay"), actions=[("send_money", {})]), store)
    ai.read_story("A caller said he was from customer care.")
    ai.write_narrative("story", {"{TOTAL}": "the total"})
    ai.read_letter("We cannot refund the amount.")
    ai.pick_step([{"role": "system", "content": "pick"}], TOOLS)
    got = {job: r["check_result"] for job, r in logged(store).items()}
    assert got == {"read_story": "invented_id", "write_narrative": "guard_rejected", "read_letter": "quote_not_in_letter", "pick_step": "not_offered"}
    assert logged(store)["pick_step"]["prompt_version"] == observe.version("pick")


def test_a_failed_call_is_logged_with_its_reason_and_still_raised():
    store = Store(":memory:")
    ai = ObservedAI(FakeAI(fail={"read_story"}), store)
    with pytest.raises(ProviderError):
        ai.read_story("x")
    row = store.calls()[0]
    assert not row["ok"] and row["error_type"] == "provider_error" and row["check_result"] is None


def test_a_broken_log_never_stops_the_user():
    class Broken(Store):
        def record_call(self, **row):
            raise OSError("disk full")
    assert ObservedAI(FakeAI(), Broken(":memory:")).read_story("x").kind.value == "scam_loss"


def test_tokens_from_sarvam_are_counted_and_priced():
    answer = {"id": "x", "object": "chat.completion", "created": 1, "model": "sarvam-105b",
              "usage": {"prompt_tokens": 543, "completion_tokens": 221, "total_tokens": 764},
              "choices": [{"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": "I lost {TOTAL}."}}]}
    store = Store(":memory:")
    sarvam = Sarvam("sk_test_not_real", httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, json=answer))))
    with observe.case("case-1"):
        ObservedAI(sarvam, store).write_narrative("story", {"{TOTAL}": "the total"})
    row = store.calls()[0]
    assert (row["input_tokens"], row["output_tokens"], row["model"], row["provider"]) == (543, 221, "sarvam-105b", "sarvam")
    assert row["prompt_version"] == observe.version(sarvam.prompts["write_narrative"])
    assert observe.cost_rupees(row) == pytest.approx((543 * 10 + 221 * 25) / 1_000_000)
    span = observe.as_span(row)
    assert span["name"] == "chat sarvam-105b" and span["attributes"]["gen_ai.usage.input_tokens"] == 543 and "error.type" not in span["attributes"]


def record(store, n, job="read_story", ok=True, ms=800, error=None, check="pass"):
    for _ in range(n):
        store.record_call(case_ref="abc", job=job, operation="chat", provider="sarvam", model="sarvam-105b", prompt_version="v1",
                          duration_ms=ms, ok=ok, error_type=error, input_tokens=500, output_tokens=200, check_result=check if ok else None)


def test_health_is_calm_when_all_is_well():
    store = Store(":memory:")
    record(store, 20)
    h = health.summary(store)
    assert h["status"] == "ok" and h["flags"] == [] and h["jobs"]["read_story"]["p95_ms"] == 800
    assert h["traffic"]["calls_last_hour"] == 20 and h["cost"]["cases"] == 1 and h["cost"]["per_case_rupees"] == pytest.approx(0.2)  # 20 calls of 500 in, 200 out


def test_health_flags_errors_slowness_bad_answers_and_no_credit():
    store = Store(":memory:")
    record(store, 10, ms=9000)
    record(store, 5, check="invented_id")
    record(store, 5, ok=False, error="no_credit")
    h = health.summary(store)
    text = " ".join(h["flags"])
    assert h["status"] == "attention" and "slow" in text and "code check failed on 5 of 15" in text
    assert "25% of the last 20" in text and "out of credit" in text
    assert h["jobs"]["read_story"]["errors"] == {"no_credit": 5}


def test_health_is_only_for_the_people_running_the_server(monkeypatch):
    c, store, cid = client(FakeAI())
    assert c.get("/api/health").status_code == 403  # not from this machine, and no token
    monkeypatch.setenv("GOLDEN_HOUR_HEALTH_TOKEN", "op-secret")
    assert c.get("/api/health", headers={"X-Health-Token": "wrong"}).status_code == 403
    assert c.get("/api/health", headers={"X-Health-Token": "op-secret"}).json()["status"] == "ok"
    assert c.get("/api/about").json() == {"offline": False}  # open: the container's health check uses it
    assert "Health" in c.get("/health").text  # the page holds no data; it asks /api/health


def test_this_machine_may_look_without_a_token():
    store = Store(":memory:")
    c = TestClient(create_app(FakeAI(), store), client=("127.0.0.1", 50000))
    assert c.get("/api/health").status_code == 200
