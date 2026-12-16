# Prior art check: "Ruko" (16 Dec 2026)

Question: has a pre-payment voice scam check ("Ruko") already been built?

## Answer: yes, almost exactly, as a hackathon prototype

| Project | What it does | When it acts | Stack | Evidence |
|---|---|---|---|---|
| **Ruko** (Devpost) | Bank flags a possibly coached payment, holds it, and a voice agent **phones** the customer (English/Hindi). Customer reads a one-time code word from the app to prove the call is real. Also a public "paste a message / describe a call" checker. | Before payment | Bolna voice platform + Sarvam models (Hindi) | 5 live test calls, 2 ran the full flow and blocked a scripted "digital arrest" victim (TTS voice, not a real person). Self-reported. https://devpost.com/software/ruko |
| **Thamba** (Devpost) | Browser tool held near the phone during a scam call; rules engine for the scam script in 3 languages + Gemini; WhatsApp bot for forwarded voice notes and fake warrants. | During the call | Rules engine (<100 ms) + Google Gemini | Self-reported. https://devpost.com/software/thamba |
| **Speepay** (SIH 2026 entry) | Voice-first layer on UPI with real-time scam detection in one confirmation step; for elderly and low-literacy users. | Before payment | Not known | Slide deck only |
| **DhvaniKavach**, **VishKill** (Central Bank of India / MANIT hackathon, 2nd runner-up) | Live call-audio scam risk score. | During the call | Voice analysis | Hackathon entries |
| **Raksha** (AWS Builder Center) | Hindi agent scoring suspicious messages against Indian scam playbooks (incl. digital arrest). | Before / any time | AWS | https://builder.aws.com/content/3JaXJDoVJjDmIQnKzN894bvUFUb/raksha |
| Revolut, UK banks | Payment-purpose menus and in-app live-chat interventions. UK Ombudsman decisions say **closed questions fail because victims are coached**; open questions and live chat work better. | Before payment | In-house | financial-ombudsman.org.uk decisions (e.g. DRN-5271810) |

None of these is shown deployed by a bank, NPCI or a UPI app.

## What is still open
- **Tamil / Kannada / Malayalam**: Ruko is English/Hindi only.
- **In-app instead of an outbound call**: digital-arrest victims are kept on the scammer's call for hours, so an outbound bank call may not even get through, and it can be spoofed (Ruko needed a code word to fix that).
- **Measured evals**: nobody publishes precision/recall or the false-alarm rate on normal payments.
- **After the scam (recovery)**: (**wrong, see the update at the end**) a quick search found **no AI agent** that helps a victim in the first hour: pull the UTRs, read screenshots, pre-fill the 1930/NCRP complaint and the bank dispute, explain RBI's ₹25,000 compensation (from 1 Jan 2027) and track status. Only guides and wikis exist.

## Source research
- Ranked statements: `C:\Users\karth\Desktop\resume-latex\reports\Paytm hackathon open idea gaps.md`
- Trust notes: `C:\Users\karth\Desktop\resume-latex\research_notes\Paytm hackathon open idea gaps\cross_cutting.md`

## Update, 16 Dec 2026, 21:15: the "no AI agent after the scam" finding above was wrong

A deeper search found three hackathon projects that already turn a victim's story into a 1930 script, a complaint and a bank letter:
[Kavach](https://github.com/ashusnapx/hackathon) (also a worksheet for the police refund portal), [Fraud First Aid](https://github.com/kinnuworks/fraud-first-aid) (live voice agent, ten languages, reminders, Ombudsman complaint) and [Saathi 1930](https://github.com/JayanthMalladi/saathi-1930).
A search of their code found no insurance claim help. The government's own refund portal (mrm-ncrp.mha.gov.in) has run since April 2026.

Never claim "first" or "only". Our difference: inside a payment app, with the payment record and the policy, following the frozen money and the claim after day one.
