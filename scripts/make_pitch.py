"""Print docs/pitch/index.html to a PDF. Usage: python scripts/make_pitch.py [path-to-chrome]"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

CHROME = sys.argv[1] if len(sys.argv) > 1 else "C:/Program Files/Google/Chrome/Application/chrome.exe"
PITCH = Path(__file__).resolve().parent.parent / "docs" / "pitch"
OUT = PITCH / "golden-hour-pitch.pdf"
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={tmp}/p",
                    f"--print-to-pdf={OUT}", (PITCH / "index.html").as_uri()], check=True, capture_output=True, timeout=90)
pages = len(re.findall(rb"/Type\s*/Page[^s]", OUT.read_bytes()))
print(f"{OUT.name}: {pages} page(s), {OUT.stat().st_size / 1024:.0f} KB (limit 2048 KB)")
