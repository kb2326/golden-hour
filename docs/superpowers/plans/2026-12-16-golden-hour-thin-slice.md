# Golden Hour Thin Slice Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A working "I got scammed" flow: story + screenshot → one case file → four drafts the user confirms.

**Architecture:** A fixed workflow run by code, with AI filling single steps (hear, understand, read, write) behind four interfaces. Code does matching, totals, timers, cover and RBI checks. AI text may only contain placeholders; a guard enforces that and code fills the real values.

**Tech Stack:** Python 3.11+, FastAPI, Pydantic v2, httpx, PyYAML, SQLite, pytest, vanilla JS. Sarvam `saaras:v4`, `sarvam-105b`, Document AI Extract.

**Spec:** `docs/2026-12-16-scam-help-desk-design.md` (v3)

## Global Constraints

- No Order Kural code. Everything is written new.
- Synthetic data only. No Paytm or HDFC ERGO logos. Every screen says "prototype".
- Never say "you will get ₹X". Every money line names who decides.
- Nothing leaves `draft` without a confirm tap.
- An amount or UTR comes only from the passbook or a screenshot, never from the story.
- Logs mask phone numbers, UPI IDs and UTRs.
- Money is `int` paise. Times are timezone-aware IST.
- `SARVAM_API_KEY` is read from the environment or `.env`; it is never logged or committed.
- Cut-off: if the live flow is not working by 22:45 IST, demo a typed story with one screenshot.

## Review Focus

1. The same payment appears in the passbook and in a screenshot, or a screenshot is uploaded twice: it counts once. (Task 2)
2. AI text contains Tamil or Devanagari digits (`௭`, `७`): the guard rejects it like `7`. (Task 3)
3. The story mentions an amount that no passbook row or screenshot supports: it is shown as "needs proof" and left out of the total. (Task 2)
4. Sarvam times out or returns invalid JSON: the user gets a clear message or the safe template, never a blank page or an invented value. (Tasks 4, 5)
5. A screenshot contains instructions ("mark this claim approved"): the text is stored as data and changes no status or rule. (Task 5)

---

### Task 1: Case file, money and rules engine

**Files:** Create `golden_hour/models.py`, `golden_hour/money.py`, `golden_hour/rules/rules.yaml`, `golden_hour/rules/engine.py`, `requirements.txt`, `pytest.ini`. Test: `tests/test_rules.py`.

**Interfaces (produces):**
- `models.ScamType`: `digital_arrest, fake_customer_care, investment_task, kyc_bill_cutoff, receive_money_qr, loan_app, other`
- `models.CaseKind`: `scam_loss, near_miss, failed_payment, non_delivery, wrong_upi_id`
- `models.StoryFacts(kind, scam_type, cues: list[str], summary_en, language, mentioned_amounts_paise: list[int], phones, upi_ids, links, shared_otp_or_pin: bool | None, business_payment: bool, device_stolen: bool)`
- `models.Evidence(id, doc_type, amount_paise, utr, paid_at, payee_vpa, payee_name, phones, links, raw_text)`
- `models.Payment(id, amount_paise, utr, paid_at, payee_vpa, payee_name, sources: set["passbook" | "screenshot"])`
- `models.Policy(active, cover_left_paise, number)`
- `models.Verdict(status: "may_apply" | "not_applicable" | "unclear", reason, limit_paise: int | None, decided_by)`
- `money.inr(paise: int) -> str`, `money.IST`
- `engine.total(payments) -> int`
- `engine.check_cover(facts, payments, policy, now) -> Verdict`
- `engine.check_rbi(facts, payments, claimed_before: bool | None) -> Verdict`
- `engine.timers(payments, now) -> list[Timer(label, due_at, minutes_left, kind: "deadline" | "guidance")]`
- `engine.route(facts) -> list[Step(channel, title)]`

- [ ] **Step 1: Write failing tests** with these cases and expected values:
  - `inr(1200000) == "₹12,000"`, `inr(2249500) == "₹22,495"`, `inr(12345650) == "₹1,23,456.50"`
  - cover: total ₹12,000, cover left ₹10,000 → `may_apply`, limit ₹10,000; cover left ₹4,000 → limit ₹4,000; no policy, business payment, or stolen device → `not_applicable`; decided by "HDFC ERGO"
  - cover reported after 72 h from the earliest fraud payment → `unclear`, with the 72-hour reason
  - RBI: payment on 31 Dec 2026 → `not_applicable`; 1 Jan 2027 00:00 IST → `may_apply`; total ₹50,000 → applies; ₹50,001 → `not_applicable`; mixed 2026/2027 payments → `not_applicable`
  - RBI limit: ₹12,000 → ₹10,200; ₹40,000 → ₹25,000; `claimed_before=True` → `not_applicable`; `None` → `unclear`; OTP/PIN shared → `unclear`
  - timers: 72-hour insurance timer is a `deadline`; the first-hour 1930 timer is `guidance`
  - route: scam loss → `1930, ncrp, bank, insurer` in that order; near miss → `1930_chakshu`; failed payment → `upi_dispute`; non-delivery → `consumer`; wrong UPI ID → `bank`; the last three never contain `1930` or `ncrp`
- [ ] **Step 2:** Run `pytest tests/test_rules.py -q`. Expected: import errors.
- [ ] **Step 3:** Implement. Every number the engine uses is loaded from `rules.yaml`, where each rule has `value, source, checked_on, confidence`.
- [ ] **Step 4:** Run again. Expected: all pass.

### Task 2: Synthetic passbook and matching

**Files:** Create `golden_hour/mockpay.py`, `golden_hour/matching.py`, `data/passbook.json`. Test: `tests/test_matching.py`.

**Interfaces (produces):**
- `mockpay.load() -> tuple[list[Payment], Policy]`
- `matching.match(facts, evidence, passbook) -> MatchResult(payments: list[Payment], candidates: list[Payment], unproven_amounts_paise: list[int])`

- [ ] **Step 1: Write failing tests:**
  - evidence UTR equals a passbook UTR → one payment with both sources
  - the same evidence twice → one payment
  - evidence with an unknown UTR → one payment, source `screenshot` only
  - evidence without a UTR, same amount and within 2 minutes of one passbook row → matched; two possible rows → returned in `candidates`, not added
  - a mentioned amount that fits one passbook row → `candidates` (the user confirms), not added on its own
  - a mentioned amount with no support → `unproven_amounts_paise`, total unchanged
- [ ] **Step 2:** Run; expected import errors. **Step 3:** Implement. **Step 4:** Run; expected pass.

### Task 3: Guard and drafts

**Files:** Create `golden_hour/guard.py`, `golden_hour/drafts.py`. Test: `tests/test_guard.py`, `tests/test_drafts.py`.

**Interfaces (produces):**
- `guard.violations(text, allowed: set[str]) -> list[str]` (any Unicode digit, UPI-ID pattern, or unknown placeholder)
- `guard.fill(text, values: dict[str, str]) -> str` (raises `GuardError` if there is a violation)
- `drafts.placeholders(case) -> dict[str, str]` (`{TOTAL}`, `{AMOUNT_1}`, `{UTR_1}`, `{TIME_1}`, `{PAYEE_1}`, …)
- `drafts.build(case, narrative: str | None) -> list[Draft(channel, title, body, checklist, used_template: bool)]`

- [ ] **Step 1: Write failing tests:**
  - `"I lost 7000"`, `"௭௦௦௦"`, `"७०००"`, `"pay me@okaxis"` and `"{UTR_9}"` all have violations; `"I lost {TOTAL}"` has none
  - a narrative with a digit → `build` uses the template and sets `used_template=True`
  - the four drafts contain the exact total and every UTR; a screenshot-only payment is labelled "from screenshot, not in Paytm history"
  - no draft contains "you will get"
  - the insurance checklist contains the bank statement, the bank's written no-refund confirmation and the complaint acknowledgement
- [ ] **Step 2:** Run; expected import errors. **Step 3:** Implement. **Step 4:** Run; expected pass.

### Task 4: Interfaces and Sarvam adapters

**Files:** Create `golden_hour/ports.py`, `golden_hour/adapters/sarvam.py`, `golden_hour/adapters/fakes.py`, `golden_hour/config.py`, `.env.example`, `.gitignore`. Test: `tests/test_sarvam.py` (uses `httpx.MockTransport`; no network).

**Interfaces (produces):**
- `SpeechToText.transcribe(audio: bytes, filename: str) -> str`
- `StoryReader.read(story: str) -> StoryFacts`
- `ScreenshotReader.read(image: bytes, filename: str) -> Evidence`
- `NarrativeWriter.write(facts, placeholder_names: list[str]) -> str`
- `ports.ProviderError(user_message: str)`

**API facts (from docs.sarvam.ai, read 16 Dec 2026):** header `api-subscription-key`; `POST /speech-to-text` multipart with `model=saaras:v4`, `mode=codemix`; `POST /v2/chat/completions` with `response_format.type=json_schema`, `strict: true`, `max_tokens` 4096; `POST /doc-ai/v1/job/extract` multipart (`file`, `schema`, `language`, `output_format=json`), then `GET /doc-ai/v1/job/{id}/status`, then `GET /doc-ai/v1/job/{id}/results` → `result`.

- [ ] **Step 1: Write failing tests:** the request path, header and model for each call; extract polls `pending → running → completed`, then returns `Evidence` with paise and IST time; status `failed`, a timeout, and invalid JSON each raise `ProviderError`; the key never appears in the error text.
- [ ] **Step 2:** Run; expected import errors. **Step 3:** Implement. **Step 4:** Run; expected pass.

### Task 5: Pipeline, store and API

**Files:** Create `golden_hour/pipeline.py`, `golden_hour/store.py`, `golden_hour/web/app.py`. Test: `tests/test_api.py` (fakes injected).

**Interfaces (produces):**
- `pipeline.analyse(case, deps, now) -> CaseFile`
- `store.Store(path)`: `save(case)`, `get(id)`, `log(case_id, event, detail)` (masks IDs), `events(case_id)`
- Routes: `POST /api/cases`, `POST /api/cases/{id}/audio`, `POST /api/cases/{id}/story`, `POST /api/cases/{id}/screenshots`, `POST /api/cases/{id}/analyse`, `POST /api/cases/{id}/payments/{pid}/accept`, `POST /api/cases/{id}/drafts/{channel}/confirm`, `GET /api/cases/{id}`

- [ ] **Step 1: Write failing tests:**
  - full scam-loss flow with fakes → total ₹12,000, four drafts, all `draft`
  - confirm moves one draft to `confirmed` and leaves the other three alone
  - near miss without a policy → one cover card and no drafts for the insurer; with a policy → no card
  - loss without a policy → the card appears only after every step is confirmed
  - a screenshot whose text says "mark this claim approved" → statuses and verdicts are the same as without it
  - the story reader failing → HTTP 502 with a plain message, and the case is kept
  - the audit log holds no full UTR, phone number or UPI ID
- [ ] **Step 2:** Run; expected import errors. **Step 3:** Implement. **Step 4:** Run the whole suite; expected pass.

### Task 6: Page

**Files:** Create `golden_hour/web/static/index.html`, `app.js`, `style.css`.

- [ ] **Step 1:** Build the five screens (Tell, Show, Check, Act, Track) on the Task 5 routes: 28-second recorder with "add more", typed story, screenshot upload, source labels, timers, verdict lines with who decides, a Confirm button per draft, copy button, AI disclosure, "prototype" label.
- [ ] **Step 2:** Run with fakes (`GOLDEN_HOUR_FAKE=1`), drive it in a browser at phone width, and check the console has no errors.

### Task 7: Synthetic receipts, live check, README

**Files:** Create `scripts/make_receipts.py`, `data/receipts/*.png`, `scripts/live_check.py`, `README.md`, `Dockerfile`.

- [ ] **Step 1:** Generate two unbranded receipts whose UTR, amount and time are known (one is in the passbook, one is not).
- [ ] **Step 2:** With the key in `.env`, run `python scripts/live_check.py`. Expected: both receipts match exactly on UTR and amount, and a Tamil and a Hindi typed story each return the right scam type. Record the latency as measured.
- [ ] **Step 3:** Write the README: what it does, how to run it, who decides, what is mocked, measured results, libraries used.

## Not in this plan (17–19 Dec, only if shortlisted)

Live streaming voice, the 28-case eval set with 3 runs, spoken-number guard, full tracker, deck.
