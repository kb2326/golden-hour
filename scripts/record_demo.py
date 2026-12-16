"""Record the demo video from the real, running app. Start the app on port 8017 first.

uv run --no-project --with playwright --with imageio-ffmpeg python scripts/record_demo.py

Needs demo/story-ta.wav (the spoken story) and fresh receipts from scripts/make_receipts.py.
Writes demo/golden-hour-demo.mp4. Every AI result on screen is a live call.
"""
import base64
import subprocess
import time
import wave
from pathlib import Path

import imageio_ffmpeg
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT, FRAMES = ROOT / "demo", ROOT / "demo" / "frames"
VOICE, URL = OUT / "story-ta.wav", "http://127.0.0.1:8017/"
NEAR_MISS = "I got a message that my electricity will be cut tonight unless I pay ₹10 through a link. I have not paid anything."

OVERLAY = """
addEventListener('DOMContentLoaded', () => {
  const s = document.createElement('style');
  s.textContent = `::-webkit-scrollbar{display:none} body{padding-bottom:110px!important}
    #cap{position:fixed;left:0;right:0;bottom:0;z-index:99;background:#12213a;color:#fff;font:600 23px/1.35 "Segoe UI",sans-serif;padding:16px 40px;min-height:62px;display:flex;align-items:center;justify-content:center;text-align:center}
    #cap:empty{display:none}
    #card{position:fixed;inset:0;z-index:100;background:#0b5a5e;color:#fff;font-family:"Segoe UI",sans-serif;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;gap:14px;padding:0 120px}
    #card[hidden]{display:none} #card b{font-size:64px;line-height:1.1} #card p{font-size:29px;line-height:1.35;margin:0} #card small{font-size:19px;opacity:.85;margin-top:18px}
    #dot{position:fixed;z-index:101;width:26px;height:26px;margin:-13px 0 0 -13px;border-radius:50%;background:#f5a623cc;border:3px solid #fff;box-shadow:0 1px 6px #0006;pointer-events:none;left:-50px;top:0}`;
  document.head.append(s);
  for (const id of ['cap', 'card', 'dot']) { const d = document.createElement('div'); d.id = id; d.setAttribute('aria-hidden', 'true'); document.body.append(d); }
  document.getElementById('card').hidden = true;
  addEventListener('mousemove', (e) => { const d = document.getElementById('dot'); d.style.left = e.clientX + 'px'; d.style.top = e.clientY + 'px'; });
});
"""


def main():
    FRAMES.mkdir(parents=True, exist_ok=True)
    for old in FRAMES.iterdir():
        old.unlink()
    shots, marks = [], {}
    with wave.open(str(VOICE)) as w:
        voice_seconds = w.getnframes() / w.getframerate()

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", args=[
            "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream",
            f"--use-file-for-fake-audio-capture={VOICE}%noloop"])
        page = browser.new_context(viewport={"width": 1280, "height": 720}, device_scale_factor=1.5,
                                   permissions=["microphone", "clipboard-write"]).new_page()
        problems = []
        page.on("console", lambda m: problems.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: problems.append(str(e)))
        page.add_init_script(OVERLAY)
        page.goto(URL)
        page.click("[data-lang=en]")

        cdp = page.context.new_cdp_session(page)

        def on_frame(f):
            path = FRAMES / f"{len(shots):05d}.jpg"
            path.write_bytes(base64.b64decode(f["data"]))
            shots.append((path, f["metadata"]["timestamp"]))
            cdp.send("Page.screencastFrameAck", {"sessionId": f["sessionId"]})

        cdp.on("Page.screencastFrame", on_frame)

        def say(text, seconds=0.0):
            page.evaluate("t => document.getElementById('cap').textContent = t", text)
            page.wait_for_timeout(seconds * 1000)

        def card(html, seconds):
            page.evaluate("h => { const c = document.getElementById('card'); c.innerHTML = h; c.hidden = false; }", html)
            page.wait_for_timeout(seconds * 1000)
            page.evaluate("() => document.getElementById('card').hidden = true")

        def show(target, block="start", gap=14):
            page.locator(target).first.evaluate(
                "(e, [b, g]) => { const r = e.getBoundingClientRect(), top = document.querySelector('header').offsetHeight; scrollTo({top: scrollY + (b === 'start' ? r.top - top - g : r.bottom - innerHeight + 84), behavior: 'smooth'}); }", [block, gap])
            page.wait_for_timeout(700)

        def click(target):
            box = page.locator(target).first.bounding_box()
            page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2, steps=18)
            page.wait_for_timeout(250)
            page.locator(target).first.click()

        cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 92, "maxWidth": 1920, "maxHeight": 1080})
        card("<b>Golden Hour</b><p>Scammed on UPI? Tell the story once.<br>Every complaint and the insurance claim is ready in minutes.</p>"
             "<small>Real screen recording with live AI. Sample payments. The voice is computer-generated.</small>", 5.5)

        # 1. speak
        say("The victim taps once and speaks, in Tamil.", 1.5)
        click("#mic")
        marks["voice"] = time.time()
        half = voice_seconds / 2
        say("“Someone called, claiming to be customer care. They promised a refund and told me to install AnyDesk.”", half)
        say("“First ₹7,000 went. Then I sent ₹5,000. Now they do not pick up. I did not share any OTP.”", half + 0.6)
        click("#mic")
        say("AI writes down the Tamil speech.")
        page.wait_for_function("() => document.getElementById('story').value.length > 40", timeout=30000)
        heard = page.input_value("#story")
        page.wait_for_timeout(2200)

        # 2. screenshots
        show("label.upload", gap=90)
        say("Add the payment screenshots. AI reads the amount, UTR and time.", 0.6)
        page.set_input_files("#files", [str(ROOT / "data/receipts/in_passbook.png"), str(ROOT / "data/receipts/other_app.png")])
        page.wait_for_function("() => document.querySelectorAll('#evidence li').length === 2 && /7,000/.test(document.getElementById('evidence').textContent) && /5,000/.test(document.getElementById('evidence').textContent)", timeout=40000)
        page.wait_for_timeout(1800)
        page.select_option("#claimed", "false")
        show("#go", "end")
        click("#go")
        say("AI sorts the facts. Plain code does the totals, deadlines and rules.")
        page.wait_for_selector("#result .sum", timeout=40000)

        # 3. the case
        show("#result")
        say("Two clocks: the first hour to freeze the money, and 72 hours to tell the insurer.", 4)
        say("₹7,000 is confirmed by Paytm history. ₹5,000 comes from the screenshot only, and the app says so.", 4.5)
        show("#result .card:has(.sum) + .card")
        say("It says what may apply and who decides. It never promises money.", 4.5)

        # 4. the papers
        for caption, seconds in [
            ("Paper 1: what to say on the 1930 call.", 3.2),
            ("Paper 2: the cybercrime complaint in English, from the victim’s own words. Code fills in every number.", 6.5),
            ("Paper 3: the bank letter, built on RBI’s complaint rules and time limits.", 2.2),
            ("Paper 4: the Payment Protect claim, with the list of proofs to attach.", 3)]:
            show("#result details[open]")
            say(caption, seconds)
            show("#result details[open] .btns", "end")
            page.wait_for_timeout(3600 if "Paper 3" in caption else 1500 if "Paper 4" in caption else 0)
            click("#result details[open] .btns .primary")
            page.wait_for_timeout(600)
        say("The victim checks and sends each paper. The app never submits anything by itself.", 3)

        # 5. near miss
        page.goto(URL)
        page.click("[data-lang=en]")
        page.select_option("#cover", "false")
        say("And if no money is lost yet?", 0.8)
        page.locator("#story").press_sequentially(NEAR_MISS, delay=9)
        show("#go", "end")
        click("#go")
        page.wait_for_selector("#result .card", timeout=40000)
        show("#result")
        say("It names the scam, says what to do, and offers ₹30-a-year cover once: insurance at the moment of need.", 6.5)
        near_miss = page.inner_text("#result")

        card("<b>AI understands.<br>Code decides.<br>The user confirms.</b><p>Golden Hour</p>"
             "<small>Prototype for the Paytm Build for India AI Hackathon. Independent entry, not a Paytm or HDFC ERGO product.</small>", 5)
        page.evaluate("() => document.getElementById('card').hidden = false")
        page.wait_for_timeout(300)
        cdp.send("Page.stopScreencast")
        browser.close()

    start = shots[0][1]
    lines = []
    for i, (path, at) in enumerate(shots):
        end = shots[i + 1][1] if i + 1 < len(shots) else at + 0.5
        lines += [f"file 'frames/{path.name}'", f"duration {max(end - at, 0.001):.4f}"]
    (OUT / "frames.txt").write_text("\n".join(lines) + f"\nfile 'frames/{shots[-1][0].name}'\n", encoding="utf-8")
    video, delay = OUT / "golden-hour-demo.mp4", int((marks["voice"] - start) * 1000) + 150
    run = subprocess.run([
        imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(OUT / "frames.txt"), "-i", str(VOICE),
        "-filter_complex", f"[0:v]fps=30,scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,format=yuv420p[v];[1:a]adelay={delay}:all=1,apad[a]",
        "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "20", "-preset", "medium", "-c:a", "aac", "-b:a", "128k",
        "-t", f"{shots[-1][1] - start + 0.3:.2f}", "-movflags", "+faststart", str(video)], capture_output=True, text=True)
    print(run.stderr[-800:] or "video encoded")
    print(f"{video.name}: {shots[-1][1] - start:.1f} s, {video.stat().st_size / 1e6:.1f} MB, {len(shots)} frames, voice at {delay / 1000:.1f} s")
    print("heard from the microphone:", heard)
    print("near miss screen:", near_miss[:300].replace("\n", " | "))
    print("page errors:", problems or "none")


if __name__ == "__main__":
    main()
