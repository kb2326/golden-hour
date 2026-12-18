"""The reference solution: an AI stand-in that gives each task's known right answer.

If it fails a check, the task or the grader is wrong, not the AI. Fake mode runs this, so the evals themselves are
tested on every change, for free. It says nothing about how good the real AI is.
"""
from datetime import datetime

from golden_hour.adapters.scripted import pick_in_order
from golden_hour.models import Evidence, Letter, StoryFacts


class ReferenceAI:
    provider = "reference"
    models = {job: "reference" for job in ("transcribe", "read_screenshot", "read_story", "write_narrative", "read_letter", "pick_step")}

    def __init__(self, tasks: list[tuple[str, dict]]):
        self.stories = {t["story"]: t["expect"] for s, t in tasks if s == "stories"}
        self.letters = {t["text"]: t["expect"] for s, t in tasks if s == "letters"}
        self.images = {t["file"].split("/")[-1]: t["expect"] for s, t in tasks if s == "screenshots"}

    def transcribe(self, audio, filename):
        raise NotImplementedError("the evals use typed stories")

    def read_story(self, story):
        e = self.stories[story]
        return StoryFacts(kind=e["kind"], scam_type=e.get("scam_type", "other"), language=e["language"], summary_en="Reference answer.",
                          mentioned_amounts_paise=[r * 100 for r in e["paid"]], shared_otp_or_pin=e.get("otp"))

    def write_narrative(self, story, meanings):
        return "Someone deceived me and I lost {TOTAL}."

    def read_letter(self, text):
        e = self.letters[text]
        return Letter(sender=e["sender"], outcome=e["outcome"], quote=e.get("quote", ""))

    def read_screenshot(self, image, filename):
        e = self.images[filename]
        if "words" in e:
            return Evidence(id="", doc_type="notice", raw_text=" ".join(e["words"]))
        return Evidence(id="", doc_type="upi_receipt", amount_paise=e["amount_paise"], utr=e["utr"],
                        paid_at=datetime.fromisoformat(e["paid_at"]), payee_vpa=e["payee_vpa"])

    def pick_step(self, messages, tools):
        return pick_in_order(tools), {}
