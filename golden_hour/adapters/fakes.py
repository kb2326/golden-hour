"""Offline stand-ins for tests and UI work. Never used in the demo."""
from ..models import CaseKind, Evidence, Letter, ScamType, StoryFacts
from ..ports import ProviderError


class FakeAI:
    def __init__(self, facts=None, evidence=None, narrative="A caller posed as customer care and took {TOTAL}.", fail=(),
                 letter=None, actions=()):
        self.letter, self.actions, self.offered, self.messages = letter, list(actions), [], []
        self.facts = facts or StoryFacts(kind=CaseKind.scam_loss, scam_type=ScamType.fake_customer_care, cues=["refund"],
                                         summary_en="A caller posed as customer care.", shared_otp_or_pin=False)
        self.evidence, self.narrative, self.fail, self.calls = list(evidence or []), narrative, set(fail), []

    def _step(self, name):
        self.calls.append(name)
        if name in self.fail:
            raise ProviderError("The AI service did not answer. Please try again.")

    def transcribe(self, audio, filename):
        self._step("transcribe")
        return "I got a call about a refund"

    def read_story(self, story):
        self._step("read_story")
        return self.facts.model_copy(deep=True)

    def read_screenshot(self, image, filename):
        self._step("read_screenshot")
        return self.evidence.pop(0) if self.evidence else Evidence(id="", doc_type="other")

    def write_narrative(self, story, meanings):
        self._step("write_narrative")
        return self.narrative

    def read_letter(self, text):
        self._step("read_letter")
        return (self.letter or Letter(sender="bank", outcome="refused")).model_copy()

    def pick_step(self, messages, tools):
        self._step("pick_step")
        self.offered.append([t["function"]["name"] for t in tools])
        self.messages.append(messages)
        return self.actions.pop(0) if self.actions else ("finish", {"why": ""})
