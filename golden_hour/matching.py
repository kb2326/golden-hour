"""Link screenshots and story amounts to payments. Code decides; nothing is guessed."""
from datetime import timedelta

from pydantic import BaseModel

from .models import Evidence, Payment, StoryFacts

WINDOW = timedelta(minutes=2)
PROOF = {"upi_receipt", "bank_sms"}


class MatchResult(BaseModel):
    payments: list[Payment] = []
    candidates: list[Payment] = []
    unproven_amounts_paise: list[int] = []


def match(facts: StoryFacts, evidence: list[Evidence], passbook: list[Payment],
          accepted_ids: list[str] = ()) -> MatchResult:
    found: dict[str, Payment] = {}
    maybe: dict[str, Payment] = {}

    def add(p: Payment, source: str | None = None):
        kept = found.setdefault(p.id, p.model_copy(deep=True))
        if source:
            kept.sources.add(source)

    for p in passbook:
        if p.id in accepted_ids:
            add(p)

    for e in evidence:
        if e.doc_type not in PROOF:
            continue
        same_utr = [p for p in passbook if e.utr and p.utr == e.utr]
        if same_utr:
            row = same_utr[0]
            if e.amount_paise in (None, row.amount_paise):
                add(row, "screenshot")
            else:  # same UTR, different amount: a misread or an edited image, so the user must check
                maybe[row.id] = row
            continue
        if e.amount_paise is None:
            continue
        if not e.utr:
            rows = [p for p in passbook if p.amount_paise == e.amount_paise
                    and (e.paid_at is None or p.paid_at is None or abs(p.paid_at - e.paid_at) <= WINDOW)]
            if len(rows) == 1 and e.paid_at:
                add(rows[0], "screenshot")
                continue
            if rows:
                maybe.update({p.id: p for p in rows})
                continue
        key = f"shot:{e.utr or (e.amount_paise, e.paid_at)}"
        add(Payment(id=key, amount_paise=e.amount_paise, utr=e.utr, paid_at=e.paid_at, payee_vpa=e.payee_vpa,
                    payee_name=e.payee_name, sources={"screenshot"}))

    unproven = []
    known = {p.amount_paise for p in found.values()}
    known.add(sum(p.amount_paise for p in found.values()))
    for amount in dict.fromkeys(facts.mentioned_amounts_paise):
        if amount in known:
            continue
        rows = [p for p in passbook if p.amount_paise == amount]
        if rows:
            maybe.update({p.id: p for p in rows})
        else:
            unproven.append(amount)

    in_order = sorted(found.values(), key=lambda p: (p.paid_at is None, p.paid_at.timestamp() if p.paid_at else 0))
    return MatchResult(payments=in_order, unproven_amounts_paise=unproven,
                       candidates=[p.model_copy(deep=True) for i, p in maybe.items() if i not in found])
