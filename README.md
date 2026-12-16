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
python -m uvicorn golden_hour.web.app:app --port 8017
python -m pytest              # no key or network needed
```

## What is real and what is mocked

| Real | Mocked |
|---|---|
| Speech, story, screenshot and letter reading, writing, and the agent's choice of steps (Sarvam `saaras:v4`, `sarvam-105b`, Document AI) | Payment history, policy and receipts (synthetic) |
| Rules, matching, guard, audit log | Frozen-money status, claim status and "day 20" (`golden_hour/mockcase.py`); buying cover; filing with 1930, NCRP, bank or insurer |

Rules and their sources are in `golden_hour/rules/rules.yaml`. The RBI values come from RBI's own text ([RBI/2026-27/167](https://www.rbi.org.in/Scripts/BS_CircularIndexDisplay.aspx?Id=13543), paragraphs 4(15A), 76G to 76U and Annex II(1)). Not settled: whether the scheme covers a payment the victim was tricked into, without a threat or a stolen OTP. The app says "not clear" there.

Not built yet: waking the agent on a deadline. Today it wakes only when the user adds a reply.

Design: `docs/2026-12-16-scam-help-desk-design.md`. System design study guide: `docs/study/system-design.html` (open it in a browser). Independent hackathon entry, not a Paytm or HDFC ERGO product.
