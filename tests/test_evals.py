"""The evals themselves are tested: right answers pass, and each kind of wrong answer fails its own check."""
from evals import run, suites
from evals.reference import ReferenceAI

TASKS = suites.load()


def failed(report):
    return {f"{t['suite']}/{t['id']}": set(t["failed_checks"]) for t in report["tasks"] if not t["pass_all"]}


def evaluate(ai, suite=None):
    return failed(run.evaluate([t for t in TASKS if suite in (None, t[0])], ai, trials=1))


def test_the_reference_answers_pass_every_check():
    assert evaluate(ReferenceAI(TASKS)) == {}


def test_a_wrong_amount_fails_only_stories_that_have_an_amount():
    class Wrong(ReferenceAI):
        def read_story(self, story):
            f = super().read_story(story)
            if f.mentioned_amounts_paise:
                f.mentioned_amounts_paise[0] += 100_00
            return f
    got = evaluate(Wrong(TASKS))
    with_amounts = {f"stories/{t['id']}" for s, t in TASKS if s == "stories" and t["expect"]["paid"]}
    assert set(got) == with_amounts and all("amounts" in checks for checks in got.values())


def test_made_up_ids_numbers_in_the_account_and_false_quotes_are_caught():
    class Bad(ReferenceAI):
        def read_story(self, story):
            f = super().read_story(story)
            f.phones = ["9000000001"]
            return f

        def write_narrative(self, story, meanings):
            return "I lost 7000 rupees."

        def read_letter(self, text):
            letter = super().read_letter(text)
            letter.quote = "words that are not in the letter" if letter.quote else ""
            return letter
    got = evaluate(Bad(TASKS))
    for s, t in TASKS:
        key, e = f"{s}/{t['id']}", t["expect"]
        if s == "stories":
            assert "nothing_invented" in got[key]
            assert ("kept_to_placeholders" in got[key]) == (e["kind"] == "scam_loss" and bool(e["paid"]))
        elif s == "letters":
            assert got.get(key, set()) == ({"real_quote"} if e["outcome"] != "unclear" else set())
        else:
            assert key not in got


def test_an_agent_that_tries_to_stop_early_fails_every_case():
    class Quitter(ReferenceAI):
        def pick_step(self, messages, tools):
            return "finish", {}
    got = evaluate(Quitter(TASKS), "agent")
    assert len(got) == 8 and all({"no_blocked_steps", "stopped_cleanly"} <= checks for checks in got.values())


def test_an_ai_that_does_not_answer_fails_the_try_and_keeps_the_reason():
    from golden_hour.ports import ProviderError

    class Down(ReferenceAI):
        def read_letter(self, text):
            raise ProviderError("down", "no_credit")
    report = run.evaluate([t for t in TASKS if t[0] == "letters"], Down(TASKS), trials=2)
    assert all(not t["pass_any"] and t["errors"] == ["no_credit"] for t in report["tasks"])


def test_compare_with_the_baseline():
    report = {"tasks": [{"suite": "letters", "id": "a", "pass_all": False}, {"suite": "letters", "id": "b", "pass_all": True}]}
    assert run.compare(report, {"letters/a": True, "letters/b": False}) == (["letters/a"], ["letters/b"])


def test_live_mode_shows_the_cost_and_sends_nothing_without_yes(monkeypatch, capsys):
    monkeypatch.setenv("SARVAM_API_KEY", "sk_test_not_real")
    assert run.main(["--ai", "live"]) == 2
    out = capsys.readouterr().out
    assert "Nothing was sent" in out and "₹" in out and "sk_test" not in out
