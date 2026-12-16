# Golden Hour (prototype)

A scam help desk for UPI users. Tell the story once in Tamil, Hindi or English and add screenshots. Golden Hour builds one case file and prepares four papers: a 1930 call script, the cybercrime.gov.in complaint, the bank dispute and the Payment Protect claim.

**AI understands, code decides, the user confirms.** AI hears, reads and writes. Plain code does all totals, deadlines, rules and matching, and blocks AI text that contains a number or ID of its own. The app never submits anything.

## Run

```
pip install -r requirements.txt
copy .env.example .env        # then add your Sarvam key
python -m uvicorn golden_hour.web.app:app --port 8017
python -m pytest              # no key or network needed
```

## What is real and what is mocked

| Real | Mocked |
|---|---|
| Speech, story, screenshot reading and writing (Sarvam `saaras:v4`, `sarvam-105b`, Document AI) | Payment history, policy and receipts (synthetic) |
| Rules, matching, guard, audit log | Buying cover; filing with 1930, NCRP, bank or insurer |

Rules and their sources are in `golden_hour/rules/rules.yaml`. The RBI values come from RBI's own text ([RBI/2026-27/167](https://www.rbi.org.in/Scripts/BS_CircularIndexDisplay.aspx?Id=13543), paragraphs 4(15A), 76G to 76U and Annex II(1)). Not settled: whether the scheme covers a payment the victim was tricked into, without a threat or a stolen OTP. The app says "not clear" there.

Design: `docs/2026-12-16-scam-help-desk-design.md`. Independent hackathon entry, not a Paytm or HDFC ERGO product.
