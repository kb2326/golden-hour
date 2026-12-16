from golden_hour import drafts
from golden_hour.models import CaseFile, Policy
from tests.helpers import facts, pay


def case(**kw):
    return CaseFile(id="c1", facts=facts(), policy=Policy(active=True, cover_left_paise=10_000_00, number="DEMO-1"),
                    payments=[pay(7000), pay(5000, utr="999988887777", pid="p2", sources=("screenshot",))], **kw)


def test_every_draft_has_total_and_utrs():
    out = drafts.build(case(), None)
    assert [d.channel for d in out] == ["1930", "ncrp", "bank", "insurer"]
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
    text = " ".join(drafts.build(case(), None)[3].checklist).lower()
    assert "bank statement" in text and "cannot refund" in text and "acknowledgement" in text
