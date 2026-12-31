"""One Sarvam chat call. Run: python scripts/sarvam_hello.py"""
import os
import sys

from dotenv import load_dotenv
from sarvamai import SarvamAI

load_dotenv()
key = os.environ.get("SARVAM_API_KEY")
if not key:
    sys.exit("SARVAM_API_KEY is empty. Paste your key into .env first.")

client = SarvamAI(api_subscription_key=key)
response = client.chat.completions_v2(
    model="sarvam-105b",
    messages=[{"role": "user", "content": "What is the capital of India?"}],
    max_tokens=2048,
)
print(response.choices[0].message.content)
