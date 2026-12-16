"""What the core needs from AI. Sarvam implements these; tests use fakes."""
from typing import Protocol

from .models import Evidence, StoryFacts


class ProviderError(Exception):
    """user_message is safe to show. Never put keys or raw responses in it."""

    def __init__(self, user_message: str):
        super().__init__(user_message)
        self.user_message = user_message


class SpeechToText(Protocol):
    def transcribe(self, audio: bytes, filename: str) -> str: ...


class StoryReader(Protocol):
    def read_story(self, story: str) -> StoryFacts: ...


class ScreenshotReader(Protocol):
    def read_screenshot(self, image: bytes, filename: str) -> Evidence: ...


class NarrativeWriter(Protocol):
    def write_narrative(self, story: str, values: dict[str, str]) -> str:
        """Translate the user's own story. values maps each placeholder to what it stands for."""
        ...


class AI(SpeechToText, StoryReader, ScreenshotReader, NarrativeWriter, Protocol):
    pass
