"""Photograph the app for the README, in the offline demo (no AI, no key). The page itself says so in every picture.

    python scripts/make_receipts.py      # fresh times, so the 72-hour limit has not passed
    python -m golden_hour --offline
    uv run --no-project --with playwright python scripts/make_screens.py
    git restore data/receipts
"""
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
DATA, OUT = ROOT / "data" / "receipts", ROOT / "docs" / "images"
STORY = ("Someone called and said he was from customer care. He promised a refund and first asked me to send seven thousand rupees. "
         "Then I sent five thousand more. After that I understood it was a scam.")
QUIET = "header{position:static!important} main{max-width:none!important} *{animation:none!important;transition:none!important}"

with sync_playwright() as pw:
    page = pw.chromium.launch(channel="chrome").new_context(viewport={"width": 430, "height": 900}, device_scale_factor=2).new_page()
    page.goto("http://127.0.0.1:8017/")
    page.wait_for_selector(".offline")
    page.add_style_tag(content=QUIET)

    page.click("[data-lang=ta]")
    page.evaluate("() => document.fonts.ready")
    page.screenshot(path=str(OUT / "app-start.png"))

    page.click("[data-lang=en]")
    page.fill("#story", STORY)
    page.set_input_files("#files", [str(DATA / "in_passbook.png"), str(DATA / "other_app.png")])
    page.wait_for_function("() => document.querySelectorAll('#evidence .chip').length === 2")
    page.click("#go")
    page.wait_for_selector("#letter input", state="attached")
    page.add_style_tag(content="#input,.call{display:none!important} main{padding-top:8px!important}")
    page.evaluate("() => scrollTo(0, 0)")
    page.wait_for_timeout(400)
    page.screenshot(path=str(OUT / "app-papers.png"))

    page.set_input_files("#letter input", str(DATA / "bank_letter.png"))
    page.wait_for_selector(".agent ~ .draft .btns")
    page.wait_for_timeout(400)
    page.evaluate("() => scrollTo(0, 0)")
    page.screenshot(path=str(OUT / "app-agent.png"))
    print(page.locator(".agent").inner_text().encode("ascii", "replace").decode())
