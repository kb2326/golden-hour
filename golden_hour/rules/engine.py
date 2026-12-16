"""Plain-code decisions. No AI here. Every number comes from rules.yaml."""
from datetime import date, datetime, time, timedelta
from pathlib import Path

import yaml

from ..models import CaseKind, Payment, Policy, ScamType, Step, StoryFacts, Timer, Verdict
from ..money import IST, inr

RULES = yaml.safe_load((Path(__file__).parent / "rules.yaml").read_text(encoding="utf-8"))


def _r(group: str, name: str):
    return RULES[group][name]["value"]


def total(payments: list[Payment]) -> int:
    return sum(p.amount_paise for p in payments)


def _dates(payments: list[Payment]) -> list[datetime] | None:
    """All payment times, or None if any is missing."""
    times = [p.paid_at for p in payments]
    return None if not times or None in times else times


def check_cover(facts: StoryFacts, payments: list[Payment], policy: Policy | None, now: datetime) -> Verdict:
    who = _r("cover", "decided_by")
    hours = _r("cover", "report_within_hours")

    def no(reason):
        return Verdict(status="not_applicable", reason=reason, decided_by=who)

    if not policy or not policy.active:
        return no("No active UPI fraud cover was found.")
    if facts.business_payment:
        return no("Business payments are not covered.")
    if facts.device_stolen:
        return no("Losses from a stolen phone or card are not covered.")
    if policy.cover_left_paise <= 0:
        return no("This year's cover is already used up.")
    if not payments:
        return Verdict(status="unclear", reason="Add the fraud payment first.", decided_by=who)
    limit = min(total(payments), policy.cover_left_paise)
    times = _dates(payments)
    if times is None:
        return Verdict(status="unclear", reason=f"A payment time is missing. Report within {hours} hours of finding out.",
                       limit_paise=limit, decided_by=who)
    if now - min(times) > timedelta(hours=hours):
        return Verdict(status="unclear", limit_paise=limit, decided_by=who,
                       reason=f"The first payment was over {hours} hours ago. The limit counts from when you found out, so report now and ask.")
    return Verdict(status="may_apply", reason=f"Your cover is active. Report within {hours} hours.",
                   limit_paise=limit, decided_by=who)


def _rbi_start() -> datetime:
    return datetime.combine(date.fromisoformat(_r("rbi", "starts_on")), time(), IST)


def rbi_2027(payments: list[Payment]) -> bool:
    """True when every payment falls under the directions that start on 1 Jan 2027."""
    times = _dates(payments)
    return times is not None and min(times) >= _rbi_start()


def bank_decides_within_days(payments: list[Payment]) -> int:
    return _r("rbi" if rbi_2027(payments) else "rbi_until_2026", "bank_decides_within_days")


def _rbi_last_day(payments: list[Payment]) -> datetime:
    """Five calendar days from the first payment, counted to the end of the last day."""
    first = min(_dates(payments)).astimezone(IST).date()
    return datetime.combine(first + timedelta(days=_r("rbi", "report_within_days")), time(23, 59), IST)


def check_rbi(facts: StoryFacts, payments: list[Payment], claimed_before: bool | None, now: datetime) -> Verdict:
    """Small-value compensation, RBI/2026-27/167 paragraphs 4(15A), 76T and 76U."""
    who, start, days = "your bank", _rbi_start(), _r("rbi", "report_within_days")
    end = start.replace(year=start.year + _r("rbi", "runs_for_years"))

    def out(status, reason, limit=None):
        return Verdict(status=status, reason=reason, limit_paise=limit, decided_by=who)

    times = _dates(payments)
    if times is None:
        return out("unclear", "A payment or its date is missing.")
    if max(times) < start:
        return out("not_applicable", f"The scheme covers payments from {start:%d %b %Y}. These are earlier.")
    if min(times) < start:
        return out("unclear", f"Only payments from {start:%d %b %Y} count. Ask your bank about the later ones.")
    if max(times) >= end:
        return out("unclear", "The scheme was announced for one year. Ask your bank if it still runs.")
    loss = total(payments)
    cap = _r("rbi", "max_loss_rupees") * 100
    if loss > cap:
        return out("not_applicable", f"The scheme is for losses up to {inr(cap)}.")
    if claimed_before:
        return out("not_applicable", "The scheme can be used only once in a lifetime.")
    if claimed_before is None:
        return out("unclear", "It can be used only once. Have you claimed it before?")
    if now > _rbi_last_day(payments):
        return out("unclear", f"RBI asks for a report to 1930 or cybercrime.gov.in, and to your bank, within {days} days. Ask your bank if yours was in time.")
    # 4(15A) names stolen credentials and approval under threat. It does not name approval after a trick.
    if not (facts.shared_otp_or_pin or facts.scam_type is ScamType.digital_arrest):
        return out("unclear", f"RBI's text names stolen OTP or PIN details and payments made under threat. It does not clearly name payments you were tricked into. Report within {days} days and ask your bank.")
    limit = min(loss * _r("rbi", "share_percent") // 100, _r("rbi", "max_payout_rupees") * 100)
    return out("may_apply", f"Report to 1930 or cybercrime.gov.in, and to your bank, within {days} days.", limit)


def timers(payments: list[Payment], now: datetime) -> list[Timer]:
    times = [p.paid_at for p in payments if p.paid_at]
    if not times:
        return []

    def timer(label, due, kind):
        return Timer(label=label, due_at=due, kind=kind, minutes_left=max(0, int((due - now).total_seconds() // 60)))

    out = [
        timer("First hour: best chance to freeze the money (call 1930)",
              max(times) + timedelta(minutes=_r("helpline", "first_minutes")), "guidance"),
        timer("Report to the insurer", min(times) + timedelta(hours=_r("cover", "report_within_hours")), "deadline"),
    ]
    if rbi_2027(payments):
        out.append(timer("Report to 1930 or the portal, and to your bank (RBI scheme)", _rbi_last_day(payments), "rbi_deadline"))
    return out


_ROUTES = {
    CaseKind.scam_loss: [("1930", "Call 1930 now"), ("ncrp", "Complaint on cybercrime.gov.in"),
                         ("upi_app", "Complaint in your UPI app"), ("bank", "Dispute with your bank"), ("insurer", "Payment Protect claim")],
    CaseKind.near_miss: [("1930_chakshu", "Block and report the number (1930 or Chakshu)")],
    CaseKind.failed_payment: [("upi_dispute", "Raise a UPI dispute in the app")],
    CaseKind.non_delivery: [("consumer", "Consumer grievance (1915)")],
    CaseKind.wrong_upi_id: [("bank", "Ask your bank to request the money back")],
}


def route(facts: StoryFacts) -> list[Step]:
    return [Step(channel=c, title=t) for c, t in _ROUTES[facts.kind]]
