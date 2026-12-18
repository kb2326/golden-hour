# Golden Hour: a scam help desk and fraud-insurance claim desk inside Paytm (design)

**Status:** v3, 16 Dec 2026, 20:00 IST. Changes from v2: built from scratch (no Order Kural code), architecture rebuilt on standard patterns (§4), Sarvam model and API details checked against the official docs, insurance and RBI rules re-checked.

**Event:** Paytm Build for India AI Hackathon, Bengaluru.
- Stage 1 closes **16 Dec, 23:59 IST**.
- The offline final is **Sun 20 Dec** at Paytm The Hub, Bellandur.

**Builder:** Karthick (solo; the event allows teams of up to 3).

**Working name:** **Golden Hour** (my call; it can be renamed). "Ruko" is already taken by a Devpost project (see `prior-art.md`).

---

## 0. The five questions, answered first

### Why build this?

**1. The money is large, and half of victims do nothing.**
- Indians lost **₹22,495 crore** across about 24 lakh fraud complaints in 2025.
- **51% of UPI fraud victims never complain anywhere** (LocalCircles, 32,000+ responses).

**2. Victims lose the time when money can still be recovered.**
- 1930 / CFCFRMS can freeze money in the scammer's account only before it moves on.
- Paytm's own UPI fraud insurance, **Payment Protect** (HDFC ERGO, about ₹30 a year, cover up to ₹10,000), needs the fraud **reported to the insurer within 72 hours**, with a bank statement marking the fraud payment.
- Victims spend those hours panicking and working out five separate channels: 1930, cybercrime.gov.in, the bank, the app and the insurer.

**3. Nobody works for the claimant.**
- Prevention tools exist: Ruko, Thamba and FRI alerts.
- Insurers have claim-assessment AI.
- **Nobody helps the victim put a complete case together after the money has gone.**

**4. A new RBI rule makes it timely.**
- RBI's small-value digital-fraud compensation gives up to ₹25,000, once per person, for frauds totalling up to ₹50,000.
- It applies to **transactions on or after 1 Jan 2027**: 12 days after the final.
- Checked in [RBI's text](https://www.rbi.org.in/Scripts/BS_CircularIndexDisplay.aspx?Id=13543) (RBI/2026-27/167, 24 June 2026, paragraph 76T): **85% of net loss or ₹25,000, whichever is less**, loss up to ₹50,000, once in a lifetime, reported to NCRP/1930 **and** the bank within five calendar days. It is meant for losses caused by the customer's own negligence, which includes sharing an OTP or PIN. *Not settled:* a payment the victim approved after a trick, without a threat (paragraph 4(15A) names only stolen credentials and "coercion or duress").

### How does it work, in one breath?

The victim opens "I got scammed" and tells the story by voice in Tamil, Hindi or English, then adds screenshots.

- **AI does the understanding.** It turns the story into facts, reads the screenshots, names the scam type, finds the matching payments, and writes the complaint and claim text.
- **Plain code does the deciding.** It computes:
  - the totals
  - the timers (the 1930 golden hour and the 72-hour insurance window)
  - whether insurance cover or the RBI scheme *may* apply
  - which channel each step goes to, in what order
- **The user confirms** before anything is sent.
- **The app then tracks** each complaint and claim.

### Is it possible?

| Question | Answer |
|---|---|
| **Legally, for Paytm** | Yes. Paytm is a UPI app provider and, through Paytm Insurance Broking, an IRDAI-licensed **broker**. A broker may help its customer file a claim; the insurer decides. Paytm cannot freeze funds or decide compensation, and this design never does either. It **prepares and routes**; the insurer, bank and police decide. |
| **Technically** | Yes. Built from scratch on documented Sarvam APIs: speech-to-text (`saaras:v4`), `sarvam-105b` with JSON-schema output, and Document AI Extract for screenshots. The rules engine, number guard and matching are plain Python. |
| **Data** | Synthetic only: a fake passbook, generated screenshots and scripted stories. No real victim data. No real NCRP, bank or insurer submission. |
| **Time** | Tonight: a thin working slice plus the pitch. 17–19 Dec: live voice, evals and polish. See §8. |
| **What we cannot do** | File into NCRP directly (it has no public API and needs the citizen's OTP login). Freeze money. Promise money back. Whether Paytm is onboarded to CFCFRMS is **unconfirmed**, so it is listed as a pilot question. |

### Does it fit the hackathon scope?

Karthick registered under statement **4, "Insurance: from afterthought to default"**. The heading can't be changed. Its three bullets, verbatim from devSemble:

- **Insurance at the moment of need:** "Embed protection where the risk or emotion is highest, in a few taps and without a hard pitch."
- **Health and life cover for the uncovered majority:** "Most Indians in Tier 2 towns and beyond are underinsured. What simple, affordable, and trusted product, with what distribution model, would change that?"
- **Insurance for the merchant's business:** "Shops, stock, devices, staff, and liability are largely unprotected."

**We pitch under bullet 1, "Insurance at the moment of need".** A scam call is where both risk and emotion are highest for a UPI user. So Golden Hour covers **both halves** of the statement:

1. **Protection at the risky moment (near miss).** The user reports a suspicious call or message *before* losing money. Golden Hour names the scam and the safe next step.
   - If the user has no cover, it shows **one card**: "UPI fraud cover, ₹30/year, one tap". The card is shown only when relevant, can be dismissed for good, and makes no hard pitch.
   - This is the "embed protection … in a few taps" part.
2. **The claim at the worst moment (loss).** If money is gone, the four drafts are prepared (1930, NCRP, bank, Payment Protect claim) and the claim is ready inside the 72-hour window.
   - This is what moves insurance **"from afterthought to default"**: people believe in cover that pays without a fight.
   - The cover card appears **only after** all recovery steps are done, framed as "protect yourself or your family", and opt-in.

Our research described the open direction for this bullet as "show one opt-in card only when relevant, and after a trigger pre-fill the claim for the user to confirm". Golden Hour does exactly that, for the **cyber-fraud cover Paytm already distributes**.

- **Weak fit with bullet 2 (health/life) and bullet 3 (merchant).** Payment Protect excludes business transactions. We don't pitch under them.
- **Also touches** Trust, Conversations and Underserved (elderly and regional-language victims).
- **It matches what has been rewarded before:**
  - the self-reported Mumbai winner: a high-stakes moment, a number computed from documents, and acting only on approval;
  - the Oct Bengaluru track: AI that "takes actions and delivers measurable outcomes".

### What is the AI work, exactly?

| # | AI job | Model | Why it needs AI |
|---|---|---|---|
| 1 | **Hear** the story in Tamil, Hindi or English code-mix | Sarvam `saaras:v4` (speech-to-text) | Panicked, mixed-language speech |
| 2 | **Extract facts**: what happened, when, amounts mentioned, how the scammer made contact, phone numbers and UPI IDs mentioned, which app or bank was used | Sarvam-105b with JSON-schema output, validated into typed facts | Free-form story to structured fields |
| 3 | **Name the scam type** and the cue words behind it, and **spot not-fraud cases** | Sarvam-105b plus a written scam playbook | Telling digital arrest from fake customer care, investment/task, KYC/bill-cutoff, "receive money" QR and loan-app scams; and a failed payment, non-delivery or wrong UPI ID from fraud |
| 4 | **Read screenshots** (UPI receipts from any app, WhatsApp chats, a fake "warrant") for the UTR, amount, time, UPI ID, phone numbers and links | Sarvam Document AI **Extract** (Sarvam Vision) with a fixed field schema | Many layouts and languages |
| 5 | **Match** what the user says and shows to payments | The LLM proposes; **code verifies** (exact UTR, or amount plus a time window) | Fuzzy references ("I paid him twice yesterday evening") |
| 6 | **Write** the complaint and claim narratives (English) and explain the next steps to the user in their language | Sarvam-105b, then Bulbul (text-to-speech) | Language generation |

**Not AI, on purpose:**
- totals
- cover and scheme checks
- timers
- routing
- deadlines
- the consent gate
- every number and ID shown
- anything that is sent

The LLM writes narratives with **placeholders** (`{AMOUNT_1}`, `{UTR_1}`), and code fills them from the case file. A guard rejects any LLM text that contains digits of its own (§4).

This is the "model interprets, code decides, human confirms" pattern. It matches RBI's RAAI guidance (10 Dec 2026): disclose AI, offer a human, explain decisions, and red-team.

---

## 1. Who it's for and what success looks like

- **User:** a Paytm user, often older or more comfortable in a regional language, who has just been scammed. They may or may not hold Payment Protect.
- **Success for the user:**
  - every complaint and claim is ready **within 10 minutes**;
  - they know the order to act in and what *not* to expect.
- **Pilot metrics for Paytm:**
  - median minutes from report to complaint ready;
  - share of complaints raised inside the first hour;
  - insurance claims filed inside 72 hours and **complete at first submission**;
  - whether the user is still active on Paytm 30 days later.
- **Success at the hackathon:**
  - a live 3-minute demo in Tamil, then Hindi;
  - a published eval table;
  - a clear "who decides" slide.

### Goals
- **Near miss (no money lost):** name the scam, give the safe next step (block, report to 1930/Chakshu, don't share OTP), and, if the user has no cover, show one opt-in cover card. The card is a mock; nothing is bought.
- Turn a spoken story plus screenshots into one **case file**, the single source of truth.
- Produce four drafts from it:
  1. a 1930 call script in the user's language
  2. NCRP complaint fields
  3. a bank or in-app dispute
  4. the **Payment Protect claim**: details plus a document checklist
- Show the timers and an "act now" order of steps.
- Explain whether insurance cover or the RBI scheme *may* apply, and why, with the rule cited. Never promise either.
- Track each complaint and claim (mock dates).

### Non-goals
- Preventing the payment. That is the rejected option A; it becomes one "next step" slide.
- Real submissions.
- Selling insurance to the victim during the crisis.
- Tracing scammers.
- Big-ticket recovery.

### Anti-goals (a failure even if it "works")
- Any invented number, UTR or UPI ID.
- Saying "you will get ₹X".
- Sending anything without a confirm tap.
- Sending a not-fraud case to the police.
- Real personal data in the repo, or raw phone numbers and UPI IDs in logs.
- Copying Paytm or HDFC ERGO brand assets. The mock screens are labelled "prototype" and use no logos.

---

## 2. Approaches considered

| | Approach | Trade-off | Decision |
|---|---|---|---|
| A | **Prevention**: an in-app voice check before a risky payment ("better Ruko") | Dramatic, but already built (Devpost *Ruko*, Thamba, Speepay). UK ombudsman decisions show coached victims beat closed questions. Not an insurance idea. | Not chosen; becomes one slide |
| **B** | **Recovery and claims**: a help desk after the payment | Open space, Paytm's own fraud insurance makes it an Insurance entry, computes numbers from documents, acts only on approval. Calmer demo. | **Chosen by Karthick (16 Dec)** |
| C | Both | Twice the build | Not chosen |

---

## 3. User flow (what the demo shows)

```
[Mock Paytm home]  →  "I got scammed" button
   │
   ▼
① TELL   🎤 Tamil story; live transcript
         Timers: "1930 golden hour: 38 min left" · "Insurance window: 71 h left"
   │
   ▼
② SHOW   📎 UPI receipt(s), WhatsApp chat, fake "warrant" image
         each card: what was read, plus "found in your Paytm history ✓"
         or "from your screenshot only" (paid through another app)
   │
   ▼
③ CHECK  Case file (everything below comes from the case file):
         Scam type: Fake customer care (cues: "refund", "AnyDesk", "OTP")
         Payments: 2 · ₹7,000 + ₹5,000 = ₹12,000
         Payment Protect: active ✓ · cover left this year ₹10,000
               → claim up to ₹10,000 · "HDFC ERGO decides"
         RBI scheme: "Applies to payments from 1 Jan 2027: not for these"
               (in the 2027 demo scenario: "may qualify, up to ₹25,000; your bank decides")
   │
   ▼
④ ACT    Ordered steps, each with [Confirm]:
         1. Call 1930 now (script in Tamil, UTRs read out)
         2. cybercrime.gov.in complaint (pre-filled; copy/download)
         3. Bank / in-app dispute (pre-filled)
         4. Payment Protect claim (pre-filled + checklist: bank statement
            with the fraud payment marked, complaint acknowledgement)
   │
   ▼
⑤ TRACK  Tracker: each step's status and next date (mocked)
```

Near-miss path (no payment found or mentioned):

```
① TELL  "Someone from 'electricity board' said my power will be cut tonight,
         asked me to install an app…"
③ CHECK  Scam type: KYC / bill-cutoff (cues: "power cut tonight", "install app")
         You have not lost money ✓  →  do this now: don't install, don't share OTP,
         report the number (1930 / Chakshu)
         [card, only if no policy] UPI fraud cover · ₹30/year · up to ₹10,000
                                   [Add in one tap]   [Not now]   (mock)
```

After the four steps on the loss path, the same card appears once, for "you or your family", only if no policy exists.

Not-fraud routing beat:
- failed debit → in-app UPI dispute
- non-delivery → consumer grievance
- wrong UPI ID → request to the bank

None of these go to the police.

---

## 4. Architecture

### The standard patterns we follow

| Pattern | What it means here | Why |
|---|---|---|
| **Workflow for the first filing, agent for what follows** (updated 16 Dec, 21:40) | The agent handles replies, because what comes back and in what order cannot be fixed in advance. It is a LangGraph graph (`golden_hour/flow.py`) that pauses until the user answers. The rules in `golden_hour/agent.py` limit its choices. | Replies differ from case to case. |
| **Workflow** (prompt chaining with checks between steps), first filing only | Code runs fixed steps in a fixed order. AI fills in one step at a time; code checks each result before the next step. | Our steps never change order. Fixed steps are easier to test and explain than an AI that picks its own next action. |
| **Claims intake (FNOL) pipeline** | capture → extract → validate → rules → human review → submit → track | This is the common shape of insurance claim intake: AI reads, rules and people decide. |
| **Ports and adapters** | The core knows four small interfaces (hear, understand, read a screenshot, write). Sarvam sits behind them; tests use fakes. | A provider can be swapped or faked without touching the core. |
| **Modular monolith** | One FastAPI app with clearly separated modules. | One thing to run and deploy. Separate services would add work and no value at this size. |
| **Source on every fact** | Each payment records where it came from: `passbook`, `screenshot` or both. | Nothing unproven can pass as proven. |
| **Approval gate and audit log** | Each draft moves `draft → confirmed → tracked`, only by a user tap. Every step is logged with IDs masked. | Accountability. |

### The flow

```
 voice clips (≤30 s each) / typed text          screenshots (PNG/JPG)
        │                                            │
        ▼                                            ▼
 1 HEAR  SpeechToText                        2 READ  ScreenshotReader (background job)
        │ transcript                                 │ Evidence (amount, UTR, time, UPI ID)
        ▼                                            │
 3 UNDERSTAND  StoryReader → StoryFacts (JSON schema)│
        └───────────────┬────────────────────────────┘
                        ▼
 4 MATCH   code: passbook + evidence → Payments, each with its source
                        ▼
 5 DECIDE  code: scam / near miss / not fraud · totals · timers · cover · RBI
                        ▼
 6 WRITE   NarrativeWriter (placeholders only) → guard → code fills real values
                        ▼
 7 CONFIRM user taps Confirm on each draft
                        ▼
 8 TRACK   status and next date (mock)
```

### Modules

```
golden_hour/
  models.py        CaseFile and its parts: the single source of truth
  money.py         paise ↔ "₹12,000", IST time helpers
  rules/           rules.yaml (value, source, checked_on, confidence) + engine.py
  matching.py      link story + evidence to passbook payments
  guard.py         reject digits/IDs in AI text; fill placeholders
  drafts.py        the four drafts; safe template if AI text fails the guard
  ports.py         SpeechToText, StoryReader, ScreenshotReader, NarrativeWriter
  adapters/        sarvam.py (real), fakes.py (tests and offline)
  pipeline.py      runs steps 3-6 in order
  agent.py         the agent's tools and the rules that limit it
  flow.py          the agent as a LangGraph graph: choose, act, ask the user
  mockcase.py      simulated police and insurer replies
  mockpay.py       synthetic passbook and policy
  store.py         SQLite: cases + audit log
  web/             FastAPI routes + one static page
```

### Rules for payments (decided after the builder check)
- **A payment can enter the case from either source:**
  - the Paytm passbook (marked **verified**);
  - a screenshot only (marked **from screenshot, not in Paytm history**), because victims often pay through another app or straight from the bank.
- Both kinds go into totals and drafts, **each labelled**.
- The insurer and the bank verify against bank statements; the app never claims to have verified a screenshot-only payment.
- An amount always comes from the passbook or from the vision output, never from the LLM's words.
- A UTR must appear in one of those two sources.

### Rules for the cover check (Payment Protect, from Paytm's blog; **verify against the HDFC ERGO wording**)
- Cover is active if a policy record exists.
- Claimable amount = min(fraud total, cover left this year). The cap is ₹10,000 a year.
- The report deadline is 72 hours from discovery.
- **Excluded:**
  - business or commercial transactions;
  - losses from physical theft of the phone or card.
- Also excluded on Paytm's page: crypto, gambling, and transactions on suspicious websites.
- Documents Paytm's page lists: policy number, bank statement with the fraud marked, **written bank confirmation that it cannot refund**, and a cyber-cell report or FIR if the insurer asks. So the 72 hours is for **reporting**; the bank letter can follow, and the tracker shows it as pending.
- Output: **may be covered: up to ₹X; the insurer decides**, or **likely not covered because …**

### Rules for the RBI scheme (every output says "your bank decides")
1. Is every fraud payment dated on or after 1 Jan 2027? If not → **not applicable to these payments**.
2. Is the incident total over ₹50,000? If so → **not applicable** (total = all payments in this case).
3. Has the user claimed before (answered yes / no / don't know)? If yes → not applicable; if don't know → **unclear**.
4. Otherwise → **may qualify, up to ₹X; your bank decides**, where X = min(85% of net loss, ₹25,000).

All values now come from RBI's text, and `rules.yaml` marks them `rbi_text` with the paragraph number. Shared OTP or PIN, or a payment under threat (digital arrest): may apply. Tricked without either: "not clear, ask your bank". The bank, not the user, starts the claim: it examines the complaint (at most 45 days), then hands over the form in Annex II(1), then pays within five days. The app pre-loads that form and marks it "later".

### Guard
- Narratives use placeholders, and code fills them.
- `guard.check(text)` fails on any digit run, any UPI-ID pattern, or any phone pattern that is not a filled placeholder value.
- Tonight: digits and IDs only.
- Final: also Tamil and Hindi number words in spoken replies.

---

## 5. Tech stack

| Layer | Choice | Why |
|---|---|---|
| Language / server | Python 3.11+, FastAPI, Uvicorn, Pydantic v2, httpx | Small, typed, well documented |
| Speech-to-text | Sarvam `saaras:v4`, REST, 30 s per clip (the page stops a clip at 28 s and lets the user add another) | v3 is legacy; v4 is the documented default |
| LLM | `sarvam-105b` on `POST /v2/chat/completions`, strict `json_schema` output, temperature 0.2 | Indic-first; output shape is constrained, then validated again with Pydantic |
| Text-to-speech | Sarvam Bulbul v3 | Reply in the user's language |
| Vision | Sarvam Document AI **Extract** (`POST /doc-ai/v1/job/extract`): submit, poll, fetch | Returns named fields. It is async, so it runs in the background while the user talks. If it fails, the user can type what the receipt says, labelled |
| Live voice (final) | Sarvam streaming speech-to-text over WebSocket; design it only if shortlisted | Not needed tonight |
| Rules | Plain Python plus `rules.yaml` with sources | Readable and testable |
| Storage | SQLite | Zero setup |
| Front end | One HTML page with vanilla JS, written new | No build step |
| Synthetic screenshots | HTML templates rendered to PNG with headless Chrome/Playwright | Known answers for the evals |
| Tests / evals | pytest, plus a small eval runner over labelled synthetic cases | Published numbers |
| Packaging | Dockerfile, `.env.example` | One command to run |
| Repo | New public GitHub repo `golden-hour` | Required by the submission form |

**Built new:** all code is written for this hackathon. The README lists the open-source libraries and APIs used.

---

## 6. Evals

**Built on 18 Dec (`evals/`, see `evals/README.md`):** 32 tasks, smaller than the plan below. 12 stories (6 scam types, 4 not-fraud or near-miss, in Tamil, Hindi and English), 9 letters, 3 sample screenshots and 8 agent cases. Code graders only, 3 tries per task, scored by how many tasks pass all 3. Reference answers run in CI. No live scores yet: the AI account is out of credit. The cover and RBI cases below are unit tests in `tests/test_rules.py`.

**Eval set v1, all synthetic and labelled as such:**
- **18 scam cases:**
  - 6 scam types × 3 story languages (Tamil, Hindi, English);
  - 1–3 screenshots each;
  - some paid from another app (screenshot-only payments).
- **6 not-fraud cases:** failed debit, non-delivery and wrong UPI ID, in 2 languages each.
- **4 near-miss cases** (no money lost): the scam is named, and the cover card appears only when no policy exists.
- **Cover and RBI-scheme cases** as pure unit tests:
  - ₹50,000 and ₹50,001;
  - a 31 Dec 2026 payment against a 1 Jan 2027 payment;
  - cover already partly used;
  - business-transaction and device-theft exclusions;
  - "claimed before: don't know".

**Metrics:**
- Exact match on UTR, amount, time (±2 min) and UPI ID, per screenshot.
- Payment-matching precision and recall.
- Scam-type accuracy; routing accuracy on the not-fraud cases.
- **Invented digits or IDs: 0** (guard across all outputs).
- Rules: 100% (unit tests).
- Latency and ₹ cost per case.

**Honesty rules:**
- 3 runs, with the variance reported.
- Every case labelled synthetic.
- Every report committed as it came out.

---

## 7. Safety, privacy and abuse

- **AI disclosure** on screen: "This assistant is AI. Talk to a human: 1930 / Paytm care / HDFC ERGO."
- **Consent gate:** nothing leaves without a confirm tap. Drafts are copy or download only.
- **No promises:** every money line says who decides.
- **Logs:** phone numbers, UPI IDs and UTRs are masked. Synthetic data only. A mock DPDP consent line sits on the intake screen.
- **Abuse: false claims.** The app never decides. Every payment is labelled with its source. The insurer, bank and police verify.
- **Prompt injection from images:** vision output is data. Tools validate it, and no image text can trigger an action.
- **No hard pitch:**
  - The cover card is decided by code (no policy, and a scam risk or loss in this case), never by the LLM.
  - It is shown at most once per case.
  - On the loss path it appears **only after** the recovery steps are done.
  - It is opt-in and can be dismissed for good.
  - It never says the user "should have" had cover.
  - The card is a mock; the demo buys nothing.

---

## 8. Scope by deadline

### Tonight, by 23:59 IST (stage 1 submission)
The submission form needs a pitch file, a Drive demo link, a GitHub repo and the Paytm ₹10 task screenshot.

| Order | Work | Who | Time |
|---|---|---|---|
| 1 | ~~Confirm the Insurance sub-statement~~ Done: see §0 | Karthick | - |
| 2 | Paytm task: referral link, link a bank, pay ₹10, screenshot | Karthick | 15 min |
| 3 | Verify the rules: RBI directions (start date, scope, cap) and the Payment Protect claim terms; write the findings into `rules.yaml` with links | Claude | 15 min |
| 4 | Vision spike on 2 synthetic receipts, then pick the provider | Claude | 15 min |
| 5 | Repo scaffold; CaseFile; rules plus unit tests; guard (digits and IDs) | Claude | 60 min |
| 6 | Thin slice: recorded clip **or** typed story → facts → screenshot read → match → case card → 4 drafts | Claude | 90 min |
| 7 | One-page pitch, 8 sections: team/theme, customer/problem, idea, market, why Paytm, regulatory/partners, first pilot, what we need | Claude drafts, Karthick edits | 40 min |
| 8 | 90-second demo recording to Drive ("anyone with link"), README, push | Karthick + Claude | 30 min |
| 9 | Submit | Karthick | 10 min |

**Cut-off rule:** if item 6 is not working by **22:45**, cut to a **typed** story with one screenshot. The AI output in the demo must be real.

### 17–19 Dec, only if shortlisted
- Live voice via Pipecat (Tamil and Hindi).
- Eval v1, 3 runs, with a results table.
- Tracker screen and the not-fraud beat.
- Spoken-number guard.
- 5-slide deck, a rehearsed 3-minute demo, and a backup video.

### Out of scope at every stage
- Real NCRP, bank, insurer or Paytm integration.
- The prevention check (slide only).
- A mobile app.

---

## 9. Pitch numbers (re-check before use)

- ₹22,495 crore lost, 24 lakh complaints (2025).
- 51% of victims never complain; 1 in 5 UPI-using families hit in 3 years (LocalCircles 2025).
- ₹8,189 crore+ saved through 1930 since 2021, which shows that reporting fast works.
- Payment Protect: about ₹30 a year, up to ₹10,000 cover, 72-hour reporting window. Launched Dec 2022 with HDFC ERGO. Covers UPI on any app.
- RBI scheme: up to ₹25,000, once per person, fraud ≤ ₹50,000, transactions on or after 1 Jan 2027.
- Paytm: 8.5 crore monthly transacting users. Paytm Insurance Broking holds an IRDAI direct broker licence (no. 700, valid to Feb 2029).

---

## 10. Risks and unknowns

| Risk | Effect | Handling |
|---|---|---|
| Judges read "moment of need" as selling only, and see claims as off-brief | Fit questioned | The pitch opens with the near-miss cover card (protection in a few taps), then shows the claim as what makes cover worth buying ("afterthought → default") |
| The RBI scheme excludes payments the victim approved | One demo line weakens | The output says "unclear: ask your bank". The insurance and 1930 value stands without it. |
| Payment Protect terms have changed since 2022 | Wrong cover rules | Step 3 tonight; `rules.yaml` carries a "verified on" date |
| Sarvam Vision is slow or async, with no fallback key | Screenshot step is slow | Use Sarvam even if slow, or the typed receipt path, labelled |
| Judges see a "form filler" | Lower score | Lead with the timers, matching evidence to payments, and the eval table |
| Solo against teams of 3 | Less polish | Narrow scope, real numbers, a tight demo |

---

## 11. Left to the builder

- Repo layout, test names, prompt wording, the scam playbook text and the UI styling.
- NCRP and claim field names: match the public forms as far as they are visible, and mark guesses.
- Synthetic data volumes beyond §6.

## 12. Calls made by Claude (please check)

1. The name "Golden Hour" and the repo name `golden-hour`.
2. The pitch sits under bullet 1, "Insurance at the moment of need", through Paytm's own fraud cover (Payment Protect). It covers both the near-miss cover card and the loss-time claim. The cover card is placed after the recovery steps, never before.
3. Screenshot-only payments are allowed, and labelled.
4. The RBI line shows min(85% of net loss, ₹25,000) as an upper limit, marked "your bank decides".
5. The demo includes a labelled Jan 2027 scenario, so the RBI line can be shown truthfully.
6. Narratives use placeholders, and the digit guard is new work tonight.
7. Everything is built from scratch for this hackathon (Karthick's decision, 16 Dec).
8. Eval set: 18 scam cases plus 6 not-fraud cases plus rule unit tests. (Built 18 Dec as 32 smaller tasks: see section 6.)
9. The 22:45 cut-off rule.
