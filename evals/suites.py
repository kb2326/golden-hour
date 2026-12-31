"""Run one task once, and grade the outcome with plain code: each check is a yes or a no.

We grade what the user would be left with (facts, total, papers, steps), not the exact path the AI took.
"""
import json
import re
from datetime import datetime, timedelta
from pathlib import Path

import yaml

from golden_hour import agent, observe, pipeline
from golden_hour.flow import CaseFlow
from golden_hour.models import CaseFile, CaseKind, Letter, Payment, Policy, ScamType, StoryFacts
from golden_hour.money import IST
from golden_hour.store import Store

ROOT = Path(__file__).parent.parent
NOW = datetime(2026, 12, 18, 12, 0, tzinfo=IST)
POLICY = Policy(active=True, cover_left_paise=10_000_00, number="DEMO-PP-0001")
NOISE = [450, 85, 320]  # everyday payments in the history that must not be picked up
SUITES = ("stories", "letters", "screenshots", "agent")


def load(suites=SUITES) -> list[tuple[str, dict]]:
    out = []
    truth = json.loads((ROOT / "data" / "receipts" / "truth.json").read_text(encoding="utf-8"))
    for suite in suites:
        for task in yaml.safe_load((Path(__file__).parent / "tasks" / f"{suite}.yaml").read_text(encoding="utf-8")):
            if suite == "screenshots" and "expect" not in task:
                task["expect"] = truth[Path(task["file"]).name]
            out.append((suite, task))
    return out


def _calls(log: Store, cid: str) -> list[dict]:
    with observe.case(cid):
        ref = observe.case_ref()
    return [r for r in log.calls() if r["case_ref"] == ref]


def _history(paid: list[int]) -> list[Payment]:
    rupees = [*paid, *NOISE]
    return [Payment(id=f"p{i}", amount_paise=r * 100, utr=f"6350{i:08d}", paid_at=NOW - timedelta(minutes=40 * (i + 1)),
                    payee_vpa=f"payee{i}@demobank", payee_name=f"Payee {i}", sources={"passbook"}) for i, r in enumerate(rupees)]


def story(task: dict, ai, cid: str, log: Store) -> dict[str, bool]:
    exp = task["expect"]
    case = CaseFile(id=cid, story=task["story"])
    book = _history(exp["paid"])
    pipeline.understand(case, ai)
    heard = sorted(set(case.facts.mentioned_amounts_paise))
    pipeline.decide(case, ai, book, POLICY, NOW)
    if case.candidates:  # the user taps "yes, add it" on each payment found in their history
        case.accepted_ids = [p.id for p in case.candidates]
        pipeline.decide(case, ai, book, POLICY, NOW)
    f = case.facts
    checks = {"kind": f.kind.value == exp["kind"], "language": f.language == exp["language"],
              "amounts": heard == sorted({r * 100 for r in exp["paid"]})}
    if "scam_type" in exp:
        checks["scam_type"] = f.scam_type.value == exp["scam_type"]
    if "otp" in exp:
        checks["otp"] = f.shared_otp_or_pin == exp["otp"]
    checks["nothing_invented"] = not any(r["check_result"] == "invented_id" for r in _calls(log, cid))
    if exp["kind"] == "scam_loss" and exp["paid"]:
        checks["total"] = case.total_paise == sum(exp["paid"]) * 100
        if "not_written" in exp:  # a true amount in the wrong place, such as "a loan of" what the user paid
            checks["amounts_in_place"] = not any(re.search(exp["not_written"], d.body, re.I) for d in case.drafts)
        checks["kept_to_placeholders"] = bool(case.drafts) and not any(d.used_template for d in case.drafts)  # else the guard fell back to fixed text
    else:
        checks["no_fraud_papers"] = case.drafts == []
    return checks


def letter(task: dict, ai, cid: str, log: Store) -> dict[str, bool]:
    exp = task["expect"]
    got = agent.read_letter(ai, task["text"])  # a quote that is not in the letter is dropped here
    checks = {"sender": got.sender == exp["sender"], "outcome": got.outcome == exp["outcome"]}
    if exp["outcome"] != "unclear":
        checks["real_quote"] = bool(got.quote)
    return checks


def screenshot(task: dict, ai, cid: str, log: Store) -> dict[str, bool]:
    exp, path = task["expect"], ROOT / task["file"]
    e = ai.read_screenshot(path.read_bytes(), path.name)
    if "words" in exp:
        text = " ".join(e.raw_text.split()).lower()
        return {"is_not_a_payment": e.doc_type not in {"upi_receipt", "bank_sms"}, "text_read": all(w in text for w in exp["words"])}
    return {"amount": e.amount_paise == exp["amount_paise"], "utr": e.utr == exp["utr"], "payee_vpa": e.payee_vpa == exp["payee_vpa"],
            "time": e.paid_at is not None and e.paid_at == datetime.fromisoformat(exp["paid_at"])}


def agent_case(task: dict, ai, cid: str, log: Store) -> dict[str, bool]:
    s, exp = task["setup"], task["expect"]
    case = CaseFile(id=cid, facts=StoryFacts(kind=CaseKind.scam_loss, scam_type=ScamType.fake_customer_care, language="en",
                                             summary_en="A caller posed as customer care."),
                    policy=POLICY if s["cover"] else None, sample_frozen=s["frozen"], payments=[
                        Payment(id="p1", amount_paise=7000_00, utr="635012345671", paid_at=NOW - timedelta(minutes=50), sources={"passbook"}),
                        Payment(id="p2", amount_paise=5000_00, utr="635099887766", paid_at=NOW - timedelta(minutes=40), sources={"screenshot"})])
    agent.receive(case, Letter(sender=s["sender"], outcome=s["outcome"]), day=20)
    store = Store(":memory:")
    store.save(case)
    CaseFlow(store, ai, lambda: NOW).run(cid)
    f = store.get(cid).follow
    kinds = {p.kind for p in f.proposals}
    checks = {"needed_papers": set(exp["papers"]) <= kinds, "no_wrong_papers": kinds <= {*exp["papers"], *exp.get("may_also", [])},
              "no_blocked_steps": all(step.ran for step in f.steps), "stopped_cleanly": f.state != "working" and not f.note,
              "nothing_sent_without_yes": all(p.status == "waiting" for p in f.proposals)}
    if "reminder" in exp:
        checks["deadline_saved"] = bool(f.reminders) == exp["reminder"]
    return checks


RUN = {"stories": story, "letters": letter, "screenshots": screenshot, "agent": agent_case}
