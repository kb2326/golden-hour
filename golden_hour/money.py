"""Money is integer paise. Times are timezone-aware IST."""
from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30), "IST")


def now() -> datetime:
    return datetime.now(IST)


def inr(paise: int) -> str:
    """Format paise with Indian digit grouping: 12345650 -> ₹1,23,456.50"""
    rupees, rest = divmod(paise, 100)
    s = str(rupees)
    head, tail = s[:-3], s[-3:]
    groups = []
    while head:
        groups.insert(0, head[-2:])
        head = head[:-2]
    return "₹" + ",".join(groups + [tail]) + (f".{rest:02d}" if rest else "")


def when(t: datetime | None) -> str:
    return t.astimezone(IST).strftime("%d %b %Y, %I:%M %p IST") if t else "time not known"
