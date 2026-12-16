from datetime import datetime

from golden_hour.models import CaseKind, Evidence, Payment, ScamType, StoryFacts
from golden_hour.money import IST


def at(y, mo, d, h=0, mi=0):
    return datetime(y, mo, d, h, mi, tzinfo=IST)


def facts(**kw):
    base = dict(kind=CaseKind.scam_loss, scam_type=ScamType.fake_customer_care,
                cues=["refund"], summary_en="A caller posed as customer care.", language="ta",
                shared_otp_or_pin=False)
    return StoryFacts(**{**base, **kw})


def pay(rupees, when=None, utr="612345678901", pid="p1", sources=("passbook",)):
    return Payment(id=pid, amount_paise=rupees * 100, utr=utr, paid_at=when or at(2026, 12, 16, 18),
                   payee_vpa="help@fakebank", payee_name="Help Desk", sources=set(sources))


def shot(rupees=None, utr=None, when=None, eid="e1", **kw):
    return Evidence(id=eid, doc_type="upi_receipt", amount_paise=None if rupees is None else rupees * 100,
                    utr=utr, paid_at=when, **kw)
