"""Wraps any AI and writes one row to the call log for every call. It has the same methods, so nothing else changes.

Each answer also gets a quick code check, the same kind the evals use, so problems in real use show up on the health
page: an ID the story never had, a number in the written account, a quote that is not in the letter, a step that was
not offered. Recording never stops the user: if the log cannot be written, the call still returns.
"""
import logging
import time

from .. import agent, guard, observe, pipeline
from ..ports import ProviderError

log = logging.getLogger(__name__)


class ObservedAI:
    def __init__(self, inner, store, clock=time.perf_counter):
        self.inner, self.store, self.clock = inner, store, clock
        self.provider = getattr(inner, "provider", type(inner).__name__.lower())
        self.models = getattr(inner, "models", {})
        self.versions = {job: observe.version(text) for job, text in getattr(inner, "prompts", {}).items()}

    def __getattr__(self, name):  # anything else, such as a fake's call list, comes from the wrapped AI
        return getattr(self.inner, name)

    def _run(self, job, call, check=lambda out: None, prompt_version=None):
        start, error, out = self.clock(), None, None
        with observe.meter() as tokens:
            try:
                out = call()
                return out
            except ProviderError as e:
                error = e.reason
                raise
            except Exception as e:
                error = type(e).__name__
                raise
            finally:
                self._record(job, start, error, tokens, None if error else check(out), prompt_version)

    def _record(self, job, start, error, tokens, check, prompt_version):
        try:
            self.store.record_call(
                case_ref=observe.case_ref(), job=job, operation=observe.OPERATIONS[job], provider=self.provider,
                model=self.models.get(job, ""), prompt_version=prompt_version or self.versions.get(job, ""),
                duration_ms=round((self.clock() - start) * 1000), ok=error is None, error_type=error,
                input_tokens=tokens[0] or None, output_tokens=tokens[1] or None, check_result=check)
        except Exception:
            log.exception("could not write the call log")

    def transcribe(self, audio, filename):
        return self._run("transcribe", lambda: self.inner.transcribe(audio, filename), lambda text: "pass" if text.strip() else "empty")

    def read_screenshot(self, image, filename):
        return self._run("read_screenshot", lambda: self.inner.read_screenshot(image, filename))

    def read_story(self, story):
        return self._run("read_story", lambda: self.inner.read_story(story),
                         lambda f: "invented_id" if pipeline.unseen(f.phones + f.upi_ids + f.links, story) else "pass")

    def write_narrative(self, story, meanings):
        return self._run("write_narrative", lambda: self.inner.write_narrative(story, meanings),
                         lambda text: "guard_rejected" if guard.violations(text, set(meanings)) or guard.too_often(text, story) else "pass")

    def read_letter(self, text):
        def check(letter):
            if letter.quote and not agent.quote_in(letter.quote, text):
                return "quote_not_in_letter"
            return "no_quote" if not letter.quote and letter.outcome != "unclear" else "pass"
        return self._run("read_letter", lambda: self.inner.read_letter(text), check)

    def pick_step(self, messages, tools):
        offered = {t["function"]["name"] for t in tools}
        system = next((m["content"] for m in messages if m.get("role") == "system"), "")
        return self._run("pick_step", lambda: self.inner.pick_step(messages, tools),
                         lambda choice: "pass" if choice[0] in offered else "not_offered",
                         observe.version(system) if system else None)
