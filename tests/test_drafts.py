from golden_hour import drafts
from golden_hour.models import CaseFile, Policy, Verdict
from tests.helpers import at, facts, pay


def case(**kw):
    return CaseFile(id="c1", facts=facts(), policy=Policy(active=True, cover_left_paise=10_000_00, number="DEMO-1"),
                    payments=[pay(7000), pay(5000, utr="999988887777", pid="p2", sources=("screenshot",))], **kw)


def test_every_draft_has_total_and_utrs():
    out = drafts.build(case(), None)
    assert [d.channel for d in out] == ["1930", "ncrp", "upi_app", "bank", "insurer"]
    for d in out:
        assert "₹12,000" in d.body and "612345678901" in d.body and "999988887777" in d.body
        assert "from screenshot, not in Paytm history" in d.body
        assert "you will get" not in d.body.lower() and d.status == "draft"


def test_good_narrative_is_used_and_filled():
    ncrp = drafts.build(case(), "A caller posed as support and took {TOTAL}.")[1]
    assert "took ₹12,000." in ncrp.body and not ncrp.used_template


def test_narrative_with_its_own_number_is_dropped():
    ncrp = drafts.build(case(), "A caller took 99000 rupees.")[1]
    assert ncrp.used_template and "99000" not in ncrp.body


def test_insurer_checklist():
    text = " ".join(by_channel(case())["insurer"].checklist).lower()
    assert "bank statement" in text and "cannot refund" in text and "acknowledgement" in text


def test_everyone_is_told_to_look_for_frozen_money():
    c = case()
    c.policy = None
    assert "mrm-ncrp.mha.gov.in" in " ".join(by_channel(c)["ncrp"].checklist)


def by_channel(c):
    return {d.channel: d for d in drafts.build(c, None)}


def test_bank_letter_asks_for_what_rbi_makes_the_bank_do():
    now = by_channel(case())["bank"].body
    assert "complaint number" in now and "date and time" in now and "in writing" in now and "90 days" in now
    assert "45 days" not in now and "compensation" not in now  # those rules start on 1 Jan 2027
    c = case()
    c.payments = [pay(7000, at(2027, 1, 5))]
    later = by_channel(c)["bank"].body
    assert "45 days" in later and "application form" in later and "90 days" not in later


def test_bank_letter_never_says_already_reported():
    assert "acknowledgement no. (if you have it): ____" in by_channel(case())["bank"].body


def test_rbi_form_is_official_text_and_only_when_it_may_apply():
    c = case()
    assert "rbi_form" not in by_channel(c)
    c.rbi = Verdict(status="unclear", reason="x", decided_by="your bank")
    assert "rbi_form" not in by_channel(c)
    c.rbi = Verdict(status="may_apply", reason="x", limit_paise=10_200_00, decided_by="your bank")
    form = by_channel(c)["rbi_form"]
    for line in ("Application for Compensation for Small Value Fraudulent Electronic Banking Transactions",
                 "declare that I have not previously availed such a compensation from any bank",
                 "I will be liable to refund the compensation received", "Unique Customer Identification Code"):
        assert line in form.body
    assert "₹" not in form.body.replace("₹____", "")  # the bank sets the amount
    assert "bank gives you this form" in form.checklist[0]


def test_1930_number_is_reused_on_the_portal():
    d = by_channel(case())
    assert "14-digit" in " ".join(d["1930"].checklist) and "1930" in " ".join(d["ncrp"].checklist)


def test_ombudsman_is_the_next_step_after_the_bank():
    assert "cms.rbi.org.in" in " ".join(by_channel(case())["bank"].checklist)
