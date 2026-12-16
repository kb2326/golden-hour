import json

import httpx
import pytest

from golden_hour.adapters import parse
from golden_hour.adapters.sarvam import Sarvam
from golden_hour.ports import ProviderError
from tests.helpers import at

KEY = "sk_test_not_real"
VERSION = 1
STORY = dict(kind="scam_loss", scam_type="fake_customer_care", cues=["refund"], summary_en="A caller posed as support.", language="ta",
             paid_amounts_rupees=[7000, 5000], phones=[], upi_ids=[], links=[], shared_otp_or_pin=None, business_payment=False, device_stolen=False)


def sarvam(handler, **kw):
    seen = []

    def wrapped(req):
        seen.append(req)
        return handler(req)
    return Sarvam(KEY, httpx.Client(transport=httpx.MockTransport(wrapped)), sleep=lambda s: None, **kw), seen


def chat(content):
    return httpx.Response(200, json={"id": "x", "object": "chat.completion", "created": 1, "model": "sarvam-105b", "choices": [
        {"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": content}}]})


def test_story_request_and_result():
    ai, seen = sarvam(lambda r: chat(json.dumps(STORY)))
    f = ai.read_story("கதை")
    body = json.loads(seen[0].content)
    assert seen[0].url.path == "/v2/chat/completions" and seen[0].headers["api-subscription-key"] == KEY
    assert body["model"] == "sarvam-105b" and body["response_format"]["json_schema"]["strict"] is True
    assert f.mentioned_amounts_paise == [7000_00, 5000_00] and f.shared_otp_or_pin is None


@pytest.mark.parametrize("bad", ["not json", "{}", json.dumps({**STORY, "kind": "approved"}), "[]"])
def test_bad_story_output(bad):
    ai, _ = sarvam(lambda r: chat(bad))
    with pytest.raises(ProviderError):
        ai.read_story("x")


@pytest.mark.parametrize("status", [401, 429, 500])
def test_errors_are_plain_and_hide_the_key(status):
    ai, _ = sarvam(lambda r: httpx.Response(status, json={"error": {"message": f"bad key {KEY}"}}))
    with pytest.raises(ProviderError) as e:
        ai.write_narrative("story", {"{TOTAL}": "₹7,000"})
    assert KEY not in str(e.value) and e.value.__cause__ is None


def test_timeout():
    def slow(r):
        raise httpx.ReadTimeout("slow", request=r)
    with pytest.raises(ProviderError):
        sarvam(slow)[0].transcribe(b"x", "a.webm")


def test_transcribe():
    ai, seen = sarvam(lambda r: httpx.Response(200, json={"request_id": "1", "transcript": " வணக்கம் ", "language_code": "ta-IN"}))
    assert ai.transcribe(b"x", "a.webm") == "வணக்கம்"
    assert seen[0].url.path == "/speech-to-text" and b"saaras:v4" in seen[0].content and b"codemix" in seen[0].content


def job(statuses, result=None):
    left = list(statuses)

    def handler(r):
        usage = {"pages_total": 1, "pages_processed": 1, "pages_succeeded": 1, "pages_failed": 0}
        base = {"job_id": "j1", "run_id": "r1", "type": "extract", "pipeline": "extract", "usage": usage, "created_at": "2026-12-16T12:00:00Z", "updated_at": "2026-12-16T12:00:00Z"}
        if r.url.path.endswith("/results"):
            return httpx.Response(200, json={**base, "status": "completed", "result": result, "annotations": {}, "version": VERSION})
        if r.url.path.endswith("/status"):
            return httpx.Response(200, json={**base, "status": left.pop(0) if len(left) > 1 else left[0]})
        return httpx.Response(200, json={**base, "status": "pending"})
    return handler


def test_screenshot():
    ai, seen = sarvam(job(["running", "completed"], {"doc_type": "upi_receipt", "amount": "7,000", "utr": "635012345671",
                                                     "paid_at": "16 Dec 2026, 07:42 PM", "payee_vpa": "a@b", "payee_name": None}))
    e = ai.read_screenshot(b"\x89PNGxx", "r.png")
    assert (e.amount_paise, e.utr, e.paid_at, e.payee_name) == (7000_00, "635012345671", at(2026, 12, 16, 19, 42), None)
    assert [r.url.path.rsplit("/", 1)[1] for r in seen] == ["extract", "status", "status", "results"]


def test_unexpected_response_shape_is_a_plain_error():
    with pytest.raises(ProviderError):
        sarvam(lambda r: httpx.Response(200, json={"surprise": 1}))[0].read_screenshot(b"x", "r.png")


@pytest.mark.parametrize("statuses", [["failed"], ["running"]])
def test_screenshot_failure_and_timeout(statuses):
    with pytest.raises(ProviderError):
        sarvam(job(statuses), job_timeout=3)[0].read_screenshot(b"x", "r.jpg")


@pytest.mark.parametrize("text,value", [("7,000", 7000_00), ("₹1,23,456.50", 12345650), ("Rs. 85", 8500), ("", None), (None, None), ("paid", None), ("0", None)])
def test_paise(text, value):
    assert parse.paise(text) == value


@pytest.mark.parametrize("text", ["16 Dec 2026, 07:42 PM", "16 December 2026 at 7:42 pm", "07:42 PM on 16 Dec 2026", "16/12/2026 19:42", "Dec 16, 2026 7:42PM"])
def test_timestamp(text):
    assert parse.timestamp(text) == at(2026, 12, 16, 19, 42)


def test_unreadable_is_none():
    assert parse.timestamp("yesterday evening") is None
    assert parse.utr("12345") is None and parse.utr("6350 1234 5671") == "635012345671"
