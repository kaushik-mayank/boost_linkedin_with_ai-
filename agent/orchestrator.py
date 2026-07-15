"""
orchestrator.py — Multi-step agent logic.

This is the "agency workflow". Each step is a separate LLM call so the
reasoning stays focused and reliable — deliberately simpler and more robust
than a heavy framework, and it runs on any free model.

  1. build_strategy()        -> the account's positioning & pillars (project start, or after a rebuild)
  2. plan_week()              -> decides its OWN cadence and writes next week's posts,
                                  guided by strategy + the full project memory (not just last week)
  3. analyze_last_week()      -> reviews one week's real numbers, decides what to change
  4. audit_strategy()         -> reviews the WHOLE project history, returns continue/tune/rebuild
  5. generate_rebuild_brief() -> (only if tune/rebuild) the LLM writes its own brief for the rebuild
  6. apply_rebuild()          -> runs build_strategy() using that LLM-generated brief

core/memory.py assembles the full-history digest that steps 2, 4, and 5 read.
"""

import json
from agent import brain, prompts
from core import db, memory

_MAX_POSTS_PER_DAY = 3
_MAX_POSTS_PER_WEEK = 15


def _pretty(obj):
    if not obj:
        return "(none yet)"
    if isinstance(obj, str):
        return obj
    return json.dumps(obj, indent=2, ensure_ascii=False)


# ---------- STEP 1: STRATEGY ----------
def build_strategy(niche, audience, goal, notes=""):
    user = prompts.STRATEGY_PROMPT.format(
        niche=niche, audience=audience, goal=goal, notes=notes or "(none)")
    return brain.think_json(prompts.AGENCY_SYSTEM, user, temperature=0.5)


# ---------- STEP 2: WEEKLY PLAN (AI decides its own cadence) ----------
def _validate_and_clamp(plan):
    """Safety net: a free-tier model can produce an inconsistent cadence_plan
    or too many/too few posts. Clamp to the hard limits and make cadence_plan
    reflect the ACTUAL posts returned, so the UI never shows numbers that
    don't match what's really in the plan."""
    posts = plan.get("posts")
    if not isinstance(posts, list):
        posts = []

    day_counts, clamped = {}, []
    for p in posts:
        if len(clamped) >= _MAX_POSTS_PER_WEEK:
            break
        day = (p.get("day") or "Unspecified").strip() or "Unspecified"
        day_counts[day] = day_counts.get(day, 0) + 1
        if day_counts[day] > _MAX_POSTS_PER_DAY:
            continue
        clamped.append(p)

    plan["posts"] = clamped
    actual_cadence = {}
    for p in clamped:
        day = (p.get("day") or "Unspecified").strip() or "Unspecified"
        actual_cadence[day] = actual_cadence.get(day, 0) + 1
    plan["cadence_plan"] = actual_cadence
    return plan


def plan_week(pid, strategy, last_stats=None, last_analysis=None, trends=""):
    memory_block = memory.load_project_memory_text(pid)
    user = prompts.WEEKLY_PLAN_PROMPT.format(
        strategy_block=_pretty(strategy),
        memory_block=memory_block,
        stats_block=_pretty(last_stats),
        analysis_block=_pretty(last_analysis),
        trends_block=trends or "(none provided)",
    )
    plan = brain.think_json(prompts.AGENCY_SYSTEM, user, temperature=0.7)
    return _validate_and_clamp(plan)


# ---------- STEP 3: PER-WEEK ANALYSIS ----------
def analyze_last_week(strategy, per_post_results, account_stats):
    user = prompts.ANALYSIS_PROMPT.format(
        strategy_block=_pretty(strategy),
        results_block=_pretty(per_post_results),
        stats_block=_pretty(account_stats),
    )
    return brain.think_json(prompts.AGENCY_SYSTEM, user, temperature=0.4)


# ---------- STEP 4: FULL STRATEGIC AUDIT (whole project history) ----------
def audit_strategy(pid):
    project = db.get_project(pid)
    strategy = json.loads(project["strategy_json"] or "{}")
    memory_block = memory.load_project_memory_text(pid)
    user = prompts.STRATEGIC_AUDIT_PROMPT.format(
        strategy_block=_pretty(strategy), memory_block=memory_block)
    audit = brain.think_json(prompts.AGENCY_SYSTEM, user, temperature=0.4)
    verdict = audit.get("verdict", "continue")
    review_id = db.save_strategy_review(pid, verdict, audit)
    audit["_review_id"] = review_id
    return audit


# ---------- STEP 5: LLM writes its own rebuild brief ----------
def generate_rebuild_brief(pid, audit):
    project = db.get_project(pid)
    memory_block = memory.load_project_memory_text(pid)
    user = prompts.REBUILD_BRIEF_GENERATOR_PROMPT.format(
        niche=project["niche"], audience=project["audience"], goal=project["goal"],
        memory_block=memory_block, audit_block=_pretty(audit))
    brief = brain.think_json(prompts.AGENCY_SYSTEM, user, temperature=0.5)
    review_id = audit.get("_review_id")
    if review_id:
        with_brief = db.get_strategy_review(review_id)
        if with_brief:
            db.save_strategy_review(pid, with_brief["verdict"],
                                    json.loads(with_brief["audit_json"]),
                                    generated_brief=json.dumps(brief))
    return brief


# ---------- STEP 6: apply the rebuild (only after user confirms) ----------
def apply_rebuild(pid, brief, review_id=None):
    project = db.get_project(pid)
    new_strategy = build_strategy(
        project["niche"], project["audience"],
        brief.get("updated_goal", project["goal"]),
        brief.get("rebuild_notes", ""),
    )
    db.update_strategy(pid, new_strategy)
    if review_id:
        db.mark_review_applied(review_id)
    return new_strategy


# ---------- Optional image prompt polishing ----------
def build_image_prompt(idea, voice="professional, clean"):
    if not idea or idea.strip().lower() in ("text-only", "none", ""):
        return ""
    user = prompts.IMAGE_PROMPT_BUILDER.format(idea=idea, voice=voice)
    try:
        return brain.think(prompts.AGENCY_SYSTEM, user, temperature=0.6)
    except Exception:
        return idea  # fall back to the raw idea if the call fails
