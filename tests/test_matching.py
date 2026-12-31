from golden_hour import mockpay
from golden_hour.matching import match
from tests.helpers import at, facts, pay, shot

T = at(2026, 12, 16, 18, 5)
BOOK = [pay(7000, T, "612345678901", "p1"), pay(5000, at(2026, 12, 16, 18, 20), "612345678902", "p2"),
        pay(250, at(2026, 12, 15, 9), "612345678903", "p3")]


def test_same_utr_is_one_payment_with_both_sources():
    r = match(facts(), [shot(7000, "612345678901", T)], BOOK)
    assert [(p.utr, p.sources) for p in r.payments] == [("612345678901", {"passbook", "screenshot"})]


def test_same_screenshot_twice_counts_once():
    r = match(facts(), [shot(7000, "612345678901", T), shot(7000, "612345678901", T, "e2")], BOOK)
    assert len(r.payments) == 1
    other = match(facts(), [shot(900, "999988887777", T), shot(900, "999988887777", T, "e2")], BOOK)
    assert len(other.payments) == 1


def test_unknown_utr_is_screenshot_only():
    r = match(facts(), [shot(900, "999988887777", T)], BOOK)
    assert [p.sources for p in r.payments] == [{"screenshot"}]


def test_no_utr_matches_on_amount_and_time():
    r = match(facts(), [shot(7000, None, at(2026, 12, 16, 18, 7))], BOOK)
    assert [p.id for p in r.payments] == ["p1"]


def test_two_possible_rows_are_only_candidates():
    twin = BOOK + [pay(7000, at(2026, 12, 16, 18, 6), "612345678909", "p9")]
    r = match(facts(), [shot(7000, None, T)], twin)
    assert r.payments == [] and {p.id for p in r.candidates} == {"p1", "p9"}


def test_utr_match_with_a_different_amount_is_not_trusted():
    r = match(facts(), [shot(70000, "612345678901", T)], BOOK)
    assert r.payments == [] and [p.id for p in r.candidates] == ["p1"]


MISREAD = "612345678907"  # one digit away from p1


def test_an_id_not_in_the_history_is_asked_about_when_amount_and_time_fit():
    r = match(facts(), [shot(7000, MISREAD, T)], BOOK)
    assert r.payments == [] and [p.id for p in r.candidates] == ["p1"] and r.check_id
    r = match(facts(), [shot(7000, MISREAD)], BOOK)  # the time could not be read, but the ID is nearly the same
    assert r.payments == [] and [p.id for p in r.candidates] == ["p1"]


def test_after_the_user_says_yes_the_payment_counts_once_with_the_right_id():
    r = match(facts(), [shot(7000, MISREAD, T)], BOOK, ["p1"])
    assert [p.utr for p in r.payments] == ["612345678901"] and r.candidates == [] and not r.check_id


def test_one_payment_photographed_twice_and_misread_once_counts_once():
    good, bad = shot(7000, "612345678901", T), shot(7000, MISREAD, T, "e2")
    for order in ([good, bad], [bad, good]):
        r = match(facts(), order, BOOK)
        assert [p.id for p in r.payments] == ["p1"] and r.candidates == []


def test_a_second_payment_of_the_same_amount_from_another_app_still_counts():
    r = match(facts(), [shot(7000, "612345678901", T), shot(7000, "999988887777", T, "e2")], BOOK)
    assert len(r.payments) == 2 and r.candidates == []


def test_story_amount_is_a_candidate_never_a_payment():
    r = match(facts(mentioned_amounts_paise=[5000_00]), [], BOOK)
    assert r.payments == [] and [p.id for p in r.candidates] == ["p2"]


def test_unsupported_story_amount_needs_proof():
    r = match(facts(mentioned_amounts_paise=[88_000_00]), [], BOOK)
    assert r.payments == r.candidates == [] and r.unproven_amounts_paise == [88_000_00]


def test_matching_does_not_change_the_passbook():
    match(facts(), [shot(7000, "612345678901", T)], BOOK)
    assert BOOK[0].sources == {"passbook"}


def test_mock_passbook_loads():
    book, policy = mockpay.load()
    assert len(book) >= 6 and policy.active and len({p.utr for p in book}) == len(book)


def test_payments_are_listed_in_time_order():
    r = match(facts(), [shot(900, "999988887777", at(2026, 12, 16, 18, 30)), shot(7000, "612345678901", T), shot(100, "999988886666")], BOOK)
    assert [p.amount_paise for p in r.payments] == [7000_00, 900_00, 100_00]
