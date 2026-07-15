"""
check_groq.py — standalone Groq test. Run:  python check_groq.py
It reads your .env directly (ignoring any Windows environment variable) and
prints exactly what Groq says, so we can see the REAL error.
"""
import json
import urllib.request
import urllib.error

key = None
model = "openai/gpt-oss-120b"

try:
    # utf-8-sig strips a hidden BOM character Notepad sometimes adds
    with open(".env", encoding="utf-8-sig") as f:
        for line in f:
            line = line.strip()
            if line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k, v = k.strip(), v.strip()
            if k == "GROQ_API_KEY":
                key = v
            if k == "GROQ_MODEL" and v:
                model = v
except FileNotFoundError:
    print("!! No .env file found. Run this from inside the linkedin-agency-ai folder.")
    raise SystemExit

print("Model to test:", model)

if not key:
    print("!! GROQ_API_KEY is EMPTY in .env. Paste your key right after 'GROQ_API_KEY='")
    raise SystemExit

print(f"Key loaded: starts '{key[:4]}' ends '{key[-4:]}', length {len(key)} chars")
if " " in key or "\t" in key:
    print("!! PROBLEM FOUND: your key line contains a SPACE or extra words.")
    print("   The line must be ONLY:  GROQ_API_KEY=gsk_xxxxx   (no spaces, no notes after it)")

url = "https://api.groq.com/openai/v1/chat/completions"
payload = json.dumps({
    "model": model,
    "messages": [{"role": "user", "content": "say OK"}],
}).encode()
req = urllib.request.Request(
    url, data=payload,
    headers={
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
        # A browser-like User-Agent so Cloudflare doesn't block us (error 1010):
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
    },
    method="POST",
)

try:
    with urllib.request.urlopen(req, timeout=60) as r:
        out = json.loads(r.read())
    print("\n==> SUCCESS. Groq replied:", out["choices"][0]["message"]["content"])
    print("==> Your key + model work fine. So the bug is in how the APP loads the key.")
    print("    Apply the one-line 'setdefault' fix in the chat and it will work.")
except urllib.error.HTTPError as e:
    body = e.read().decode(errors="replace")
    print(f"\n==> GROQ RETURNED AN ERROR: HTTP {e.code}")
    print(body)
except Exception as e:
    print("\n==> COULD NOT REACH GROQ AT ALL (network / firewall / proxy / antivirus):")
    print(repr(e))