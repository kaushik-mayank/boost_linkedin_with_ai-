# LinkedIn Agency AI — Your Free, Local Marketing Strategist

A complete AI system that behaves like a top-tier LinkedIn marketing agency —
strategy, weekly content plans, hashtags, tagging, image prompts, and a
week-over-week improvement loop — running **100% free** on your own laptop.

It never touches LinkedIn. It writes plans to files. **You post manually.**

---

## What it does

- Builds a real **strategy** (positioning, audience persona, content pillars, funnel focus)
- Every week, writes a full **content plan**: hooks, captions, hashtags, tag ideas, best times, image prompts
- Gives every post a **unique ID** (e.g. `P1-W2-03`)
- Lets you type in **real performance numbers**, then **reviews and improves** next week's plan
- Saves everything as **timestamped files** in the `output/` folder

---

## Part A — Install (non-technical, ~15 minutes, one time)

You need two things: **Python** (to run the app) and **one free AI provider**.

### Step 1 — Install Python

1. Go to **https://www.python.org/downloads/**
2. Click the big yellow **Download Python** button.
3. Run the installer. **On Windows, tick the box "Add Python to PATH"** before clicking Install. This matters.
4. Finish the install.

### Step 2 — Get the project onto your computer

You already have this folder (`linkedin-agency-ai`). Put it somewhere easy, like your Desktop.

### Step 3 — Pick ONE free AI (choose A to start)

**Option A — Groq (recommended: fast, free, no credit card)**
1. Go to **https://console.groq.com**
2. Sign up (Google login is fine).
3. Click **API Keys → Create API Key**. Copy the key.
4. In this folder, make a copy of `.env.example` and rename the copy to `.env`
5. Open `.env` in Notepad. Paste your key after `GROQ_API_KEY=` so it looks like:
   `GROQ_API_KEY=gsk_your_key_here`
6. Save the file.

**Option B — Google Gemini (free, highest quality)**
1. Go to **https://aistudio.google.com/app/apikey**, sign in, **Create API key**.
2. In `.env`, set `LLM_PROVIDER=gemini` and paste the key after `GEMINI_API_KEY=`.

**Option C — Ollama (100% offline, no key, no limits — great for privacy)**
1. Download from **https://ollama.com** and install.
2. Open a terminal and run: `ollama pull llama3.1:8b`
3. In `.env`, set `LLM_PROVIDER=ollama`.
   On your i7/32GB laptop this runs comfortably (expect ~10–15 words/second).

> Tip: Keep `LLM_FALLBACK=ollama` in `.env`. If your free API hits its daily
> limit, the app automatically switches to the local model so you're never stuck.

### Step 4 — Start the app

**Windows:** double-click **`START_WINDOWS.bat`**
**Mac/Linux:** open Terminal in this folder and run: `./start_mac_linux.sh`

The first run installs one small package and then your browser opens automatically
at `http://localhost:8501`. That's the dashboard.

If double-click doesn't work, open a terminal in this folder and type:
```
pip install -r requirements.txt
streamlit run app.py
```

---

## Part B — How to use it each week

1. **Tab 1 · Projects** — create your account once (niche, audience, goal). The AI builds your strategy.
2. **Every Saturday → Tab 2 · Weekly Stats** — type last week's numbers from your LinkedIn analytics.
3. **Tab 3 · Generate Plan** — click one button. The AI decides its own posting cadence for the week
   (it can plan more than one post on a day if the account's phase calls for it) and your posts appear
   and save to `output/`.
4. **During the week** — open the `.md` file in `output/`, copy each caption, and post manually.
5. **Next Saturday → Tab 4 · Track & Improve** — enter how each post did, click **Run AI review**.
   The review feeds into your project's memory (`memory/` folder) automatically.
6. **Every few weeks → Tab 5 · Strategy** — click **Run Strategic Audit** to have the AI review the
   whole project's history and decide whether to continue, tune, or rebuild the strategy. If it
   recommends a rebuild, it writes its own rebuild brief first — nothing is applied without your confirmation.

That's the whole loop. It gets better every week because it reasons over your full history, not just last week.

---

## Folder structure

```
linkedin-agency-ai/
├── app.py                 # The dashboard (run this)
├── ui_components.py       # Colorful, reusable dashboard rendering helpers
├── requirements.txt       # streamlit + plotly
├── .streamlit/config.toml # Light, colorful theme
├── .env.example           # Copy to .env and add your free key
├── START_WINDOWS.bat      # One-click start (Windows)
├── start_mac_linux.sh     # One-click start (Mac/Linux)
├── scheduler.py           # Optional Saturday reminder
├── agent/
│   ├── brain.py           # Talks to Groq / Gemini / Ollama (+ auto-fallback)
│   ├── prompts.py         # The "agency brain" — strategist + prompt-engineer instructions
│   ├── orchestrator.py    # strategy -> AI-driven weekly cadence/plan -> analysis -> full audit -> rebuild
│   └── images.py          # Free image generation (Pollinations, no key)
├── core/
│   ├── db.py              # Structured memory (SQLite, zero setup)
│   ├── memory.py          # Builds the full-project memory digest the agent reasons over
│   └── files.py           # Saves timestamped .md + .json plans
├── data/                  # Your database lives here
├── memory/                # Human-readable project memory snapshots (.json + .md)
└── output/                # Your generated plans + images land here
```

---

## Troubleshooting

- **"streamlit is not recognized"** → run `pip install -r requirements.txt` first.
- **"All providers failed"** → your `.env` key is empty/wrong, OR (for Ollama) you didn't run `ollama pull llama3.1:8b` / Ollama app isn't open.
- **Rate limit hit** → the app auto-falls back to Ollama if configured. Otherwise wait a few minutes; free tiers reset daily.
- **Plan looks thin** → try Gemini (`LLM_PROVIDER=gemini`) for higher quality, or increase posts in Tab 3.

---

## Cost

Everything above is free forever. Optional paid upgrades (never required) are listed
in the main guide: a cheap paid API tier for higher volume, a dedicated GPU for
faster local models, or cloud hosting so the dashboard runs 24/7.
