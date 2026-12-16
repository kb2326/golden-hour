"""Turn text read from a screenshot into typed values. Unreadable means None, never a guess."""
import re
import unicodedata
from datetime import datetime
from decimal import Decimal, InvalidOperation

from ..money import IST

FORMATS = ["%d %b %Y %I:%M %p", "%d %B %Y %I:%M %p", "%d %b %Y %H:%M", "%d %B %Y %H:%M", "%I:%M %p %d %b %Y",
           "%I:%M %p %d %B %Y", "%d/%m/%Y %I:%M %p", "%d/%m/%Y %H:%M", "%d-%m-%Y %H:%M", "%d %b %Y %I:%M:%S %p",
           "%d/%m/%Y %H:%M:%S", "%d-%m-%Y %H:%M:%S", "%b %d %Y %I:%M %p", "%B %d %Y %I:%M %p"]


def paise(text) -> int | None:
    found = re.search(r"\d[\d,]*(?:\.\d{1,2})?", str(text or ""))
    if not found:
        return None
    try:
        value = int(Decimal(found.group().replace(",", "")) * 100)
    except InvalidOperation:
        return None
    return value or None


def utr(text) -> str | None:
    found = re.search(r"(?<!\d)\d{12}(?!\d)", re.sub(r"\s", "", str(text or "")))
    return found.group() if found else None


def timestamp(text) -> datetime | None:
    clean = re.sub(r"\b(at|on|IST)\b|[,|•]", " ", str(text or ""), flags=re.I)
    clean = re.sub(r"(?<=\d)(am|pm)\b", r" \1", " ".join(clean.split()), flags=re.I)
    for f in FORMATS:
        try:
            return datetime.strptime(clean, f).replace(tzinfo=IST)
        except ValueError:
            pass
    return None


def name(text) -> str | None:
    """A scammer picks their own payee name, so keep only name-like characters and cut it short."""
    clean = "".join(c if c.isalnum() or unicodedata.category(c).startswith("M") or c in " .&'/-\u200c\u200d" else " " for c in str(text or ""))
    return " ".join(clean.split())[:60].strip() or None


def vpa(text) -> str | None:
    found = re.fullmatch(r"[A-Za-z0-9._\-]{2,64}@[A-Za-z0-9.\-]{2,32}", str(text or "").strip())
    return found.group() if found else None


def items(text) -> list[str]:
    return [x for x in (p.strip() for p in re.split(r"[,\n;]", str(text or ""))) if x]
