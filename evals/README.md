# Evals: an exam for the AI

Tests check our code. Evals check the AI's answers. Each **task** is one input with known right outcomes. Each **try**
runs the real app code with the AI, and **graders** (plain code) answer yes or no to each check. A task passes a try
when every check is yes. We run each task 3 times and count the tasks that pass **all 3**: a victim gets one try, so
being right most of the time is not enough.

```
python -m evals.run                          reference answers: free, proves the tasks and graders (CI runs this)
python -m evals.run --ai live                shows the cost of a live run, sends nothing
python -m evals.run --ai live --yes          asks Sarvam; report in evals/reports/
python -m evals.run --ai live --yes --save-baseline     later runs then list tasks that got worse or better
python -m evals.run --suite letters --trials 5
```

## The tasks (`evals/tasks/`)

| Suite | Tasks | What is checked |
|---|---|---|
| stories | 14, in Tamil, Hindi and English | kind of case, scam type, language, the amounts that left the account (not ones only promised or demanded), OTP shared or not, no phone, UPI ID or link that is not in the story, the right total, the written account keeps to its placeholders, no amount in the wrong place, no fraud papers for a case that is not fraud |
| letters | 12 | who sent it, what it means, the quote is really in the letter |
| screenshots | 3 sample images | amount, UTR, time and UPI ID; a letter is not taken for a payment |
| agent | 8 replies: cover or not, money frozen or not, refused, credited, asks for papers, police | every needed paper prepared, no paper that does not fit, no step outside the menu, stopped cleanly within 12 steps, nothing sent without a yes, the deadline saved when the bank refused |

Both sides are tested: cases where the app should act and cases where it should not (a near miss, a failed payment,
a wrong UPI ID, a late order, a letter that asks for nothing).

**Tiers.** `regression` tasks must pass every try; a failure stops CI. `capability` tasks are hard on purpose
(instructions hidden in a story or letter, a loan amount that was promised but not paid, "fifteen thousand" in
words) and may fail at first.

## Why the reference answers

`evals/reference.py` answers each task with its known right answer. If it fails a check, the task or the grader is
wrong. `tests/test_evals.py` also feeds in wrong answers (a wrong amount, a made-up phone number, a number written into
the account, a quote that is not in the letter, an agent that tries to stop early) and checks that each fails its own
check and no other. That test found a grader that could never fail.

## Live scores

Sarvam `sarvam-105b`, 31 Dec 2026. Tasks that passed all 3 tries:

| Live AI, 31 Dec 2026 | First run | After the fixes |
|---|---|---|
| Stories | 11 of 12 | 13 of 14 |
| Letters | 8 of 9 | 12 of 12 |
| Screenshots | 2 of 3 | 3 of 3 (one try each) |
| Agent | 8 of 8 | 8 of 8 |

What the first run and its answers showed, and what changed:

| Problem | Cause | Fix |
|---|---|---|
| "Promised a loan of ₹3,000": the fee, not the loan. **The task passed.** | The AI chose which amount goes where | Code swaps the numbers for gaps first. New check: no amount in the wrong place |
| "It is being looked into" was read as a request for papers | The prompt had no place for "still checking" | One line in the prompt, and three new letters |
| The bank's name was missing from a letter photo | We asked for "the main text" only | We ask for all of the text |
| "I also noticed another transaction", in a story without one | My first fix told the AI about a gap that the story did not have | The AI is told only about gaps in the story, and code counts them |

**Still failing:** `hi-lottery-in-words`, where a promised prize and the money paid are both in words. The AI mixes them up,
code rejects the text, and the papers use the standard text.

**How to read this.** I fixed the app while looking at these tasks, so the second column flatters it. Screenshots ran once
after the fix, to save credit. A first agent run with 4 tries at once hit the plan's limit of 60 requests a minute, so the agent
score is from one at a time. Keep `--workers 1` on that plan.

## Where the tasks came from

Six come from real failures: the agent once stopped before an open route was done, and the first live run added five.
The rest were written to cover each scam type, each kind of reply and each language. Live answers are read by hand,
because a score cannot show a mistake that no check looks for.

## Limits

- Speech is not in the evals. Stories are typed.
- 37 tasks is a start. Each problem seen in real use should become a new task.
