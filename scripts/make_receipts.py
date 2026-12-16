"""Render two unbranded, synthetic UPI receipts with known values. Run again just before a demo.

Usage: python scripts/make_receipts.py [path-to-chrome]
"""
import html
import json
import subprocess
import sys
import tempfile
from datetime import timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from golden_hour import mockpay, money  # noqa: E402

CHROME = sys.argv[1] if len(sys.argv) > 1 else "C:/Program Files/Google/Chrome/Application/chrome.exe"
OUT = ROOT / "data" / "receipts"
PAGE = """<meta charset=utf-8><style>body{{margin:0;font:16px Segoe UI,sans-serif;background:{bg};width:420px;height:720px}}
main{{margin:24px;padding:28px;background:#fff;border-radius:18px}}h1{{font-size:44px;margin:6px 0}}dt{{color:#667;font-size:13px;margin-top:14px}}
dd{{margin:2px 0;font-size:17px}}small{{color:#889}}</style><main><div>Payment successful</div><h1>{amount}</h1><dl>
<dt>Paid to</dt><dd>{name}</dd><dt>UPI ID</dt><dd>{vpa}</dd><dt>Date and time</dt><dd>{time}</dd>
<dt>UPI transaction ID (UTR)</dt><dd>{utr}</dd><dt>From</dt><dd>{app}</dd></dl><small>Synthetic sample. Not a real payment.</small></main>"""

LETTER = """<meta charset=utf-8><style>body{margin:0;background:#fff;font:19px/1.5 Segoe UI,sans-serif;width:640px;height:620px}main{padding:34px 40px}h1{font-size:26px;margin:0 0 18px}small{color:#889}</style>
<main><h1>Demo Bank</h1><p><b>Reply to your complaint about UPI payments</b></p><p>Dear Customer,</p>
<p>We have examined your complaint. Our records show that the payments were made from your registered phone and approved with your UPI PIN.</p>
<p>We therefore regret that the bank cannot refund the amount.</p><p>Customer Care<br>Demo Bank</p><small>Synthetic sample. Not a real bank or letter.</small></main>"""


def shoot(page: str, name: str, size: str):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        src = Path(tmp) / "r.html"
        src.write_text(page, encoding="utf-8")
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=2",
                        f"--user-data-dir={tmp}/profile", f"--window-size={size}", f"--screenshot={OUT / name}",
                        src.as_uri()], check=True, capture_output=True, timeout=60)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    now = mockpay.demo_now()
    book, _ = mockpay.load(now)
    first = book[0]
    rows = {
        "in_passbook.png": dict(amount_paise=first.amount_paise, utr=first.utr, paid_at=first.paid_at, vpa=first.payee_vpa,
                                name=first.payee_name, app="Sample app A", bg="#e9eefb"),
        "other_app.png": dict(amount_paise=500000, utr="635099887766", paid_at=now - timedelta(minutes=14),
                              vpa="verify.refund@demobank", name="Refund Verification", app="Sample app B", bg="#efe7f7"),
    }
    truth = {}
    for name, r in rows.items():
        page = PAGE.format(amount=money.inr(r["amount_paise"]), time=r["paid_at"].strftime("%d %b %Y, %I:%M %p"),
                           **{k: html.escape(r[k]) for k in ("vpa", "name", "app", "bg", "utr")})
        shoot(page, name, "420,720")
        truth[name] = {"amount_paise": r["amount_paise"], "utr": r["utr"], "paid_at": r["paid_at"].isoformat(), "payee_vpa": r["vpa"]}
    shoot(LETTER, "bank_letter.png", "640,620")
    (OUT / "truth.json").write_text(json.dumps(truth, indent=2), encoding="utf-8")
    print("wrote", ", ".join(truth))


if __name__ == "__main__":
    main()
