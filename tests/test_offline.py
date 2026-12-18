"""The offline demo: scripted answers in place of AI, and the real code for everything after them."""
from pathlib import Path

from fastapi.testclient import TestClient

from golden_hour.adapters.scripted import DEMO_STORY, ScriptedAI
from golden_hour.store import Store
from golden_hour.web.app import create_app

RECEIPTS = Path(__file__).parent.parent / "data" / "receipts"


def upload(c, cid, name, path="screenshots"):
    files = {"file": (name, (RECEIPTS / name).read_bytes(), "image/png")}
    r = c.post(f"/api/cases/{cid}/{path}", files=files)
    assert r.status_code == 200, r.text
    return r.json()


def test_the_whole_demo_runs_offline_and_says_so():
    store = Store(":memory:")
    c = TestClient(create_app(ScriptedAI(), store))
    assert c.get("/api/about").json() == {"offline": True}
    cid = c.post("/api/cases").json()["id"]
    assert c.post(f"/api/cases/{cid}/audio", files={"file": ("clip.webm", b"x", "audio/webm")}).json()["text"] == DEMO_STORY
    assert upload(c, cid, "in_passbook.png")["in_history"] is True
    upload(c, cid, "other_app.png")
    case = c.post(f"/api/cases/{cid}/analyse", json={"story": DEMO_STORY}).json()
    assert case["facts"]["scam_type"] == "fake_customer_care" and case["total_paise"] == 12_000_00
    assert len(case["drafts"]) == 5 and not any(d["used_template"] for d in case["drafts"])

    case = upload(c, cid, "bank_letter.png", "letter")
    assert case["follow"]["letters"][-1]["outcome"] == "refused" and case["follow"]["letters"][-1]["quote"] == "cannot refund"
    case = c.post(f"/api/cases/{cid}/agent/run").json()
    assert sorted(p["kind"] for p in case["follow"]["proposals"]) == ["attach_to_claim", "ombudsman_complaint", "refund_request"]
    assert {r["provider"] for r in store.calls()} == {"scripted"}
    assert TestClient(create_app(ScriptedAI(), store), client=("127.0.0.1", 50000)).get("/api/health").json()["offline"] is True


def test_a_near_miss_is_understood_offline():
    f = ScriptedAI().read_story("I got a message that my electricity will be cut tonight unless I pay ₹10 through a link. I have not paid anything.")
    assert f.kind.value == "near_miss" and f.mentioned_amounts_paise == []
