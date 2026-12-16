import pytest

from golden_hour.models import CaseKind, Policy, ScamType
from golden_hour.money import inr
from golden_hour.rules import engine
from tests.helpers import at, facts, pay

NOW = at(2026, 12, 16, 19)
POLICY = Policy(active=True, cover_left_paise=10_000_00, number="DEMO-1")


@pytest.mark.parametrize("paise,text", [
    (12000_00, "₹12,000"), (22495_00, "₹22,495"), (12345650, "₹1,23,456.50"), (999_00, "₹999"), (0, "₹0")])
def test_inr(paise, text):
    assert inr(paise) == text


@pytest.mark.parametrize("left,limit", [(10_000_00, 10_000_00), (4_000_00, 4_000_00)])
def test_cover_is_capped_by_cover_left(left, limit):
    v = engine.check_cover(facts(), [pay(7000), pay(5000, pid="p2")],
                           Policy(active=True, cover_left_paise=left, number="D"), NOW)
    assert (v.status, v.limit_paise, v.decided_by) == ("may_apply", limit, "HDFC ERGO")


def test_cover_limit_never_exceeds_the_loss():
    assert engine.check_cover(facts(), [pay(3000)], POLICY, NOW).limit_paise == 3_000_00


@pytest.mark.parametrize("f,policy", [
    (facts(), None), (facts(), Policy(active=False, cover_left_paise=0, number="D")),
    (facts(business_payment=True), POLICY), (facts(device_stolen=True), POLICY),
    (facts(), Policy(active=True, cover_left_paise=0, number="D"))])
def test_cover_not_applicable(f, policy):
    v = engine.check_cover(f, [pay(7000)], policy, NOW)
    assert v.status == "not_applicable" and v.limit_paise is None


def test_cover_unclear_after_72_hours():
    v = engine.check_cover(facts(), [pay(7000, at(2026, 12, 13, 18))], POLICY, NOW)
    assert v.status == "unclear" and "72" in v.reason


# RBI/2026-27/167 (24 June 2026), paragraphs 4(15A), 76T and 76U
THREAT = dict(scam_type=ScamType.digital_arrest)  # "granting approval under coercion or duress"
JAN = at(2027, 1, 6, 12)


def rbi(f, payments, claimed=False, now=JAN):
    return engine.check_rbi(f, payments, claimed, now)


def test_rbi_start_date_boundary():
    before = rbi(facts(**THREAT), [pay(7000, at(2026, 12, 31, 23, 59))])
    after = rbi(facts(**THREAT), [pay(7000, at(2027, 1, 1))])
    assert (before.status, after.status) == ("not_applicable", "may_apply")


def test_rbi_old_and_new_payments_together_are_unclear():
    both = [pay(7000, at(2026, 12, 31)), pay(5000, at(2027, 1, 2), pid="p2")]
    assert rbi(facts(**THREAT), both).status == "unclear"


@pytest.mark.parametrize("rupees,status,limit", [
    (12_000, "may_apply", 10_200_00), (25_000, "may_apply", 21_250_00), (40_000, "may_apply", 25_000_00),
    (50_000, "may_apply", 25_000_00), (50_001, "not_applicable", None)])
def test_rbi_amounts(rupees, status, limit):
    v = rbi(facts(**THREAT), [pay(rupees, at(2027, 1, 5))])
    assert (v.status, v.limit_paise) == (status, limit)


def test_rbi_only_once():
    p = [pay(7000, at(2027, 1, 5))]
    assert rbi(facts(**THREAT), p, True).status == "not_applicable"
    assert rbi(facts(**THREAT), p, None).status == "unclear"


def test_rbi_shared_otp_is_inside_the_scheme():
    assert rbi(facts(shared_otp_or_pin=True), [pay(7000, at(2027, 1, 5))]).status == "may_apply"


@pytest.mark.parametrize("shared", [False, None])
def test_rbi_tricked_without_threat_or_otp_is_unclear(shared):
    v = rbi(facts(shared_otp_or_pin=shared), [pay(7000, at(2027, 1, 5))])
    assert v.status == "unclear" and v.limit_paise is None and "tricked" in v.reason


def test_rbi_five_calendar_days():
    p = [pay(7000, at(2027, 1, 5, 9))]
    assert rbi(facts(**THREAT), p, now=at(2027, 1, 10, 23)).status == "may_apply"
    late = rbi(facts(**THREAT), p, now=at(2027, 1, 11, 0, 5))
    assert late.status == "unclear" and "5 days" in late.reason


def test_rbi_timer_only_from_2027():
    assert [x.kind for x in engine.timers([pay(7000, at(2026, 12, 31))], JAN)] == ["guidance", "deadline"]
    t = engine.timers([pay(7000, at(2027, 1, 5, 9))], JAN)[-1]
    assert t.kind == "rbi_deadline" and t.due_at == at(2027, 1, 10, 23, 59)


def test_no_dated_payment_is_unclear_not_a_crash():
    p = pay(7000)
    p.paid_at = None
    assert rbi(facts(), [p]).status == "unclear"
    assert engine.check_cover(facts(), [p], POLICY, NOW).status == "unclear"
    assert engine.timers([p], NOW) == []


def test_timers():
    first_hour, insurance = engine.timers([pay(7000, at(2026, 12, 16, 18, 38))], NOW)
    assert (first_hour.kind, first_hour.minutes_left) == ("guidance", 38)
    assert (insurance.kind, insurance.minutes_left) == ("deadline", 72 * 60 - 22)


@pytest.mark.parametrize("kind,channels", [
    (CaseKind.scam_loss, ["1930", "ncrp", "upi_app", "bank", "insurer"]), (CaseKind.near_miss, ["1930_chakshu"]),
    (CaseKind.failed_payment, ["upi_dispute"]), (CaseKind.non_delivery, ["consumer"]),
    (CaseKind.wrong_upi_id, ["bank"])])
def test_route(kind, channels):
    assert [s.channel for s in engine.route(facts(kind=kind))] == channels
