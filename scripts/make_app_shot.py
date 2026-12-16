"""Photograph the agent screen for the pitch, from the real app with live AI. Start the app on port 8017 first.

uv run --no-project --with playwright python scripts/make_app_shot.py [saved-case-id]

With a case id it shows that saved live case again, without calling the AI.
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "receipts"
STORY = ("கஸ்டமர் கேர்ல இருந்து பேசுறேன்னு சொன்னாங்க. ரீஃபண்ட் தரோம்னு சொல்லி முதல்ல ஏழாயிரம் ரூபாய் அனுப்ப சொன்னாங்க, "
         "அப்புறம் இன்னும் ஐயாயிரம் அனுப்பிட்டேன். அப்புறம் தான் ஏமாந்துட்டேன்னு தெரிஞ்சது.")

with sync_playwright() as pw:
    page = pw.chromium.launch(channel="chrome").new_context(viewport={"width": 436, "height": 900}, device_scale_factor=2).new_page()
    page.goto("http://127.0.0.1:8017/")
    page.click("[data-lang=en]")
    if len(sys.argv) > 1:
        page.evaluate("async (id) => { caseId = id; show(await (await fetch('/api/cases/' + id)).json()); }", sys.argv[1])
    else:
        page.fill("#story", STORY)
        page.set_input_files("#files", [str(DATA / "in_passbook.png"), str(DATA / "other_app.png")])
        page.wait_for_function("() => document.querySelectorAll('#evidence .chip').length === 2", timeout=40000)
        page.click("#go")
        page.wait_for_selector("#letter input", state="attached", timeout=40000)
        page.set_input_files("#letter input", str(DATA / "bank_letter.png"))
    page.wait_for_selector(".agent ~ .draft .btns", timeout=60000)
    page.add_style_tag(content="header,footer,#input{display:none!important} main{padding:8px!important}")
    page.evaluate("() => scrollTo(0, 0)")
    end = page.locator(".agent").bounding_box()
    page.screenshot(path=str(ROOT / "docs/pitch/app.png"), full_page=True, clip={"x": 0, "y": 0, "width": 436, "height": end["y"] + end["height"] + 8})
    print(page.locator(".agent").inner_text())
