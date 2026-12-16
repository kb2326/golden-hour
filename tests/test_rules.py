import pytest

from golden_hour.models import CaseKind, Policy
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


def test_rbi_start_date_boundary():
    before = engine.check_rbi(facts(), [pay(7000, at(2026, 12, 31, 23, 59))], False)
    after = engine.check_rbi(facts(), [pay(7000, at(2027, 1, 1))], False)
    assert (before.status, after.status) == ("not_applicable", "may_apply")


def test_rbi_one_old_payment_rules_out_the_case():
    old_and_new = [pay(7000, at(2026, 12, 31)), pay(5000, at(2027, 1, 2), pid="p2")]
    assert engine.check_rbi(facts(), old_and_new, False).status == "not_applicable"


@pytest.mark.parametrize("rupees,status,limit", [
    (12_000, "may_apply", 10_200_00), (40_000, "may_apply", 25_000_00),
    (50_000, "may_apply", 25_000_00), (50_001, "not_applicable", None)])
def test_rbi_amounts(rupees, status, limit):
    v = engine.check_rbi(facts(), [pay(rupees, at(2027, 1, 5))], False)
    assert (v.status, v.limit_paise) == (status, limit)


def test_rbi_claimed_before_and_otp():
    p = [pay(7000, at(2027, 1, 5))]
    assert engine.check_rbi(facts(), p, True).status == "not_applicable"
    assert engine.check_rbi(facts(), p, None).status == "unclear"
    assert engine.check_rbi(facts(shared_otp_or_pin=True), p, False).status == "unclear"
    assert engine.check_rbi(facts(shared_otp_or_pin=None), p, False).status == "unclear"


def test_no_dated_payment_is_unclear_not_a_crash():
    p = pay(7000)
    p.paid_at = None
    assert engine.check_rbi(facts(), [p], False).status == "unclear"
    assert engine.check_cover(facts(), [p], POLICY, NOW).status == "unclear"
    assert engine.timers([p], NOW) == []


def test_timers():
    first_hour, insurance = engine.timers([pay(7000, at(2026, 12, 16, 18, 38))], NOW)
    assert (first_hour.kind, first_hour.minutes_left) == ("guidance", 38)
    assert (insurance.kind, insurance.minutes_left) == ("deadline", 72 * 60 - 22)


@pytest.mark.parametrize("kind,channels", [
    (CaseKind.scam_loss, ["1930", "ncrp", "bank", "insurer"]), (CaseKind.near_miss, ["1930_chakshu"]),
    (CaseKind.failed_payment, ["upi_dispute"]), (CaseKind.non_delivery, ["consumer"]),
    (CaseKind.wrong_upi_id, ["bank"])])
def test_route(kind, channels):
    assert [s.channel for s in engine.route(facts(kind=kind))] == channels
