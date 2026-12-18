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
| stories | 12, in Tamil, Hindi and English | kind of case, scam type, language, the amounts that left the account (not ones only promised or demanded), OTP shared or not, no phone, UPI ID or link that is not in the story, the right total, the written account keeps to its placeholders, no fraud papers for a case that is not fraud |
| letters | 9 | who sent it, what it means, the quote is really in the letter |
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

## Where the tasks came from

One is a real failure: the agent once stopped before an open route was done, and the agent suite now checks for it.
The rest were written to cover each scam type, each kind of reply and each language. The first live runs will be read
by hand, and each new kind of mistake becomes a task.

## Limits

- No live scores yet: the AI account is out of credit. Every number we quote will come from a real run.
- Speech is not in the evals. Stories are typed.
- 32 tasks is a start. Each problem seen in real use should become a new task.
