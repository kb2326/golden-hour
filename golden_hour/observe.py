"""The flight recorder: one row per AI call, with names from OpenTelemetry's GenAI conventions. Never any text.

A row says which job ran, for which case (as a hash), on which model and prompt version, how long it took, whether it
worked, how many tokens it used, and what a code check thought of the answer. The story, letters, images and answers
are never stored.
"""
import contextvars
import hashlib
from contextlib import contextmanager
from pathlib import Path

import yaml

PRICES = yaml.safe_load((Path(__file__).parent / "prices.yaml").read_text(encoding="utf-8"))
OPERATIONS = {"read_story": "chat", "write_narrative": "chat", "read_letter": "chat", "pick_step": "chat",
              "transcribe": "transcribe", "read_screenshot": "extract"}  # the last two are our own names: the standard has none

_case = contextvars.ContextVar("case", default="")
_tokens = contextvars.ContextVar("tokens", default=None)


@contextmanager
def case(case_id: str):
    """Calls made inside this block are counted for this case."""
    token = _case.set(case_id)
    try:
        yield
    finally:
        _case.reset(token)


def set_case(case_id: str) -> None:
    """For a web request, whose context ends with the request."""
    _case.set(case_id)


def case_ref() -> str:
    """A hash, so the call log cannot be joined to a person without the case table."""
    case_id = _case.get()
    return hashlib.sha256(case_id.encode()).hexdigest()[:12] if case_id else ""


def version(prompt: str) -> str:
    """A prompt's version is a hash of its text, so any change to the words shows up in the log."""
    return hashlib.sha256(prompt.encode()).hexdigest()[:8]


def count_tokens(usage) -> None:
    """Called by an adapter after a model answers. Adds to the call that is being recorded, if any."""
    meter = _tokens.get()
    if meter is not None and usage is not None:
        meter[0] += getattr(usage, "prompt_tokens", 0) or 0
        meter[1] += getattr(usage, "completion_tokens", 0) or 0


@contextmanager
def meter():
    tokens = [0, 0]
    token = _tokens.set(tokens)
    try:
        yield tokens
    finally:
        _tokens.reset(token)


def cost_rupees(row: dict) -> float:
    """List-price estimate for one call. Fake and scripted calls cost nothing."""
    if not row["model"] or row["provider"] not in {"sarvam"}:
        return 0.0
    if row["job"] == "transcribe":
        return PRICES["speech_rupees_per_minute"] * PRICES["speech_minutes_per_clip"]
    if row["job"] == "read_screenshot":
        return PRICES["extract_rupees_per_page"]
    return ((row["input_tokens"] or 0) * PRICES["chat_rupees_per_million_input_tokens"]
            + (row["output_tokens"] or 0) * PRICES["chat_rupees_per_million_output_tokens"]) / 1_000_000


def as_span(row: dict) -> dict:
    """The row in OpenTelemetry's words, ready to send to Langfuse or any other OpenTelemetry tool later."""
    attributes = {
        "gen_ai.operation.name": row["operation"], "gen_ai.provider.name": row["provider"],
        "gen_ai.request.model": row["model"], "gen_ai.prompt.name": row["job"], "gen_ai.prompt.version": row["prompt_version"],
        "gen_ai.usage.input_tokens": row["input_tokens"], "gen_ai.usage.output_tokens": row["output_tokens"],
        "golden_hour.case.ref": row["case_ref"], "golden_hour.check": row["check_result"],
    }
    if not row["ok"]:
        attributes["error.type"] = row["error_type"]
    return {"name": f"{row['operation']} {row['model']}".strip(), "start": row["at"], "duration_ms": row["duration_ms"],
            "status": "OK" if row["ok"] else "ERROR", "attributes": attributes}
