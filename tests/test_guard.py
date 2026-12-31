import pytest

from golden_hour import guard

OK = {"{TOTAL}", "{UTR_1}"}


@pytest.mark.parametrize("text", ["I lost 7000", "நான் ௭௦௦௦ இழந்தேன்", "मैंने ७००० खोए", "pay me@okaxis",
                                  "UTR {UTR_9}", "see {total}", "H1 refund",
                                  "I lost seven thousand rupees", "two lakh",
                                  "I lost fifty rupees", "Twenty-five rupees", "ninety Rs"])
def test_bad_text(text):
    assert guard.violations(text, OK)


def test_good_text():
    assert guard.violations("I lost {TOTAL} in payment {UTR_1}.", OK) == []


def test_small_words_that_are_not_money_are_fine():
    assert guard.violations("One caller said two officers would come.", OK) == []


def test_fill():
    assert guard.fill("Lost {TOTAL}", {"{TOTAL}": "₹12,000"}) == "Lost ₹12,000"
    with pytest.raises(guard.GuardError):
        guard.fill("Lost 500", {"{TOTAL}": "₹12,000"})
