"""The fixed workflow. Code runs the steps in order; AI fills in single steps."""
import re
import time
from datetime import datetime

from . import drafts
from .matching import match
from .models import CaseFile, CaseKind, Payment, Policy
from .ports import AI, ProviderError
from .rules import engine


def _timed(case: CaseFile, name: str, fn):
    start = time.perf_counter()
    try:
        return fn()
    finally:
        case.timings_ms[name] = round((time.perf_counter() - start) * 1000)


def _squash(text: str) -> str:
    return re.sub(r"[\s\-()+]", "", text).lower()


def _keep_seen(values: list[str], seen: str) -> list[str]:
    """Drop any phone, UPI ID or link the AI returned that is not in the user's own words or screenshots."""
    return [v for v in dict.fromkeys(values) if _squash(v) and _squash(v) in seen]


def unseen(values: list[str], story: str) -> list[str]:
    """What the AI made up: values that are not in the story. The call log counts these."""
    seen = _squash(story)
    return [v for v in values if v not in _keep_seen([v], seen)]


# "பின்" (PIN) is also the Tamil word for "after", so only "பின் நம்பர்" counts as a PIN
OTP_OR_PIN = re.compile(r"\b(?:otp|u?pin)\b|o\.t\.p|ओटीपी|ओ\.टी\.पी|पिन|ஓடிபி|ஓ\.டி\.பி|பின்\s?நம்பர்", re.I)


def understand(case: CaseFile, ai: AI) -> None:
    facts = _timed(case, "understand", lambda: ai.read_story(case.story))
    seen = _squash(case.story)
    facts.phones = _keep_seen(facts.phones, seen)
    facts.upi_ids = _keep_seen(facts.upi_ids, seen)
    facts.links = _keep_seen(facts.links, seen)
    if not OTP_OR_PIN.search(case.story):
        facts.shared_otp_or_pin = None  # the story never says, so "no" would be a guess
    if facts.kind is CaseKind.near_miss:
        facts.mentioned_amounts_paise = []  # nothing was paid, so any amount was only demanded
    case.facts = facts


def decide(case: CaseFile, ai: AI, book: list[Payment], policy: Policy | None, now: datetime) -> None:
    facts = case.facts
    case.notices, case.policy = [], policy if policy and policy.active else None
    found = match(facts, case.evidence, book, case.accepted_ids)
    case.payments, case.candidates = found.payments, found.candidates
    case.unproven_amounts_paise = found.unproven_amounts_paise
    case.total_paise = engine.total(case.payments)
    if found.check_id:
        case.notices.append("One screenshot shows a payment ID that is not in your history, but its amount fits a payment there. Please check that payment below.")

    if facts.kind is CaseKind.near_miss and case.payments:
        facts.kind = CaseKind.scam_loss
        case.notices.append("A payment was found, so this is treated as a loss.")

    case.advice = drafts.ADVICE[facts.kind]
    case.steps = [s for s in engine.route(facts) if s.channel != "insurer" or case.policy]
    case.cover = case.rbi = None
    case.timers, case.drafts = [], []
    if facts.kind is CaseKind.scam_loss:
        case.cover = engine.check_cover(facts, case.payments, case.policy, now)
        case.rbi = engine.check_rbi(facts, case.payments, case.claimed_rbi_before, now)
        case.timers = engine.timers(case.payments, now)
        if case.payments:
            narrative = None
            try:
                meanings = drafts.meanings(case)
                narrative = _timed(case, "write", lambda: ai.write_narrative(drafts.story_for_ai(case), meanings))
            except ProviderError:
                case.notices.append("The written story uses a standard text because the AI did not answer.")
            case.drafts = drafts.build(case, narrative)
        else:
            case.notices.append("Call 1930 now. Then add a payment screenshot, or confirm a payment below, to prepare your papers.")
    _cover_card(case)


def _cover_card(case: CaseFile) -> None:
    """Code, never AI, decides this. After a loss it waits until every step is done."""
    done = bool(case.drafts) and all(d.status == "confirmed" for d in case.drafts if d.channel != "rbi_form")  # that form comes weeks later
    case.show_cover_card = case.policy is None and (
        case.facts.kind is CaseKind.near_miss or (case.facts.kind is CaseKind.scam_loss and done))


def confirm(case: CaseFile, channel: str) -> bool:
    for d in case.drafts:
        if d.channel == channel:
            d.status = "confirmed"
            _cover_card(case)
            return True
    return False
