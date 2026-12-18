"""The case agent: after a reply arrives, the AI picks the next step and code decides whether it is allowed.

The AI only chooses a tool. It never sees letter text, amounts or IDs. It must look before it prepares, it cannot
repeat a step or finish while a route is open, and it has no tool that sends anything. Each step is saved, so a stop
loses nothing.
"""
from datetime import datetime, timedelta

from . import mockcase
from .drafts import SCAM_NAMES, source_label
from .models import AgentStep, CaseFile, FollowUp, Letter, Proposal, Reminder
from .money import inr, when
from .ports import AI
from .rules import engine

MAX_STEPS = 12
PROMPT = """You are the case agent for a UPI fraud victim in India. A reply has just arrived.
Work out what to do next, using one tool at a time. The aim is to move every open way of getting money back, and to leave no deadline unwatched.
- Look before you act. Check the frozen money and the insurance claim before you prepare anything.
- Prepare only what the results support. If a tool says no, choose something else.
- You cannot send anything. What you prepare waits for the user's approval.
- When nothing useful is left, call finish."""

TOOLS = {
    "check_frozen_money": "See whether the police have put any of this money on hold",
    "get_claim_status": "See whether the user has fraud insurance, and what the insurer is waiting for",
    "check_deadlines": "See which time limits matter now",
    "attach_letter_to_claim": "Prepare to send the newest letter to the insurer",
    "prepare_refund_request": "Prepare the request to get back money that is on hold",
    "prepare_ombudsman_complaint": "Prepare a complaint to the RBI Ombudsman about the bank",
    "set_reminder": "Save the last day for the RBI Ombudsman, so it is not missed",
    "finish": "Nothing useful is left to do for this reply",
}

# Look before you act: a step is offered only after the check it depends on.
AFTER = {"attach_letter_to_claim": "get_claim_status", "prepare_refund_request": "check_frozen_money",
         "prepare_ombudsman_complaint": "check_deadlines", "set_reminder": "check_deadlines"}


def _schema(name: str) -> dict:
    return {"type": "function", "function": {"name": name, "description": TOOLS[name], "parameters": {"type": "object", "properties": {}}}}


def quote_in(quote: str, text: str) -> bool:
    return " ".join(quote.split()).lower() in " ".join(text.split()).lower()


def read_letter(ai: AI, text: str) -> Letter:
    letter = ai.read_letter(text)
    if not quote_in(letter.quote, text):
        letter.quote = ""  # show only words that are really in the letter
    return letter


def receive(case: CaseFile, letter: Letter, day: int) -> None:
    case.follow = case.follow or FollowUp()
    letter.day = day
    case.follow.day, case.follow.state, case.follow.steps, case.follow.note = day, "working", [], ""
    case.follow.letters.append(letter)


def _refused(case: CaseFile) -> bool:
    newest = case.follow.letters[-1]
    return newest.sender == "bank" and newest.outcome == "refused"


def _has(case: CaseFile, kind: str) -> bool:
    return any(p.kind == kind for p in case.follow.proposals)


def _last_day(case: CaseFile, now: datetime) -> datetime:
    """Counted from the day the bank's reply came. In the demo, 'day 20' is 20 days after today."""
    return now + timedelta(days=case.follow.day + engine.RULES["ombudsman"]["file_within_days"]["value"])


def _payments(payments) -> str:
    return "\n".join(f"- {inr(p.amount_paise)} | UTR {p.utr or 'not known'} | {when(p.paid_at)} | {source_label(p)}" for p in payments)


# Each tool returns (allowed, what the AI is told, what the user sees). Only code writes amounts.
def _frozen(case, now):
    held = mockcase.held(case)
    if not held:
        return True, "None of the money is on hold.", "No money is on hold."
    done = "A refund request is already prepared." if _has(case, "refund_request") else "No refund request has been made."
    return True, f"Some of the money is on hold. {done}", f"{inr(engine.total(held))} of your {inr(engine.total(case.payments))} is on hold."


def _claim(case, now):
    if not case.policy:
        return True, "The user has no fraud insurance.", "You have no fraud cover, so there is no claim."
    if mockcase.claim_waiting_for(case) is None:
        return True, "The insurer has everything it asked for and is deciding.", "The insurer has what it asked for and is deciding."
    return True, "The claim is open. The insurer is waiting for: the bank's written reply that it cannot refund.", "Your claim is waiting for the bank's written reply."


def _deadlines(case, now):
    if not _refused(case):
        return True, "No deadline has started because of this reply.", "This reply starts no new deadline."
    return True, "The bank refused, so the RBI Ombudsman route is open and its time limit has started.", f"You can go to the RBI Ombudsman until {_last_day(case, now):%d %b %Y}."


def _attach(case, now):
    if not case.policy:
        return False, "Not possible: the user has no fraud insurance.", "No claim to add this to."
    if not _refused(case) or mockcase.claim_waiting_for(case) != "bank_refusal" or _has(case, "attach_to_claim"):
        return False, "Not possible: this is not a document the insurer is waiting for.", "The insurer is not waiting for this letter."
    held = mockcase.held(case)
    body = (f"Policy: {case.policy.number}\nType: {SCAM_NAMES[case.facts.scam_type]}\nTotal loss: {inr(engine.total(case.payments))}\n\n"
            "I am sending the bank's written reply. The bank has refused to refund these payments.\n\n" + _payments(case.payments))
    if held:
        body += (f"\n\nPlease note: {inr(engine.total(held))} of this loss is on hold with the police. It has not been returned to me. "
                 "I will tell you if it is.")
    case.follow.proposals.append(Proposal(kind="attach_to_claim", title="Send the bank's refusal to your insurer", body=body, sent_by="app",
                                          checklist=["The bank's letter is attached", "HDFC ERGO decides the claim"]))
    return True, "Prepared. It is waiting for the user's approval.", "Ready for you to approve."


def _refund(case, now):
    held = mockcase.held(case)
    if not held or _has(case, "refund_request"):
        return False, "Not possible: no money is on hold, or a request is already prepared.", "Nothing more to request."
    amount, limit = engine.total(held), engine.RULES["refund"]["fir_needed_above_rupees"]["value"] * 100
    body = ("Request to return money on hold\n14-digit complaint number: ____________\nMobile used for the complaint (for the OTP): ____________\n"
            f"Held: {inr(amount)}\n{_payments(held)}\n\nAccount for the refund: ____________   IFSC: ____________\n\n"
            "Remarks: This money was taken from me by fraud. I request its return.")
    case.follow.proposals.append(Proposal(kind="refund_request", title="Ask for your frozen money back", body=body, sent_by="you", checklist=[
        "Only you can submit this: log in at mrm-ncrp.mha.gov.in with your complaint number and OTP", "Keep a copy of your PAN card ready",
        "The police check the request. They may ask you to sign an indemnity bond."
        + (" This amount also needs an FIR." if amount > limit else ""),
        "It is free. Never pay anyone or share your OTP to get it released."]))
    return True, "Prepared. It is waiting for the user's approval.", f"Request for {inr(amount)} is ready for you."


def _ombudsman(case, now):
    if not _refused(case) or _has(case, "ombudsman_complaint"):
        return False, "Not possible: the bank has not refused, or a complaint is already prepared.", "This step is not open."
    body = ("To: RBI Ombudsman\nBank and branch: ____________\nBank complaint number and date: ____________\n"
            f"Loss: {inr(engine.total(case.payments))}\n\nI reported these fraudulent UPI payments to my bank. The bank has refused to refund them:\n"
            f"{_payments(case.payments)}\n\nI ask the Ombudsman to check whether the bank followed RBI's rules on fraud complaints.")
    case.follow.proposals.append(Proposal(kind="ombudsman_complaint", title="Complain to the RBI Ombudsman", body=body, sent_by="you", checklist=[
        f"File free at cms.rbi.org.in by {_last_day(case, now):%d %b %Y}", "Attach your complaint to the bank and its reply",
        "You approved these payments yourself, so this may not succeed"]))
    return True, "Prepared. It is waiting for the user's approval.", "Ready for you to check."


def _remind(case, now):
    if not _refused(case):
        return False, "Not possible: no deadline has started.", "There is no deadline to save."
    case.follow.reminders.append(Reminder(title="Last day for the RBI Ombudsman", due_at=_last_day(case, now)))
    return True, "Saved.", f"Saved: {_last_day(case, now):%d %b %Y}."


RUN = {"check_frozen_money": _frozen, "get_claim_status": _claim, "check_deadlines": _deadlines, "attach_letter_to_claim": _attach,
       "prepare_refund_request": _refund, "prepare_ombudsman_complaint": _ombudsman, "set_reminder": _remind}


def _ran(case: CaseFile) -> set[str]:
    return {s.tool for s in case.follow.steps if s.ran}


def _unfinished(case: CaseFile) -> str | None:
    """Code's own checklist. The AI may not stop while one of these is open."""
    ran = _ran(case)
    if "check_frozen_money" not in ran:
        return "the frozen money has not been checked"
    if "get_claim_status" not in ran:
        return "the insurance claim has not been checked"
    if "check_deadlines" not in ran:
        return "the deadlines have not been checked"
    if mockcase.held(case) and not _has(case, "refund_request"):
        return "money is on hold but no request to return it is prepared"
    if _refused(case) and mockcase.claim_waiting_for(case) == "bank_refusal" and not _has(case, "attach_to_claim"):
        return "the insurer is waiting for this letter"
    if _refused(case) and not case.follow.proposals:
        return "the bank refused and no next step is prepared"
    return None


def _offered(case: CaseFile) -> list[str]:
    ran = _ran(case)
    out = [n for n in TOOLS if n != "finish" and n not in ran and (n not in AFTER or AFTER[n] in ran)]
    return out if _unfinished(case) else [*out, "finish"]


def _messages(case: CaseFile) -> list[dict]:
    """Rebuilt from the saved case each time, so the agent can stop and resume."""
    f = case.follow
    newest = f.letters[-1]
    out = [{"role": "system", "content": PROMPT},
           {"role": "user", "content": f"A reply arrived. From: {newest.sender}. Meaning: {newest.outcome}."}]
    for i, s in enumerate(f.steps):
        call = {"id": f"call_{i}", "type": "function", "function": {"name": s.tool, "arguments": "{}"}}
        out += [{"role": "assistant", "content": "", "tool_calls": [call]}, {"role": "tool", "tool_call_id": call["id"], "content": s.result}]
    return out


def choose(case: CaseFile, ai: AI) -> str:
    """Ask the AI for the next step. Nothing runs here."""
    return ai.pick_step(_messages(case), [_schema(n) for n in _offered(case)])[0]


def act(case: CaseFile, name: str, now: datetime) -> AgentStep | None:
    """Check the AI's choice against the rules and, if it is allowed, run it. Safe to call twice with the same choice."""
    f = case.follow
    if f is None or f.state != "working":
        return None
    offered = _offered(case)
    if name == "finish" and name in offered:
        _stop(case, None)
        return None
    if name in offered:
        ok, result, shown = RUN[name](case, now)
        f.steps.append(AgentStep(tool=name, ran=True, ok=ok, result=result, shown=shown))
    else:  # not one of the choices: nothing runs, and the AI is told what is still open
        f.steps.append(AgentStep(tool=name[:40], ok=False, result=f"Not possible now. Still open: {_unfinished(case) or 'nothing'}."))
    if len(f.steps) >= MAX_STEPS:
        _stop(case, _unfinished(case))
    return f.steps[-1]


def _stop(case: CaseFile, missing: str | None) -> None:
    f = case.follow
    f.note = f"A person should look at this case: {missing}." if missing else ""
    f.state = "waiting" if any(p.status == "waiting" for p in f.proposals) else "done"


def is_waiting(case: CaseFile, kind: str) -> bool:
    """Is this paper waiting for the user? Not while the agent is working, as it may still change its plan."""
    f = case.follow
    return bool(f and f.state != "working" and any(p.kind == kind and p.status == "waiting" for p in f.proposals))


def answer(case: CaseFile, kind: str, yes: bool) -> bool:
    """The user's tap. This is the only way a paper is approved."""
    if not is_waiting(case, kind):
        return False
    for p in case.follow.proposals:
        if p.kind == kind:
            p.status = "approved" if yes else "declined"
    if not any(p.status == "waiting" for p in case.follow.proposals):
        case.follow.state = "done"
    return True
