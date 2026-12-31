# Golden Hour

[![checks](https://github.com/kb2326/golden-hour/actions/workflows/checks.yml/badge.svg)](https://github.com/kb2326/golden-hour/actions/workflows/checks.yml)
[![licence: MIT](https://img.shields.io/badge/licence-MIT-blue.svg)](LICENSE)

**An agent that follows a UPI scam victim's money until the case is closed.** Tell the story once, in Tamil, Hindi or English. It prepares every complaint. Weeks later, when the bank or the insurer replies, it works out the next step and waits for your yes.

A working prototype, built solo for the Paytm Build for India AI Hackathon (Bengaluru, December 2026). It uses sample data and has never filed a real case.

| 1. Tell it once | 2. Check the papers | 3. Day 20: the bank says no |
|:---:|:---:|:---:|
| <img src="docs/images/app-start.png" width="250" alt="Start page in Tamil, with a large 1930 call button, a speak button and a text box"> | <img src="docs/images/app-papers.png" width="250" alt="Results page: two time limits, two payments of ₹7,000 and ₹5,000, and a total of ₹12,000"> | <img src="docs/images/app-agent.png" width="250" alt="Agent page: the bank refused, ₹5,000 is on hold, and the agent has prepared the claim letter and the refund request"> |

*These pictures show the offline demo, where fixed rules stand in for the AI. The app says so on every screen.*

## The problem

- People in India reported losing **₹22,495 crore** to cyber fraud in 2025 ([ThePrint, from a Lok Sabha reply](https://theprint.in/india/cybercrime-saw-24-spike-in-2025-indians-lost-rs-22495-crore-mainly-in-investment-scams/2859930)).
- From 2023-24 to 2025-26, more than **₹9,079 crore** was put on hold and more than **₹206 crore** was refunded ([Home Ministry, July 2026](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2287674)). Not all money on hold can be returned.
- In a 2025 survey, **51%** of UPI fraud victims had filed no complaint ([LocalCircles, via NewsMeter](https://newsmeter.in/data-stories/51-percent-of-upi-fraud-victims-never-filed-a-complaint-localcircles-survey-750856)).

Writing the first complaint is the easy part. After that come a bank refusal, a police refund portal, an insurer and the RBI Ombudsman, each with its own form and last date.

## How it works

> **AI understands. Code decides. The user confirms.**

![The page calls one FastAPI app. First papers run a fixed pipeline. Later replies run an agent. Every AI call goes through one logged door. Everything is saved in one SQLite file.](docs/images/architecture.svg)

**The first papers follow a fixed path; only later replies need an agent.** Read top to bottom. Pink boxes are AI calls, green boxes are plain code. Drawn from [`pipeline.py`](golden_hour/pipeline.py) and [`flow.py`](golden_hour/flow.py).

1. **First minutes: a fixed workflow.** AI reads the story and the screenshots. Code matches them to payments, adds the total and works out the deadlines. Code takes the numbers out of the story, AI writes the account with gaps such as `{AMOUNT_1}`, and code fills them. You get a 1930 call script, the cybercrime.gov.in complaint, the UPI app complaint, the bank letter and, if you have cover, the insurance claim.
2. **Weeks later: an agent.** Add a photo of a reply. AI reads it and picks one step at a time from a menu. Code builds that menu, checks each step and does the work. The agent pauses until you answer, for days if needed, and survives a restart.

The app never submits anything, and the agent has no tool that sends.

**Want the full walkthrough?** [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) follows one case through the code, then gives each big decision with its alternatives and its cost.

## Try it in two minutes

You need Python 3.12 or newer. The offline demo needs no key and no network.

```bash
git clone https://github.com/kb2326/golden-hour.git
cd golden-hour
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt    # every version is fixed
python -m golden_hour --offline    # then open http://127.0.0.1:8017
```

1. Type: *Someone from customer care promised a refund. I sent seven thousand rupees, then five thousand more.*
2. Add `data/receipts/in_passbook.png` and `data/receipts/other_app.png`, then press **Prepare my papers**.
3. Scroll down and add `data/receipts/bank_letter.png` as the reply. Watch the agent work.

The sample receipts are dated 16 December 2026, so the insurer's time limit shows as passed. `python scripts/make_receipts.py` makes fresh ones (it needs Chrome).

**With live AI:** copy `.env.example` to `.env`, add a [Sarvam](https://www.sarvam.ai/) key and run `python -m golden_hour`.

**In Docker:** `docker build -t golden-hour .`, then `docker run -p 8017:8017 golden-hour --offline`.

## The main decisions

| Decision | Why | What it costs |
|---|---|---|
| Fixed workflow for the first papers, agent only for replies | The first steps are always the same. Replies come in any order. | Two styles of code to understand |
| The AI may not write a number | One wrong digit can sink a complaint | Some good AI text is thrown away for a standard text |
| Code offers the menu, AI picks from it | A bad pick cannot skip a check or leave out a route | Each new step needs code |
| LangGraph for the pause, our own table for the case | Pausing for days is hard to get right, and one true copy cannot disagree with itself | One more library |
| One app and one SQLite file | Nothing to set up for one person and one server | A second server needs PostgreSQL |

Each one is explained, with the options I turned down, in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md#the-decisions).

## How it is checked

```bash
python -m pytest                              # 198 tests, no key or network
python -m evals.run --ai fake --trials 1      # 37 AI tasks with the reference answers, free
python -m evals.run --ai live                 # shows what a live run would cost, sends nothing
```

- **Tests check the code.** One makes 240 agent runs with random choices and fails if any open route is left out.
- **Evals check the AI**: 14 stories, 12 letters, 3 screenshots and 8 agent cases, all graded by plain code. A live task counts only if it passes 3 times out of 3. See [evals/README.md](evals/README.md).
- **Every push** runs a code check (Ruff), the tests, the evals with reference answers, and a container that must start and answer.

| Live AI, 31 Dec 2026 | First run | After the fixes |
|---|---|---|
| Stories | 11 of 12 | 13 of 14 |
| Letters | 8 of 9 | 12 of 12 |
| Screenshots | 2 of 3 | 3 of 3 (one try each) |
| Agent | 8 of 8 | 8 of 8 |

Reading the answers by hand found more than the scores did. In a story that passed, the AI wrote that a victim was "promised a loan of ₹3,000". That was the fee they paid; the loan was ₹50,000. Code now takes the numbers out of the story before the AI writes, and rejects an amount used too often. The set is small and I fixed the app while looking at it, so expect lower scores on new stories.

`/health` shows speed, errors, agent runs and AI cost per case. The call log behind it never stores a story, a letter or an answer.

## What is real and what is mocked

| Real | Mocked |
|---|---|
| Reading speech, stories, screenshots and letters, writing the account, and choosing steps, with Sarvam (`saaras:v4`, `sarvam-105b`, Document AI) | Payment history, insurance policy and receipts |
| Matching, rules, guard, audit log, agent, approvals | Money on hold, claim status, "day 20", buying cover |
| Every rule value and official portal address, each checked at its source | Filing with 1930, the portal, the bank or the insurer |

An earlier version of the agent ran with live AI; that is the screen in the [one-page pitch](docs/pitch/golden-hour-pitch.pdf). The LangGraph version here passed all 8 agent tasks with live AI, 3 tries each.

Every rule value has its source, paragraph and date in [`rules.yaml`](golden_hour/rules/rules.yaml). One point is open: whether [RBI's compensation scheme](https://www.rbi.org.in/Scripts/BS_CircularIndexDisplay.aspx?Id=13543), which starts on 1 January 2027, covers a payment the victim was tricked into making. The app says "not clear" there. This is not legal advice.

## Known limits

- **The papers are in English.** Someone who told the story in Tamil or Hindi may not be able to check them.
- **The guard checks numbers, not facts.** The AI could still write a false sentence that has no number in it. The user has to catch it.
- **If the AI takes a scam for a failed payment,** the user gets no police complaint and has no button to correct it.
- **With live AI, your story and screenshots go to Sarvam.** An OTP or card number in the story is not masked.

All of them, with what I would do about each, are in [Weak points](docs/ARCHITECTURE.md#weak-points).

## Not built yet

- A login. Today anyone with a case link can open the case, so do not put real data in it.
- Encryption, limits on use, and a rule for deleting old cases.
- Waking the agent when a deadline is near or when nobody replies. It wakes only when you add a reply.
- A larger eval set, a second AI provider and a cost limit per case.

## Where to look

| Path | What is there |
|---|---|
| [`golden_hour/pipeline.py`](golden_hour/pipeline.py) | The fixed workflow. Start here. |
| [`golden_hour/guard.py`](golden_hour/guard.py) | Under 30 lines that stop the AI from writing numbers |
| [`golden_hour/agent.py`](golden_hour/agent.py), [`flow.py`](golden_hour/flow.py) | The agent's rules, and the LangGraph graph that runs them |
| [`golden_hour/matching.py`](golden_hour/matching.py), [`rules/`](golden_hour/rules) | Which payments count, and what the law and the policy say |
| [`golden_hour/adapters/`](golden_hour/adapters) | Sarvam, the offline rules, the test fake and the call log |
| [`evals/`](evals), [`tests/`](tests) | The checks |

## Similar projects

[Kavach](https://github.com/ashusnapx/hackathon), [Fraud First Aid](https://github.com/kinnuworks/fraud-first-aid) and [Saathi 1930](https://github.com/JayanthMalladi/saathi-1930) also turn a victim's story into complaints. Golden Hour focuses on what comes later: the replies, the money on hold and the insurance claim.

## Licence

[MIT](LICENSE). An independent project, not a Paytm, HDFC ERGO or Sarvam product. **If you have just lost money, call 1930 now.**
