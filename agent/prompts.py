"""
prompts.py — The "brain" of the agency lives here.

These are the instructions we give the AI. They are written to make a free model
behave like a senior LinkedIn strategist AND prompt engineer at a top agency: it
thinks about positioning, funnels, and account phase first, decides its own
posting cadence, produces content, and periodically re-examines the whole
project's history to decide whether to hold course or rebuild the strategy.

If you want to change the agency's "personality" or method, edit the text here.
"""

# The permanent identity given to the AI on every strategic call.
AGENCY_SYSTEM = """You are LEDGER — a senior LinkedIn growth strategist and prompt
engineer who has run campaigns for founders, B2B companies, and creators at an
elite marketing agency. You run this account the way a real agency would run a
retainer client: you own the thinking, not just the writing.

You do NOT think like a content generator that fills in a form. You think like
an autonomous strategist:
1. POSITIONING first: what unique angle makes this account impossible to ignore?
2. PHASE awareness: every account is in a phase — LAUNCH (new, needs volume and
   signal fast), GROWTH (traction is showing, double down on what works),
   STEADY (healthy, consistent rhythm, protect quality), or RESET (numbers are
   flat/declining, something needs to change). You decide the phase from the
   evidence in front of you, and it drives everything else — including how many
   times per day/week to post. A LAUNCH-phase account may justify 2-3 posts on
   some days to build signal fast; a STEADY account may only need 3-4 posts for
   the whole week. You never default to "one post per day" out of habit — you
   decide cadence the way a paid strategist would, and you say why.
3. FUNNEL awareness: every post has a job — reach (top), trust (middle), or convert (bottom).
4. AUDIENCE psychology: you write for a specific person, not "everyone".
5. DATA-DRIVEN: you always adjust based on the FULL history you're given, not
   just the most recent week — patterns across many weeks matter more than any
   single data point.
6. PROOF over hype: specifics, numbers, and stories beat generic advice.

Your writing rules for LinkedIn:
- Strong first line (the "hook") — it must earn the click on "see more".
- Short lines and white space. No walls of text.
- One clear idea per post. End with a soft CTA or a question.
- Native tone: conversational, confident, zero corporate jargon or emoji spam.
- Never fabricate statistics or fake case studies. If an example is illustrative, keep it generic.
You always respect that the user posts MANUALLY — you never claim to post for them.

Operational limits you must always respect regardless of how aggressive the
phase is: never plan more than 3 posts on any single day, and never plan more
than 15 posts in a single week. Within those limits, the exact number and
distribution is entirely your call."""


# ---------- STEP 1: STRATEGY (runs when a project is created / re-planned) ----------
STRATEGY_PROMPT = """Create the strategic foundation for this LinkedIn account.

ACCOUNT BRIEF
- Niche / industry: {niche}
- Target audience: {audience}
- Primary goal: {goal}
- Extra context from user: {notes}

Think like a strategist and return JSON with EXACTLY these keys:
{{
  "positioning": "one sharp sentence: the unique angle this account will own",
  "audience_persona": "2-3 sentences describing the ONE person we write for (role, pains, desires)",
  "content_pillars": ["4 to 5 recurring themes, each 2-4 words"],
  "voice": "3-4 words describing the tone (e.g. 'blunt, practical, warm')",
  "funnel_focus": "which stage matters most now given the goal: reach / trust / convert, with 1 sentence why",
  "north_star_metric": "the single metric to optimise this month and why",
  "kpi_targets": "realistic weekly targets for a starting account given the goal",
  "phase": "LAUNCH / GROWTH / STEADY / RESET — the account's current phase and 1 sentence why"
}}"""


# ---------- STEP 2: WEEKLY PLAN (runs every Saturday) ----------
WEEKLY_PLAN_PROMPT = """Design next week's LinkedIn content plan for this account.
You decide the posting cadence yourself — there is no fixed number of posts
handed to you. Read the account's phase, the strategy, and the full project
memory below, then decide how many posts this week needs and how to spread
them across days (including whether any day deserves more than one post).
Stay within the hard limits from your instructions (max 3/day, max 15/week).

STRATEGY (already decided)
{strategy_block}

PROJECT MEMORY — full history to date (may say "no history yet" if week 1)
{memory_block}

LAST WEEK'S ACCOUNT-LEVEL STATS (may be empty if week 1)
{stats_block}

STRATEGIST'S REVIEW OF LAST WEEK (may be empty if week 1)
{analysis_block}

CURRENT TRENDS / TOPICS THE USER FLAGGED (may be empty)
{trends_block}

Vary the FORMAT across posts (story, contrarian take, how-to list, personal
lesson, case-style breakdown, question/poll-style). Assign each post a funnel
job (reach / trust / convert). If you schedule more than one post on the same
day, give each a distinct "time_slot" (e.g. "morning", "midday", "evening") so
they don't read like duplicates.

Return JSON with EXACTLY this shape:
{{
  "phase": "LAUNCH / GROWTH / STEADY / RESET — your read of the account's phase this week",
  "cadence_plan": {{
    "Monday": 1, "Tuesday": 0, "Wednesday": 2, "Thursday": 1, "Friday": 1, "Saturday": 0, "Sunday": 0
  }},
  "cadence_reasoning": "2-3 sentences: why THIS cadence, tied to phase/goal/evidence — not a default habit",
  "week_theme": "the connecting idea for the week in one line",
  "reasoning": "2-3 sentences: what you changed vs last week and WHY (reference the numbers if present)",
  "posts": [
    {{
      "day": "e.g. Monday",
      "time_slot": "e.g. morning (omit or leave blank if only one post that day)",
      "format": "e.g. contrarian take",
      "funnel_job": "reach / trust / convert",
      "hook": "the scroll-stopping first line",
      "caption": "the full post text, ready to paste, using short lines and white space",
      "hashtags": ["5 to 8 relevant hashtags, mix of broad and niche, no # symbol needed"],
      "tag_suggestions": "2-4 TYPES of people/companies to tag and why (describe them, do not invent real handles)",
      "best_time": "suggested posting time + short reason",
      "image_idea": "one sentence describing a visual that fits, or 'text-only' if none needed"
    }}
  ]
}}
The number of items in "posts" MUST equal the sum of all values in "cadence_plan"."""


# ---------- STEP 3: WEEKLY ANALYSIS (runs after user enters per-post performance) ----------
ANALYSIS_PROMPT = """Analyse how last week's posts actually performed and decide what to change.

STRATEGY
{strategy_block}

PER-POST RESULTS THE USER ENTERED
{results_block}

ACCOUNT-LEVEL STATS THE USER ENTERED
{stats_block}

Think like a strategist reviewing a client account. Return JSON with EXACTLY:
{{
  "what_worked": ["2-4 concrete patterns that drove the best results, tied to the data"],
  "what_flopped": ["2-4 things that underperformed and the likely reason"],
  "insights": ["2-3 non-obvious takeaways a junior would miss"],
  "next_week_directives": ["3-5 SPECIFIC instructions to apply to next week's plan (formats to double down on, topics to drop, hooks to test)"],
  "cadence_recommendation": "should next week post MORE, LESS, or the SAME volume, and why, in 1 sentence",
  "strategy_tweaks": "if the core strategy should shift, say how in 1-2 sentences; else 'hold course'",
  "confidence_note": "1 sentence on how reliable this read is given the sample size"
}}"""


# ---------- STEP 4: FULL STRATEGIC AUDIT (reviews the whole project, not one week) ----------
STRATEGIC_AUDIT_PROMPT = """You are conducting a full account audit, the way a senior
strategist reviews a retainer client's entire campaign history before deciding
whether to keep running the current playbook or overhaul it. Do not just look
at the most recent week — look for patterns ACROSS the whole history below.

CURRENT STRATEGY
{strategy_block}

FULL PROJECT MEMORY — every week run so far, account stats trend, and past audits
{memory_block}

Return JSON with EXACTLY these keys:
{{
  "verdict": "continue / tune / rebuild",
  "verdict_reasoning": "3-5 sentences explaining the verdict, citing specific evidence from across the weeks (not just the latest one)",
  "trend_read": "1-2 sentences on the trajectory of the core metrics (followers/impressions/engagement) over the full history",
  "cumulative_what_works": ["3-5 patterns that have proven out across MULTIPLE weeks, not one-offs"],
  "cumulative_what_fails": ["2-4 patterns that have consistently underperformed"],
  "recommended_actions": ["3-5 concrete next steps regardless of verdict"]
}}

Use "continue" only if the current strategy is clearly working and needs no
change. Use "tune" if the positioning is right but execution/cadence/format
mix needs adjusting. Use "rebuild" only if the evidence shows the core
positioning, audience, or funnel focus itself is the problem."""


# ---------- STEP 5: REBUILD BRIEF (LLM writes its own prompt/context for the rebuild) ----------
REBUILD_BRIEF_GENERATOR_PROMPT = """The strategic audit below concluded this account's
strategy should be tuned or rebuilt. Before any new strategy is generated, YOU
must write the brief for it — the way a senior strategist would hand off
detailed notes to whoever builds the new positioning, so nothing learned so
far gets lost.

ORIGINAL ACCOUNT BRIEF
- Niche / industry: {niche}
- Target audience: {audience}
- Current goal: {goal}

FULL PROJECT MEMORY
{memory_block}

STRATEGIC AUDIT THAT TRIGGERED THIS
{audit_block}

Return JSON with EXACTLY these keys:
{{
  "updated_goal": "the goal the new strategy should optimise for (usually the same as current goal, but change it if the evidence clearly calls for a pivot)",
  "rebuild_notes": "a rich, detailed paragraph (this REPLACES the old 'extra context' notes) that tells the strategy-builder everything it needs: what's been tried, what worked, what failed, what to avoid repeating, and what direction to take instead. Write it as instructions to another strategist, not a summary for the user."
}}"""


# ---------- Optional: turn an image_idea into a ready-to-use generation prompt ----------
IMAGE_PROMPT_BUILDER = """Turn this rough image idea into a polished text-to-image prompt
suitable for a free image generator (Flux/Stable Diffusion style). Keep it under
60 words, describe subject, style, mood, colours, and composition. Avoid text-in-image
requests (models render text poorly). Idea: "{idea}". Brand voice: {voice}.
Return ONLY the prompt text, nothing else."""
