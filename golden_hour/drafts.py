"""Build the four drafts from the case file. Templates are fixed; only the narrative may come from AI."""
import re

from . import guard
from .adapters import parse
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
                         "Change your UPI PIN, and remove any screen-sharing app you were told to install.",
                         "If your bank refuses or does not answer in time, complain to the RBI Ombudsman for free at cms.rbi.org.in."],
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

# RBI/2026-27/167, Annex II(1), word for word. The bank gives it to the customer, and the bank fills in the amount.
RBI_FORM = """The Branch Manager,
____________________ Bank
____________________ Branch          Date: ____________

Madam / Dear Sir,

Application for Compensation for Small Value Fraudulent Electronic Banking Transactions

Please refer to my complaint lodged with National Cyber Crime Reporting Portal (https://cybercrime.gov.in/Default.aspx) / National Cyber Crime Helpline (1930) with reference / complaint no. ____________ (copy enclosed) regarding the fraudulent electronic banking transaction(s) in my bank account / credit card no. ____________.

2. I understand that compensation for small value fraudulent electronic banking transactions is available to an individual only once and declare that I have not previously availed such a compensation from any bank.

3. As per the advice dated ____________ received from the bank, an amount of ₹____________ (Rupees ____________ only) may please be credited to my aforesaid bank account / credit card.

4. I understand that in case of my claim being established as 'false' or 'repeated claims' in future, I will be liable to refund the compensation received.

5. I authorise the bank to debit the additional amount received by me over and above the amount lost in the fraudulent electronic banking transaction(s) if any subsequent recovery is credited to my account.

Signature of the applicant:
Name of applicant: ____________
Unique Customer Identification Code: ____________
Address: ____________
Contact No.: ____________
Email Address: ____________"""


def source_label(p: Payment) -> str:
    return "in Paytm history" if "passbook" in p.sources else "from screenshot, not in Paytm history"


def placeholders(case: CaseFile) -> dict[str, str]:
    values = {"{TOTAL}": inr(engine.total(case.payments)), "{OTHER}": "[number left out]"}
    for i, p in enumerate(case.payments, 1):
        values |= {f"{{AMOUNT_{i}}}": inr(p.amount_paise), f"{{UTR_{i}}}": p.utr or "UTR not known",
                   f"{{TIME_{i}}}": when(p.paid_at), f"{{PAYEE_{i}}}": p.payee_name or p.payee_vpa or "payee not known"}
    return values


def meanings(case: CaseFile) -> dict[str, str]:
    """What each placeholder means, for the AI. Only values code has parsed: payee names are third-party text, so they are never sent."""
    out = {"{TOTAL}": f"the total lost, {inr(engine.total(case.payments))}", "{OTHER}": "a number that is not one of the payments"}
    for i, p in enumerate(case.payments, 1):
        out |= {f"{{AMOUNT_{i}}}": f"the amount of payment {i}, {inr(p.amount_paise)}", f"{{TIME_{i}}}": f"the time of payment {i}, {when(p.paid_at)}",
                f"{{UTR_{i}}}": f"the transaction ID of payment {i}", f"{{PAYEE_{i}}}": f"whoever received payment {i}"}
    return out


# A number with any rupee sign or word around it, in English, Hindi or Tamil. \d also matches Hindi and Tamil digits.
NUMBER = re.compile(r"(?:(?:₹|\brs\b\.?|\binr\b)\s*)?\d+(?:,\d+)*(?:\.\d+)?(?:\s*(?:/-|rupees?\b|rs\b|रुपये|रुपए|रुपया|ரூபாய்))?", re.I)


def story_for_ai(case: CaseFile) -> str:
    """The story for the writing step. A payment's amount becomes its placeholder and any other number becomes {OTHER},
    so the AI copies placeholders and does not handle the numbers. The papers show {OTHER} as "[number left out]"."""
    known: dict[int, str] = {}
    for i, p in enumerate(case.payments, 1):
        known.setdefault(p.amount_paise, f"{{AMOUNT_{i}}}")
    known.setdefault(engine.total(case.payments), "{TOTAL}")
    return NUMBER.sub(lambda m: known.get(parse.paise(m.group()), "{OTHER}"), case.story)


def _payments(case: CaseFile) -> str:
    return "\n".join(
        f"{i}. {inr(p.amount_paise)} | UTR {p.utr or 'not known'} | {when(p.paid_at)} | "
        f"to {p.payee_name or 'name not known'} ({p.payee_vpa or 'UPI ID not known'}) | {source_label(p)}"
        for i, p in enumerate(case.payments, 1))


def _bank_letter(case: CaseFile, total: str, story: str, pays: str) -> str:
    """Asks for what RBI's directions already make the bank do, using the rule in force on the payment date."""
    days, new_rule = engine.bank_decides_within_days(case.payments), engine.rbi_2027(case.payments)
    asks = ["Register this as a complaint and send me the complaint number, with the date and time you received it.",
            "Stop any further fraudulent payments from my account.",
            "Ask the receiving bank to hold and return the money.",
            f"Give me your decision in writing, with reasons. RBI's directions allow at most {days} days for "
            + ("a fraud complaint within India." if new_rule else "complaints about unauthorised electronic payments.")]
    if case.policy:
        asks.append("If the amount cannot be refunded, please confirm that in writing for my insurer.")
    if new_rule:
        asks.append("If my complaint is eligible, give me the application form for RBI's small value fraud compensation.")
    return ("Subject: Complaint about fraudulent UPI payments\n"
            "Account no.: ____________   Registered mobile: ____________\n"
            "1930 / cybercrime.gov.in acknowledgement no. (if you have it): ____________\n"
            f"{total}\n\n{story}\n\nPayments:\n{pays}\n\nPlease:\n" + "\n".join(f"{i}. {a}" for i, a in enumerate(asks, 1)))


def build(case: CaseFile, narrative: str | None) -> list[Draft]:
    """Only a scam loss gets complaint drafts. Other cases get advice, and never a police complaint."""
    if case.facts.kind is not CaseKind.scam_loss or not case.payments:
        return []
    values, used_template = placeholders(case), False
    try:
        if not narrative:
            raise guard.GuardError("no AI narrative")
        if guard.too_often(narrative, story_for_ai(case)):
            raise guard.GuardError("AI text used an amount more often than the user did")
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
                 ["Keep your bank account number ready", "You get an SMS with a 14-digit number that starts with 3. Save it.",
                  "Then finish the complaint on cybercrime.gov.in with that number, today if you can"], False),
        "ncrp": (f"Category: Online financial fraud (UPI)\nType: {scam}\n{total}\n\nWhat happened:\n{story}\n\n"
                 f"Payments:\n{pays}\n\nSuspect details (as given by the user):\n{suspects}",
                 ["Already called 1930? Continue with that 14-digit number. Do not start a second complaint.",
                  "Log in with your own email and mobile number", "Attach the screenshots and bank statement", "Save the acknowledgement number",
                  "Some money may be frozen in time. Check later, free, at mrm-ncrp.mha.gov.in. Getting it back needs your own request."], used_template),
        "upi_app": (f"I was cheated into making these UPI payments. Please register a fraud complaint for each one.\n{total}\n\nPayments:\n{pays}",
                    ["Open each payment in the app you paid from, and choose Help or Report", "Save the complaint number for each payment",
                     "Do not wait for the reply. Tell your bank today too."], False),
        "bank": (_bank_letter(case, total, story, pays),
                 ["Tell the bank today. " + (f"RBI's scheme needs it within {engine.RULES['rbi']['report_within_days']['value']} days." if engine.rbi_2027(case.payments)
                  else f"Under today's RBI rule your protection can shrink after {engine.RULES['rbi_until_2026']['report_within_working_days']['value']} working days."),
                  "Save the complaint number and the bank's reply",
                  "Bank refuses, or is silent past its time limit? Complain free to the RBI Ombudsman at cms.rbi.org.in, within 90 days after that"], used_template),
        "insurer": (f"Policy: {policy}\nType: {scam}\n{total}\n"
                    + (f"Amount claimed: up to {inr(limit)} (HDFC ERGO decides)\n" if limit else "")
                    + f"\nWhat happened:\n{story}\n\nPayments:\n{pays}",
                    ["Call HDFC ERGO on 022 6234 6234, or use the self-help portal on its website", "Bank statement with the fraud payments marked", "Bank's written reply that it cannot refund (can follow later)",
                     "1930 or cybercrime.gov.in acknowledgement", "Police report or FIR, only if the insurer asks"], used_template),
    }
    out = [Draft(channel=s.channel, title=s.title, body=bodies[s.channel][0], checklist=bodies[s.channel][1],
                  used_template=bodies[s.channel][2]) for s in engine.route(facts) if s.channel != "insurer" or case.policy]
    if case.rbi and case.rbi.status == "may_apply":
        out.append(Draft(channel="rbi_form", title="RBI compensation form (later)", body=RBI_FORM, checklist=[
            "Keep this for later: your bank gives you this form after it accepts your complaint",
            "The bank tells you the amount. Copy it from the bank's letter.", "Attach a copy of your 1930 or cybercrime.gov.in complaint",
            f"The bank must then pay within {engine.RULES['rbi']['bank_pays_within_days']['value']} days"]))
    return out
