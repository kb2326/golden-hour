"""The AI never handles an amount: code swaps the numbers in the story for placeholders before the AI sees it."""
from golden_hour import drafts, guard, pipeline
from golden_hour.adapters.fakes import FakeAI
from golden_hour.models import CaseFile
from tests.helpers import at, facts, pay, shot

T = at(2026, 12, 16, 18, 5)


def case(story, *rupees):
    return CaseFile(id="c", story=story, facts=facts(), payments=[pay(r, T, f"61234567890{i}", f"p{i}") for i, r in enumerate(rupees)])


def test_a_paid_amount_becomes_its_placeholder_and_any_other_number_is_hidden():
    c = case("They promised a loan of 50000 rupees and took ₹3,000 as a fee.", 3000)
    assert drafts.story_for_ai(c) == "They promised a loan of {OTHER} and took {AMOUNT_1} as a fee."


def test_two_payments_keep_their_places():
    c = case("First I sent Rs. 5,000, then 7000/- more.", 7000, 5000)
    assert drafts.story_for_ai(c) == "First I sent {AMOUNT_2}, then {AMOUNT_1} more."


def test_hindi_and_tamil_rupees_and_digits():
    assert drafts.story_for_ai(case("मेरे खाते से 4999 रुपये कट गए", 4999)) == "मेरे खाते से {AMOUNT_1} कट गए"
    assert drafts.story_for_ai(case("मेरे खाते से ४९९९ रुपये कट गए", 4999)) == "मेरे खाते से {AMOUNT_1} कट गए"
    assert drafts.story_for_ai(case("1500 ரூபாய் அனுப்பினேன்", 1500)) == "{AMOUNT_1} அனுப்பினேன்"


def test_an_otp_a_card_and_a_phone_number_do_not_reach_the_writing_step():
    text = drafts.story_for_ai(case("I told him OTP 482913, card 4111 1111 1111 1111, he called from 9123456780. I lost 7000.", 7000))
    assert not any(c.isdigit() for c in text.replace("{AMOUNT_1}", "")) and text.endswith("I lost {AMOUNT_1}.")


def test_the_pipeline_sends_that_version_and_keeps_the_users_own_words():
    sent = []

    class Spy(FakeAI):
        def write_narrative(self, story, meanings):
            sent.append(story)
            return super().write_narrative(story, meanings)

    c = CaseFile(id="c", story="They promised 50000 and took 7000 rupees.", facts=facts(), evidence=[shot(7000, "612345678901", T)])
    pipeline.decide(c, Spy(), [pay(7000, T, "612345678901", "p1")], None, T)
    assert sent == ["They promised {OTHER} and took {AMOUNT_1}."] and c.story == "They promised 50000 and took 7000 rupees."


def test_a_hidden_number_is_shown_as_left_out_in_the_paper():
    c = case("They promised a loan of 50000 rupees and took 3000.", 3000)
    story = "They promised a loan of {OTHER} and took {AMOUNT_1}."
    bank = next(d for d in drafts.build(c, story) if d.channel == "bank")
    assert "a loan of [number left out] and took ₹3,000." in bank.body and not bank.used_template
    assert "{OTHER}" in drafts.meanings(c)


def test_an_amount_used_more_often_than_in_the_story_is_rejected():
    """Seen live: "I had won a lottery of {AMOUNT_1}. He took {AMOUNT_1} from me", when the prize was another amount in words."""
    words = "He said I won a prize of twenty-five thousand and took two thousand as tax."
    assert guard.too_often("I won {AMOUNT_1}. He took {AMOUNT_1}.", words) == ["{AMOUNT_1}"]
    assert guard.too_often("He took {AMOUNT_1}. I also saw a payment of {OTHER}.", words) == ["{OTHER}"]
    assert guard.too_often("He said I won a prize. He took {AMOUNT_1}.", words) == []
    twice = "I paid {AMOUNT_1}. Yes, {AMOUNT_1}! They promised {OTHER}."
    assert guard.too_often("I paid {AMOUNT_1}, really {AMOUNT_1}, for {OTHER}.", twice) == []


def test_the_papers_then_use_the_standard_text():
    c = case("He said I won a prize of twenty-five thousand and took two thousand as tax.", 2000)
    bank = next(d for d in drafts.build(c, "I won {AMOUNT_1}. He took {AMOUNT_1}.") if d.channel == "bank")
    assert bank.used_template and "I won" not in bank.body
