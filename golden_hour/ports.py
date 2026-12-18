"""What the core needs from AI. Sarvam implements these; tests use fakes."""
from typing import Protocol

from .models import Evidence, Letter, StoryFacts


class ProviderError(Exception):
    """user_message is safe to show. Never put keys or raw responses in it. reason is a short code for the call log."""

    def __init__(self, user_message: str, reason: str = "provider_error"):
        super().__init__(user_message)
        self.user_message, self.reason = user_message, reason


class SpeechToText(Protocol):
    def transcribe(self, audio: bytes, filename: str) -> str: ...


class StoryReader(Protocol):
    def read_story(self, story: str) -> StoryFacts: ...


class ScreenshotReader(Protocol):
    def read_screenshot(self, image: bytes, filename: str) -> Evidence: ...


class NarrativeWriter(Protocol):
    def write_narrative(self, story: str, meanings: dict[str, str]) -> str:
        """Translate the user's own story. meanings must come from drafts.meanings: no text a third party wrote."""
        ...


class LetterReader(Protocol):
    def read_letter(self, text: str) -> Letter: ...


class StepPicker(Protocol):
    def pick_step(self, messages: list[dict], tools: list[dict]) -> tuple[str, dict]:
        """Choose one of the tools. Returns its name and arguments. It never runs anything."""
        ...


class AI(SpeechToText, StoryReader, ScreenshotReader, NarrativeWriter, LetterReader, StepPicker, Protocol):
    pass
