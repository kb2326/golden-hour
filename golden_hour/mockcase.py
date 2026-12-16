"""Simulated outside services: the police refund portal and the insurer's claim desk. Only this file is pretend."""
from .models import CaseFile, Payment


def held(case: CaseFile) -> list[Payment]:
    """Pretend the latest payment was stopped in time, which is when a freeze is most likely."""
    if not case.sample_frozen or not case.payments:
        return []
    return [max(case.payments, key=lambda p: p.paid_at.timestamp() if p.paid_at else 0)]


def claim_waiting_for(case: CaseFile) -> str | None:
    """What the insurer still needs: 'bank_refusal', or None when it has everything or there is no claim."""
    if not case.policy or not case.follow:
        return None
    sent = any(p.kind == "attach_to_claim" and p.status == "approved" for p in case.follow.proposals)
    return None if sent else "bank_refusal"
