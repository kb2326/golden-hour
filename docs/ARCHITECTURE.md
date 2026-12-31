# Architecture

A walkthrough for an engineer who is new to this repo: what the system does, how one case moves through the code, why each big choice was made, what else was possible, and where it would break.

[The job](#the-job) · [One case, step by step](#one-case-step-by-step) · [How a number stays correct](#how-a-number-stays-correct) · [The agent](#the-agent) · [What is stored](#what-is-stored) · [The decisions](#the-decisions) · [When something fails](#when-something-fails) · [How it is checked](#how-it-is-checked) · [Weak points](#weak-points) · [Going to production](#going-to-production)

## The job

Someone has just lost money. They are in a panic, may not write English, and get one try. That sets four rules for the design:

1. **A wrong number is worse than no number.** Police and banks trace a payment by its amount and its 12-digit UTR.
2. **The user files, never the app.** It is their complaint, their OTP and their signature.
3. **The work lasts for weeks.** Replies come late and in any order, so the system must wait and remember.
4. **AI will fail at some point.** The user must still get their papers.

Together they give the rule the code follows: **AI understands, code decides, the user confirms.**

![The whole system](images/architecture.svg)

**The first papers follow a fixed path; only later replies need an agent.** Read top to bottom. Every pink box goes through `ObservedAI`, which logs the call. Dashed boxes in the AI column are the offline rules and the test fake. Voice clips use the same door (`transcribe`), before `read_story`.

## One case, step by step

The user lost ₹7,000 and then ₹5,000 to a fake customer care call.

| Step | Where | What happens | Who decides |
|---|---|---|---|
| 1 | `web/app.py` `new_case` | A case with a random 32-character id | code |
| 2 | `/audio` | A clip of up to 28 seconds becomes text in the story box, where the user can correct it | AI, then the user |
| 3 | `/screenshots` | Each image becomes an amount, a UTR, a time and a UPI ID. Images are read while the user is still talking. | AI |
| 4 | `pipeline.understand` | The story becomes typed facts: kind of case, scam type, amounts. A phone, UPI ID or link that is not in the user's own words is dropped. | AI, then code |
| 5 | `matching.match` | ₹7,000 has a UTR in the payment history, so it is linked. ₹5,000 was paid from another app, so it counts as "from your screenshot only". An amount that was only spoken never counts by itself. | code |
| 6 | `rules/engine.py` | Total, insurance cover, RBI scheme, time limits, and which offices to go to | code |
| 7 | `write_narrative`, `guard.fill` | AI writes the account with gaps. Code fills them, or drops the text. | AI, then code |
| 8 | `drafts.build` | Up to five papers, plus RBI's own form for payments the new scheme may cover | code |
| 9 | `/confirm` | The user reads and confirms each paper | the user |
| 10 | `/letter` | On day 20 the bank's refusal is read: who sent it, what it means and a short quote. The quote is shown only if those words are in the letter. | AI, then code |
| 11 | `/agent/run` | The agent finds ₹5,000 on hold (the newest payment), sees that the insurer is waiting for this refusal, and prepares the next papers | AI picks, code allows |
| 12 | `/agent/{kind}/yes` | The user says yes or no to each one | the user |

If it was not a scam (a failed payment, a late order, a wrong UPI ID), the user gets advice and never a police complaint.

## How a number stays correct

![How a number stays correct](images/numbers.svg)

**The AI writes the sentence and code writes the number, so the AI cannot make up an amount.** Code swaps the numbers in the story for gaps before the AI sees it, so the AI only copies them. Read top to bottom. Steps 1 to 3 are the normal path, steps 4 to 6 the blocked one. From [`guard.py`](../golden_hour/guard.py) and [`drafts.py`](../golden_hour/drafts.py).

- The guard blocks digits in any script (`7000`, `௭௦௦௦`, `७०००`), UPI IDs, unknown gaps, and number words such as "seven thousand" or "fifty rupees".
- One bad value drops the whole text. Fixing half a sentence would be guessing.
- A number that is not a payment, such as a promised loan, a phone number or an OTP, shows in the papers as "[number left out]".
- An amount used more often than in the story is rejected too. In live runs the AI wrote that a victim "won a lottery of" the money they had paid.
- The writer is told only about gaps that the story needs. Told about others, it made up a sentence to use them. It is not given the payee's name, because the scammer chose that name and could hide instructions in it.
- A screenshot can be misread. If its UTR is in the payment history but the amount differs, the user is asked. If the UTR is not in the history but the amount and time fit a payment there, the user is asked too. Otherwise the payment counts as "from your screenshot only", and only the user can catch a wrong digit.

## The agent

![The agent as a graph](images/agent.svg)

**The agent stops only when nothing is open or when a person has to answer.** Follow the arrows from `choose`. From [`flow.py`](../golden_hour/flow.py).

The AI has a small job: pick one tool by name. Code does the rest in [`agent.py`](../golden_hour/agent.py):

- **The menu is rebuilt for every step.** A step is offered only after the check it depends on: no refund request before looking for frozen money. A step that has run is not offered again.
- **"Finish" is hidden while something is open.** `_unfinished()` is code's own checklist.
- **The AI sees very little:** who replied, what the reply means, and short results such as "Some of the money is on hold". It never sees amounts, IDs or the letter's text, so a letter that says "ignore your rules" cannot reach the step that chooses. The step that reads the letter does see that text, but its only outputs are a sender, an outcome and a quote.
- **No tool sends anything.** The worst result of a bad choice is a paper the user declines.
- **It stops after 12 steps** and says that a person should look.

`ask_user` calls LangGraph's `interrupt()`. The position is saved to SQLite, so the answer can come days later, after a restart. When the server starts, `resume_stuck()` finishes any run that a stop cut short.

## What is stored

One SQLite file ([`store.py`](../golden_hour/store.py)):

| Table | Holds | Note |
|---|---|---|
| `cases` | One JSON document per case | The only true copy. Money is in whole paise and times are in IST. |
| `audit` | What happened and when | The app only ever adds rows. Long numbers and UPI IDs are masked. |
| `ai_calls` | Job, model, prompt version, time, tokens, error, code check | No text at all. The case is stored as a hash. Field names follow OpenTelemetry's GenAI conventions. |
| LangGraph's tables | Case id and chosen step | Deleted when the run ends |

## The decisions

### 1. A fixed workflow for the first papers, an agent for replies
- **Instead of:** an agent for everything, or no agent at all.
- **Why:** the first steps are the same every time, so letting an AI choose their order adds risk and brings nothing. Replies come from different offices, in any order.
- **Cost:** two styles in one codebase. With only seven real steps, plain if-else would also work today. The agent pays off as the kinds of reply grow.
- **Change it when:** evals show that the AI's choices are no better than a fixed order. Then remove the agent.

### 2. The AI may not write a number
- **Instead of:** letting it write freely and checking the amounts afterwards, or asking a second AI to check.
- **Why:** "no numbers at all" is a rule that under 30 lines of code can check. "The right numbers" is not.
- **Cost:** harmless text such as "Room 5" is rejected too, and the user then gets a plainer standard text.
- **Change it when:** the call log shows many good accounts being rejected.

### 3. Code links payments, not AI
- **Instead of:** asking the AI which payments belong to the scam.
- **Why:** comparing a UTR and an amount is exact, free and easy to test. A wrong guess puts a grocery bill into a police complaint.
- **Cost:** unclear cases become a question for the user.
- **Change it when:** users get too many questions. Add rules first.

### 4. LangGraph runs the agent
- **Instead of:** my own loop, which came first and worked.
- **Why:** saving the position, pausing for days and resuming after a crash are where home-made loops go wrong. LangGraph does this in a standard way that other engineers already know.
- **Cost:** a dependency, and one rule to remember: a node can run twice after a crash, so every node must be safe to repeat.
- **Change it when:** its rules get in the way more than the pause and resume help. The agent's rules are in `agent.py` and do not import it.

### 5. LangGraph keeps the position, my table keeps the case
- **Instead of:** putting the whole case in LangGraph's state, which is the usual way.
- **Why:** two copies can disagree. It also keeps personal data out of the library's tables, so there is one place to delete it from.
- **Cost:** each node reads the case again, and I lose LangGraph's built-in history of the state.
- **Change it when:** someone needs to replay old runs step by step.

### 6. My own Sarvam adapter behind an interface
- **Instead of:** `langchain-sarvam`, or calling the SDK from everywhere.
- **Why:** the core knows only [`ports.py`](../golden_hour/ports.py), so tests, the offline demo and the live service can be swapped. Speech and document reading already use Sarvam's own SDK, so one library covers every call.
- **Cost:** I maintain retries and answer parsing myself.
- **Change it when:** models are switched often, or a second provider is added.

### 7. Sarvam for speech, reading and writing
- **Instead of:** a larger global model.
- **Why:** it is made for Indian languages and speech, and one account covers speech, chat and documents. A first filing costs about ₹2.50 at list prices (an estimate).
- **Cost:** one supplier. When its credit ran out, live AI stopped. I have not compared it with other models.
- **Change it when:** the live evals show a better one. The 37 tasks are ready for that comparison.

### 8. SQLite with one JSON document per case
- **Instead of:** PostgreSQL, or a table for payments, papers and letters.
- **Why:** nothing to install, and a case is always loaded whole.
- **Cost:** one server only, and searching across cases is slow.
- **Change it when:** there is a second server, or someone asks "show every case for this UPI ID". Then use PostgreSQL with real columns for what is searched.

### 9. One app
- **Instead of:** separate services for AI, rules and the agent.
- **Why:** one person builds and runs it, and calls inside one process cannot fail halfway across a network.
- **Cost:** the parts cannot be scaled or released separately.
- **Change it when:** separate teams need separate releases. AI work should move to a queue before that.

### 10. The page asks for progress every 0.4 seconds
- **Instead of:** WebSocket or server-sent events.
- **Why:** a run takes seconds, and polling survives a bad phone connection because the run lives on the server.
- **Cost:** a few extra requests per run.
- **Change it when:** there is live voice, or there are many users at once.

### 11. The law is a data file
- **Instead of:** constants in the code, or asking the AI what the rule is.
- **Why:** each value in [`rules.yaml`](../golden_hour/rules/rules.yaml) has a source, a paragraph and the date it was checked, so it can be reviewed without reading Python. RBI's rules change on 1 January 2027, and the file holds both sets.
- **Cost:** someone must re-check the sources.
- **Change it when:** people who are not engineers need to edit it.

### 12. Voice clips, not a live voice call
- **Instead of:** a talking agent, for example with Pipecat.
- **Why:** the user has to read and correct their words before they go into a complaint.
- **Cost:** harder for someone who cannot read.
- **Change it when:** user tests show that reading is the barrier.

## When something fails

| What fails | What the user gets | Where |
|---|---|---|
| The AI is slow or the connection drops | 20 seconds a try, one more try, then a clear message | `adapters/sarvam.py` |
| The AI writes a number, or gives no account | All the papers, with a standard text | `drafts.py`, `pipeline.decide` |
| The AI invents a phone, UPI ID or link | It is dropped and counted in the call log | `pipeline._keep_seen` |
| The AI account has no credit | "Call 1930 and your bank now" | `adapters/sarvam.py` |
| The AI picks a step that was not offered | Code refuses it and the agent chooses again | `agent.act` |
| The server stops during a run | It carries on at the next start | `flow.resume_stuck` |
| Two taps, or two open pages | One worker per case; the other waits or does nothing | `flow._only_one` |
| The call log cannot be written | Nothing. The user's work goes on. | `adapters/observed.py` |

## How it is checked

- **198 tests** with a fake AI. The one I would show first plays 240 agent runs with random choices, and fails if an open route is ever left out.
- **37 eval tasks** for the AI, graded by plain code. Each live task has to pass 3 times out of 3, because a victim gets one try. With live AI, 36 of 37 pass ([scores and what they missed](../evals/README.md#live-scores)).
- **`tests/test_evals.py` tests the graders** by giving them wrong answers. It found a check that could never fail.

Bugs that changed the design:

| Bug | What changed |
|---|---|
| Two payments confirmed at the same moment, and one was lost | One decision at a time per case, and the case is read again after waiting |
| The agent stopped with a refund still open | "Finish" is hidden until code's checklist is empty |
| The payee's name, which the scammer picks, reached the writing prompt | The writer gets only descriptions written by code |
| A test failed only sometimes, because a set has no order | Sets are saved in sorted order |
| A test would have started to fail on 1 January 2027, when the RBI rule begins | The test sets its own date and covers both sides of the change |
| "Fifty rupees" passed the number guard | Small number words next to "rupees" are blocked too |
| A UTR misread by one digit was accepted without a question | The user is asked when the amount and time fit a payment in the history |

## Weak points

What I would raise in a review of this code:

1. **There is no login.** Anyone with the link can open a case. This alone rules out real users.
2. **Cases are not encrypted and never deleted.** They hold a victim's story.
3. **The locks are in memory.** They protect one process. A second server would need locks in the database.
4. **AI calls hold a web thread.** FastAPI has 40 by default, so about 40 slow calls at once would block everyone else.
5. **The eval set is small.** 37 tasks, all written by me, and I fixed the app while looking at them. New stories will score lower.
6. **The user may not be able to check the papers.** The story can be told in Tamil or Hindi, but the papers are in English. This weakens "the user confirms", so it comes right after login on my list: show the account again in the user's language.
7. **The guard checks numbers, not facts.** "I shared my OTP with an officer" passes even if the user never said it. So does an account that leaves the amount out. If the user says every amount in words, a real amount can still land in the wrong place. Today only the user can catch these.
8. **The guard knows English number words only.** The account is written in English, so a number word in another language should not appear, but nothing blocks one.
9. **A wrong label blocks the papers.** If the AI reads a scam as a failed payment, the user gets advice for that and no police complaint. They can tell the story again, but there is no "this was a scam" button.
10. **Silence is not handled.** The agent wakes on a reply. A bank that never answers is never chased.
11. **Secrets in the story are kept.** An OTP or card number that the user types is saved as it is and sent to Sarvam to read the story. The writing step no longer gets it. It should be masked first.
12. **Preparing the papers again clears the ticks** on papers the user had already confirmed.
13. **There is no limit on use.** Anyone who can open the page can create cases and spend AI credit. The AI plan allows 60 requests a minute and one agent run needs about 7, so about 8 people a minute would fill it. The rest are asked to try again.
14. **Finding an ID "in the user's words" is a simple text search.** A short made-up number could match part of a longer one.

## Going to production

In this order:

1. Login, limits on use, encryption, consent, masked secrets and a deletion rule.
2. The account shown in the user's own language, with each fact confirmed.
3. A larger eval set, a limit for release, and a second AI provider.
4. PostgreSQL, with row locks in place of the in-memory ones.
5. A queue and workers for AI calls and agent runs.
6. A timer that wakes the agent before a deadline, or when nobody has replied.
7. Real connections to the payment app and the insurer. An outbox table would make sure that an approved paper is sent once, not twice.
