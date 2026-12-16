"""Build the four drafts from the case file. Templates are fixed; only the narrative may come from AI."""
from . import guard
from .models import CaseFile, CaseKind, Draft, Payment, ScamType
from .money import inr, when
from .rules import engine

SCAM_NAMES = {
    ScamType.digital_arrest: "fake police / digital arrest", ScamType.fake_customer_care: "fake customer care",
    ScamType.investment_task: "investment or task scam", ScamType.kyc_bill_cutoff: "fake KYC or bill cut-off",
    ScamType.receive_money_qr: '"receive money" QR or collect request', ScamType.loan_app: "loan app fraud",
    ScamType.other: "online payment fraud",
}
NARRATIVE = "I was deceived into making the payments listed here, {TOTAL} in all. I did not receive any goods or service for them."
ADVICE = {
    CaseKind.scam_loss: ["Do not pay anyone who says they can recover your money. That is a second scam.",
                         "Change your UPI PIN, and remove any screen-sharing app you were told to install."],
    CaseKind.near_miss: ["You have not lost money. End the call and do not reply.", "Do not install any app, scan any QR or share an OTP or PIN.",
                         "Report the number on 1930 or on Chakshu (sancharsaathi.gov.in)."],
    CaseKind.failed_payment: ["This looks like a failed payment, not a scam.", "Open the payment in your app and raise a dispute. Your bank checks it."],
    CaseKind.non_delivery: ["This looks like an order problem, not a payment scam.", "Ask the seller first, then use the National Consumer Helpline (1915)."],
    CaseKind.wrong_upi_id: ["This looks like a payment to the wrong person, not a scam.", "Ask your bank to request the money back. The receiver must agree."],
}
CALL = {
    "en": "Hello. I have lost money in a UPI fraud. Please register my complaint and try to freeze the money. Total lost: {TOTAL}.",
    "hi": "नमस्ते। मेरे साथ UPI धोखाधड़ी हुई है। कृपया मेरी शिकायत दर्ज करें और पैसे रोकने की कोशिश करें। कुल नुकसान: {TOTAL}।",
    "ta": "வணக்கம். UPI மோசடியில் பணத்தை இழந்துவிட்டேன். என் புகாரைப் பதிவு செய்து, பணத்தை முடக்க முயற்சி செய்யுங்கள். மொத்த இழப்பு: {TOTAL}.",
}


def source_label(p: Payment) -> str:
    return "in Paytm history" if "passbook" in p.sources else "from screenshot, not in Paytm history"


def placeholders(case: CaseFile) -> dict[str, str]:
    values = {"{TOTAL}": inr(engine.total(case.payments))}
    for i, p in enumerate(case.payments, 1):
        values |= {f"{{AMOUNT_{i}}}": inr(p.amount_paise), f"{{UTR_{i}}}": p.utr or "UTR not known",
                   f"{{TIME_{i}}}": when(p.paid_at), f"{{PAYEE_{i}}}": p.payee_name or p.payee_vpa or "payee not known"}
    return values


def meanings(case: CaseFile) -> dict[str, str]:
    """What each placeholder means, for the AI. Only values code has parsed: payee names are third-party text, so they are never sent."""
    out = {"{TOTAL}": f"the total lost, {inr(engine.total(case.payments))}"}
    for i, p in enumerate(case.payments, 1):
        out |= {f"{{AMOUNT_{i}}}": f"the amount of payment {i}, {inr(p.amount_paise)}", f"{{TIME_{i}}}": f"the time of payment {i}, {when(p.paid_at)}",
                f"{{UTR_{i}}}": f"the transaction ID of payment {i}", f"{{PAYEE_{i}}}": f"whoever received payment {i}"}
    return out


def _payments(case: CaseFile) -> str:
    return "\n".join(
        f"{i}. {inr(p.amount_paise)} | UTR {p.utr or 'not known'} | {when(p.paid_at)} | "
        f"to {p.payee_name or 'name not known'} ({p.payee_vpa or 'UPI ID not known'}) | {source_label(p)}"
        for i, p in enumerate(case.payments, 1))


def build(case: CaseFile, narrative: str | None) -> list[Draft]:
    """Only a scam loss gets complaint drafts. Other cases get advice, and never a police complaint."""
    if case.facts.kind is not CaseKind.scam_loss or not case.payments:
        return []
    values, used_template = placeholders(case), False
    try:
        if not narrative:
            raise guard.GuardError("no AI narrative")
        story = guard.fill(narrative, values)
    except guard.GuardError:
        story, used_template = guard.fill(NARRATIVE, values), True

    facts, pays = case.facts, _payments(case)
    scam = SCAM_NAMES[facts.scam_type]
    suspects = "\n".join(f"- {x}" for x in [*facts.phones, *facts.upi_ids, *facts.links]) or "- none given"
    total = f"Total: {values['{TOTAL}']}"
    policy = case.policy.number if case.policy else "not found"
    limit = case.cover.limit_paise if case.cover else None

    bodies = {
        "1930": (f"{guard.fill(CALL[facts.language], values)}\n\nRead these out:\n{pays}",
                 ["Keep your bank account number ready", "Write down the complaint or acknowledgement number"], False),
        "ncrp": (f"Category: Online financial fraud (UPI)\nType: {scam}\n{total}\n\nWhat happened:\n{story}\n\n"
                 f"Payments:\n{pays}\n\nSuspect details (as given by the user):\n{suspects}",
                 ["Log in with your own phone OTP", "Attach the screenshots", "Save the acknowledgement"], used_template),
        "bank": (f"Subject: Fraudulent UPI payments, request to dispute and to mark the beneficiary\n{total}\n\n{story}\n\n"
                 f"Payments:\n{pays}\n\nIf the amount cannot be refunded, please confirm that in writing for my insurer.",
                 ["Ask for a complaint number", "Ask for a written reply if the bank cannot refund"], used_template),
        "insurer": (f"Policy: {policy}\nType: {scam}\n{total}\n"
                    + (f"Amount claimed: up to {inr(limit)} (HDFC ERGO decides)\n" if limit else "")
                    + f"\nWhat happened:\n{story}\n\nPayments:\n{pays}",
                    ["Bank statement with the fraud payments marked", "Bank's written reply that it cannot refund (can follow later)",
                     "1930 or cybercrime.gov.in acknowledgement", "Police report or FIR, only if the insurer asks"], used_template),
    }
    return [Draft(channel=s.channel, title=s.title, body=bodies[s.channel][0], checklist=bodies[s.channel][1],
                  used_template=bodies[s.channel][2]) for s in engine.route(facts) if s.channel != "insurer" or case.policy]
