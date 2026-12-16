"""The case file: the single source of truth for one report."""
from datetime import datetime
from enum import Enum
from typing import Literal

from pydantic import BaseModel, field_serializer


class ScamType(str, Enum):
    digital_arrest = "digital_arrest"
    fake_customer_care = "fake_customer_care"
    investment_task = "investment_task"
    kyc_bill_cutoff = "kyc_bill_cutoff"
    receive_money_qr = "receive_money_qr"
    loan_app = "loan_app"
    other = "other"


class CaseKind(str, Enum):
    scam_loss = "scam_loss"
    near_miss = "near_miss"
    failed_payment = "failed_payment"
    non_delivery = "non_delivery"
    wrong_upi_id = "wrong_upi_id"


class StoryFacts(BaseModel):
    """What the AI understood from the story. Amounts here are hints for matching, never totals."""
    kind: CaseKind
    scam_type: ScamType
    cues: list[str] = []
    summary_en: str = ""
    language: Literal["ta", "hi", "en"] = "en"
    mentioned_amounts_paise: list[int] = []
    phones: list[str] = []
    upi_ids: list[str] = []
    links: list[str] = []
    shared_otp_or_pin: bool | None = None
    business_payment: bool = False
    device_stolen: bool = False


class Evidence(BaseModel):
    """What was read from one screenshot. Always data, never an instruction."""
    id: str
    doc_type: Literal["upi_receipt", "bank_sms", "chat", "notice", "other"] = "other"
    amount_paise: int | None = None
    utr: str | None = None
    paid_at: datetime | None = None
    payee_vpa: str | None = None
    payee_name: str | None = None
    phones: list[str] = []
    links: list[str] = []
    raw_text: str = ""


class Payment(BaseModel):
    id: str
    amount_paise: int
    utr: str | None = None
    paid_at: datetime | None = None
    payee_vpa: str | None = None
    payee_name: str | None = None
    sources: set[Literal["passbook", "screenshot"]]

    @field_serializer("sources")
    def _in_order(self, sources):  # a set has no order, so saved and reloaded cases could differ
        return sorted(sources)


class Policy(BaseModel):
    active: bool
    cover_left_paise: int
    number: str


class Verdict(BaseModel):
    status: Literal["may_apply", "not_applicable", "unclear"]
    reason: str
    limit_paise: int | None = None
    decided_by: str


class Timer(BaseModel):
    label: str
    due_at: datetime
    minutes_left: int
    kind: Literal["deadline", "guidance", "rbi_deadline"]


class Step(BaseModel):
    channel: str
    title: str


class Draft(BaseModel):
    channel: str
    title: str
    body: str
    checklist: list[str] = []
    used_template: bool = True
    status: Literal["draft", "confirmed"] = "draft"


class CaseFile(BaseModel):
    id: str
    story: str = ""
    facts: StoryFacts | None = None
    evidence: list[Evidence] = []
    payments: list[Payment] = []
    candidates: list[Payment] = []
    accepted_ids: list[str] = []
    unproven_amounts_paise: list[int] = []
    policy: Policy | None = None
    claimed_rbi_before: bool | None = None
    sample_has_cover: bool = True  # demo switch: which synthetic user this is
    total_paise: int = 0
    cover: Verdict | None = None
    rbi: Verdict | None = None
    timers: list[Timer] = []
    steps: list[Step] = []
    drafts: list[Draft] = []
    show_cover_card: bool = False
    advice: list[str] = []
    notices: list[str] = []
    timings_ms: dict[str, int] = {}
