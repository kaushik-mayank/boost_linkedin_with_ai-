"""
brain.py — The AI Brain (corrected).

Talks to whichever FREE model you set in .env (groq / gemini / ollama).
This version:
  - Adds a browser User-Agent so Cloudflare doesn't block Groq (error 1010).
  - Forces your .env values to win over any leftover Windows environment variable.
  - Reads .env as utf-8-sig so a hidden Notepad character can't corrupt the key.
  - Reports each provider's REAL error instead of only the last one.
"""

import os
import json
import time
import urllib.request
import urllib.error

_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"


def _load_env():
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    env_path = os.path.join(here, ".env")
    if os.path.exists(env_path):
        # utf-8-sig strips a hidden BOM that Notepad sometimes adds
        with open(env_path, "r", encoding="utf-8-sig") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, val = line.split("=", 1)
                # FORCE the .env value to win (override stale OS environment vars)
                os.environ[key.strip()] = val.strip()

_load_env()

PROVIDER = os.environ.get("LLM_PROVIDER", "groq").lower()
FALLBACK = os.environ.get("LLM_FALLBACK", "ollama").lower()

GROQ_MODEL   = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "llama3.1:8b")
OLLAMA_URL   = os.environ.get("OLLAMA_URL", "http://localhost:11434")


def _http_post(url, headers, payload, timeout=120):
    data = json.dumps(payload).encode("utf-8")
    headers = {"User-Agent": _UA, **headers}   # UA first so it can't be dropped
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _call_groq(system, user, temperature):
    key = os.environ.get("GROQ_API_KEY", "").strip()
    if not key:
        raise RuntimeError("GROQ_API_KEY is empty — paste your key in .env after GROQ_API_KEY=")
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    payload = {
        "model": GROQ_MODEL,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "temperature": temperature,
    }
    out = _http_post(url, headers, payload)
    return out["choices"][0]["message"]["content"]


def _call_gemini(system, user, temperature):
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        raise RuntimeError("GEMINI_API_KEY is empty — paste your key in .env")
    url = (f"https://generativelanguage.googleapis.com/v1beta/models/"
           f"{GEMINI_MODEL}:generateContent?key={key}")
    headers = {"Content-Type": "application/json"}
    payload = {
        "system_instruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": user}]}],
        "generationConfig": {"temperature": temperature},
    }
    out = _http_post(url, headers, payload)
    return out["candidates"][0]["content"]["parts"][0]["text"]


def _call_ollama(system, user, temperature):
    url = f"{OLLAMA_URL}/api/chat"
    headers = {"Content-Type": "application/json"}
    payload = {
        "model": OLLAMA_MODEL,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "options": {"temperature": temperature},
        "stream": False,
    }
    out = _http_post(url, headers, payload, timeout=600)
    return out["message"]["content"]


_DISPATCH = {"groq": _call_groq, "gemini": _call_gemini, "ollama": _call_ollama}


def think(system, user, temperature=0.7, provider=None):
    """Ask the AI. Returns text. Reports every provider's real error if all fail."""
    primary = (provider or PROVIDER).lower()
    order = [primary]
    if FALLBACK and FALLBACK != primary:
        order.append(FALLBACK)

    errors = []
    for prov in order:
        fn = _DISPATCH.get(prov)
        if not fn:
            errors.append(f"{prov}: unknown provider name")
            continue
        try:
            return fn(system, user, temperature).strip()
        except urllib.error.HTTPError as e:
            body = ""
            try:
                body = e.read().decode(errors="replace")[:300]
            except Exception:
                pass
            errors.append(f"{prov}: HTTP {e.code} — {body}")
            if e.code == 429:      # rate limited: brief pause before fallback
                time.sleep(2)
        except Exception as e:
            errors.append(f"{prov}: {e}")

    raise RuntimeError("All providers failed.\n  " + "\n  ".join(errors))


def think_json(system, user, temperature=0.4, provider=None):
    """Same as think(), but returns parsed JSON. Robust to fences/stray text."""
    raw = think(system,
                user + "\n\nRespond with ONLY valid JSON. No prose, no markdown fences.",
                temperature=temperature, provider=provider)
    cleaned = raw.replace("```json", "").replace("```", "").strip()
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start != -1 and end != -1:
        cleaned = cleaned[start:end + 1]
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        fixed = think("You fix broken JSON. Output only valid JSON.",
                      f"Fix this into valid JSON:\n{cleaned}", temperature=0)
        fixed = fixed.replace("```json", "").replace("```", "").strip()
        return json.loads(fixed)


def active_provider_info():
    names = {
        "groq": f"Groq (free API) · {GROQ_MODEL}",
        "gemini": f"Gemini (free API) · {GEMINI_MODEL}",
        "ollama": f"Ollama (local, offline) · {OLLAMA_MODEL}",
    }
    return names.get(PROVIDER, PROVIDER), names.get(FALLBACK, FALLBACK)