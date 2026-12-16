"""Synthetic passbook and policy. Times are relative to now so a live demo always has running timers."""
import json
from datetime import datetime, timedelta
from pathlib import Path

from . import money
from .models import Payment, Policy

PATH = Path(__file__).parent.parent / "data" / "passbook.json"


def demo_now() -> datetime:
    """Rounded down to 10 minutes, so receipts made a moment ago show the same times as the history."""
    now = money.now()
    return now.replace(minute=now.minute // 10 * 10, second=0, microsecond=0)


def load(now: datetime | None = None) -> tuple[list[Payment], Policy]:
    now = now or demo_now()
    raw = json.loads(PATH.read_text(encoding="utf-8"))
    book = [Payment(id=p["id"], amount_paise=p["rupees"] * 100, utr=p["utr"],
                    paid_at=now - timedelta(minutes=p["minutes_ago"]), payee_vpa=p["payee_vpa"],
                    payee_name=p["payee_name"], sources={"passbook"}) for p in raw["payments"]]
    pol = raw["policy"]
    return book, Policy(active=pol["active"], cover_left_paise=pol["cover_left_rupees"] * 100, number=pol["number"])
