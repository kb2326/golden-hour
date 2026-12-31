"""AI text may not contain numbers or IDs of its own. It uses placeholders; code fills them."""
import re

PLACEHOLDER = re.compile(r"\{[^{}]*\}")
DIGITS = re.compile(r"\d+")  # \d matches every Unicode decimal digit, including Tamil and Devanagari
SMALL = ("one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|"
         "nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety")
# "seven thousand" is a number too. A small word counts only next to rupees, so "two officers" is allowed.
WORDS = re.compile(rf"\b(?:hundred|thousand|lakhs?|crores?)\b|\b(?:{SMALL})(?=[\s-]+(?:rupees?|rs)\b)", re.I)
UPI_ID = re.compile(r"[\w.\-]+@\w+")


class GuardError(ValueError):
    pass


def violations(text: str, allowed: set[str]) -> list[str]:
    bad = [p for p in PLACEHOLDER.findall(text) if p not in allowed]
    rest = PLACEHOLDER.sub(" ", text)
    return bad + UPI_ID.findall(rest) + DIGITS.findall(rest) + WORDS.findall(rest)


def too_often(text: str, story: str) -> list[str]:
    """Placeholders used more often than in the story the AI was given. An amount the user said in words may be used once."""
    return sorted(p for p in set(PLACEHOLDER.findall(text)) if text.count(p) > max(story.count(p), 0 if p == "{OTHER}" else 1))


def fill(text: str, values: dict[str, str]) -> str:
    bad = violations(text, set(values))
    if bad:
        raise GuardError(f"AI text had {len(bad)} value(s) of its own")
    return PLACEHOLDER.sub(lambda m: values[m.group()], text)
