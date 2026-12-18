# Golden Hour (prototype)

An agent that follows a UPI scam victim's money until the case is closed. It works for everyone; the insurance steps appear only if the user has cover.

1. **First minutes.** Tell the story once in Tamil, Hindi or English and add screenshots. It prepares a 1930 call script, the cybercrime.gov.in complaint, the UPI app complaint, the bank letter and, with cover, the Payment Protect claim.
2. **Weeks later.** Add a photo of a reply, such as the bank's refusal. The agent reads it, checks for frozen money, the claim and deadlines, prepares the next papers and waits for the user's yes.

**AI understands, code decides, the user confirms.** AI hears, reads and writes. Plain code does all totals, deadlines, rules and matching, and blocks AI text that contains a number or ID of its own. The app never submits anything.

**The agent** is a LangGraph graph (`golden_hour/flow.py`): choose → act → ask the user. It pauses until the user answers, for days if needed, and survives a restart. LangGraph stores only the position; the case has one true copy in our own table. `langchain-sarvam` is not used, because our Sarvam adapter already makes the same call.

The rules are in `golden_hour/agent.py`. The AI picks one tool at a time. Code decides which tools are on offer: it must look before it prepares, cannot repeat a step, and cannot stop while a route is open. It never sees letter text, amounts or IDs, and it has no tool that sends. A test makes 240 runs with random choices and checks that no open route is ever left out.

## Run

```
python -m venv .venv && .venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env        # then add your Sarvam key
python -m golden_hour         # http://127.0.0.1:8017, health at /health
python -m golden_hour --offline   # backup for a demo with no wifi or no AI credit: fixed rules, labelled on every screen
python -m pytest              # no key or network needed
```

Or in a container: `docker build -t golden-hour .` then `docker run --env-file .env -p 8017:8017 golden-hour` (add `--offline` at the end for the backup).

## Is the AI any good? Evals

`python -m evals.run` runs 32 tasks: 12 stories in Tamil, Hindi and English, 9 letters, 3 screenshots and 8 agent cases. Each answer is graded by plain code, with yes or no checks: right amounts, nothing made up, the written account keeps to its placeholders, the quote is really in the letter, every open route is prepared, nothing sent without a yes. See `evals/README.md`.

- Without `--ai live` it uses the reference answers. That proves the tasks and graders, and runs in CI on every push.
- `python -m evals.run --ai live --yes` asks Sarvam, 3 tries per task, and reports how many tasks pass all 3. Without `--yes` it only shows the cost (about ₹14).

## Watching it run

Every AI call writes one row to a call log: the job, model, prompt version, time taken, tokens, error reason and a code check of the answer, with the case as a hash. Never the story, a letter, an image or an answer. Field names follow OpenTelemetry's GenAI conventions, so the same rows can go to Langfuse or another tool later. `/health` shows speed, traffic, errors, agent runs in progress and AI cost per case, and flags anything that needs a person. It opens only on the server itself; elsewhere, such as in a container, set `GOLDEN_HOUR_HEALTH_TOKEN` and open `/health#token=…`.

When the server starts, it finishes any agent run that a stop cut short. A case can be opened again from its link (`#case=…`). That is for the demo only: anyone with the link can open the case, until there is a login.

## What is real and what is mocked

| Real | Mocked |
|---|---|
| Speech, story, screenshot and letter reading, writing, and the agent's choice of steps (Sarvam `saaras:v4`, `sarvam-105b`, Document AI) | Payment history, policy and receipts (synthetic) |
| Rules, matching, guard, audit log | Frozen-money status, claim status and "day 20" (`golden_hour/mockcase.py`); buying cover; filing with 1930, NCRP, bank or insurer |

Rules and their sources are in `golden_hour/rules/rules.yaml`. The RBI values come from RBI's own text ([RBI/2026-27/167](https://www.rbi.org.in/Scripts/BS_CircularIndexDisplay.aspx?Id=13543), paragraphs 4(15A), 76G to 76U and Annex II(1)). Not settled: whether the scheme covers a payment the victim was tricked into, without a threat or a stolen OTP. The app says "not clear" there.

Not built yet: a login, waking the agent on a deadline (today it wakes only when the user adds a reply), and live eval scores: the AI account is out of credit.

Design: `docs/2026-12-16-scam-help-desk-design.md`. System design study guide: `docs/study/system-design.html` (open it in a browser). Independent hackathon entry, not a Paytm or HDFC ERGO product.
