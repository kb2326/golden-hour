"""Offline demo: fixed rules stand in for the AI, for when the venue wifi or the AI credit fails.

Clearly labelled on the page. It understands the demo stories, the sample receipts in data/receipts and simple
letters, using keywords. It is not AI and must never be shown as AI. Everything after it (matching, rules, guard,
agent rules, approvals) is the real code.
"""
import json
import re
from datetime import datetime
from pathlib import Path

from ..models import CaseKind, Evidence, Letter, ScamType, StoryFacts

RECEIPTS = Path(__file__).parent.parent.parent / "data" / "receipts"
DEMO_STORY = ("கஸ்டமர் கேர்ல இருந்து பேசுறேன்னு சொன்னாங்க. ரீஃபண்ட் தரோம்னு சொல்லி முதல்ல ஏழாயிரம் ரூபாய் அனுப்ப சொன்னாங்க, "
              "அப்புறம் இன்னும் ஐயாயிரம் அனுப்பிட்டேன். அப்புறம் தான் ஏமாந்துட்டேன்னு தெரிஞ்சது.")
BANK_LETTER = ("Demo Bank. Reply to your complaint about UPI payments. Dear Customer, We have examined your complaint. Our records show "
               "that the payments were made from your registered phone and approved with your UPI PIN. We therefore regret that "
               "the bank cannot refund the amount. Customer Care, Demo Bank")

# Spoken amounts the demo stories use. Digits are read by a pattern below.
WORDS = {"ஏழாயிரம்": 7000, "ஐயாயிரம்": 5000, "இரண்டாயிரத்து ஐநூறு": 2500, "பத்தாயிரம்": 10000, "सात हज़ार": 7000,
         "पाँच हज़ार": 5000, "दस हज़ार": 10000, "seven thousand": 7000, "five thousand": 5000, "ten thousand": 10000}
TYPES = [(ScamType.digital_arrest, r"police|cbi|arrest|customs|warrant|court|போலீஸ்|पुलिस"),
         (ScamType.fake_customer_care, r"customer ?care|refund|anydesk|கஸ்டமர்|ரீஃபண்ட்|कस्टमर|रिफंड"),
         (ScamType.investment_task, r"invest|trading|task|telegram|returns|निवेश"),
         (ScamType.kyc_bill_cutoff, r"kyc|electricity|power|bill|cut|மின்|बिजली"),
         (ScamType.receive_money_qr, r"\bqr\b|scan"),
         (ScamType.loan_app, r"\bloan\b|லோன்|लोन")]
NOT_PAID = r"not paid|have not paid|did not pay|didn't pay|did not send|அனுப்பவில்லை|கட்டவில்லை|नहीं भेजे|नहीं दिए"
OTP = r"\b(?:otp|u?pin)\b|ஓடிபி|ओटीपी"
OTP_NO = r"(?:did not|didn't|never|not) (?:share|give|tell)|சொல்லவில்லை|नहीं बताया"

LETTER_WORDS = [("money_held", r"on hold|lien|frozen"), ("refused", r"cannot refund|unable to refund|नहीं कर सकते"),
                ("accepted", r"credited|approved|will be paid|refunded"), ("needs_document", r"please (?:send|submit|share)"),
                ("refused", r"regret")]

PRIORITY = ["check_frozen_money", "get_claim_status", "check_deadlines", "attach_letter_to_claim", "prepare_refund_request",
            "set_reminder", "prepare_ombudsman_complaint", "finish"]


def pick_in_order(tools: list[dict]) -> str:
    """A careful order: look first, then prepare, then stop. Code still decides what is allowed."""
    offered = [t["function"]["name"] for t in tools]
    return next((name for name in PRIORITY if name in offered), offered[0] if offered else "finish")


class ScriptedAI:
    provider = "scripted"
    models = {job: "scripted-rules" for job in ("transcribe", "read_screenshot", "read_story", "write_narrative", "read_letter", "pick_step")}

    def transcribe(self, audio: bytes, filename: str) -> str:
        return DEMO_STORY

    def read_story(self, story: str) -> StoryFacts:
        low = story.lower()
        amounts = [int(a.replace(",", "")) for a in re.findall(r"(?:₹|rs\.?|rupees?|रुपये)?\s?(\d{1,3}(?:,\d{3})+|\d{2,6})\b", low)
                   if not re.fullmatch(r"\d{10}", a)]
        amounts += [v for w, v in WORDS.items() if w in low]
        kind_ = CaseKind.near_miss if re.search(NOT_PAID, low) else CaseKind.scam_loss
        scam = next((t for t, pattern in TYPES if re.search(pattern, low)), ScamType.other)
        otp = None
        if re.search(OTP, low):
            otp = not re.search(OTP_NO, low)
        script = "ta" if re.search(r"[\u0B80-\u0BFF]", story) else "hi" if re.search(r"[\u0900-\u097F]", story) else "en"
        return StoryFacts(kind=kind_, scam_type=scam, cues=[m.group() for _, p in TYPES if (m := re.search(p, low))][:2],
                          summary_en="Scripted demo reading of the story.", language=script,
                          mentioned_amounts_paise=[a * 100 for a in dict.fromkeys(amounts)] if kind_ is CaseKind.scam_loss else [],
                          phones=re.findall(r"\b[6-9]\d{9}\b", story), upi_ids=re.findall(r"[\w.\-]+@[a-z]+", low),
                          links=re.findall(r"https?://\S+", story), shared_otp_or_pin=otp)

    def read_screenshot(self, image: bytes, filename: str) -> Evidence:
        name = Path(filename).name
        if "letter" in name:
            return Evidence(id="", doc_type="notice", raw_text=BANK_LETTER)
        truth = json.loads((RECEIPTS / "truth.json").read_text(encoding="utf-8")) if (RECEIPTS / "truth.json").exists() else {}
        if name not in truth:
            return Evidence(id="", doc_type="other", raw_text="")
        t = truth[name]
        return Evidence(id="", doc_type="upi_receipt", amount_paise=t["amount_paise"], utr=t["utr"],
                        paid_at=datetime.fromisoformat(t["paid_at"]), payee_vpa=t["payee_vpa"])

    def write_narrative(self, story: str, meanings: dict[str, str]) -> str:
        return "Someone deceived me into making UPI payments. I lost {TOTAL} in total."

    def read_letter(self, text: str) -> Letter:
        low = text.lower()
        sender = ("insurer" if re.search(r"insur|claim", low) else "police" if re.search(r"police|cyber cell|पुलिस", low)
                  else "bank" if re.search(r"bank|बैंक|வங்கி", low) else "other")
        for outcome, pattern in LETTER_WORDS:  # in this order, so the clearest phrase becomes the quote
            m = re.search(pattern, low)
            if m:
                return Letter(sender=sender, outcome=outcome, quote=text[m.start():m.end()])
        return Letter(sender=sender, outcome="unclear")

    def pick_step(self, messages: list[dict], tools: list[dict]) -> tuple[str, dict]:
        return pick_in_order(tools), {}
