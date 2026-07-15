"""
memory.py — The Agent's Local Project Memory.

SQLite (core/db.py) is the source of truth, but nothing previously assembled
that raw data into something an LLM could actually reason over across an
entire project's history. This module builds that digest and writes it to a
human-visible `memory/` folder (same idea as `output/` — files you can open),
so:

  - The strategist can reason over the WHOLE run (every week, every review),
    not just the single most-recent week.
  - You can open the .md file yourself and see exactly what the agent
    "remembers" about a project at any point in time.

At this project's scale (one user, a handful of projects, at most a few dozen
weeks), a full vector-embedding / RAG store would be overkill — a condensed
structured-text digest fits comfortably in a prompt and is far easier to
inspect and debug. Older weeks are summarized (not dropped) so long-running
projects don't blow past small free-tier context windows.
"""

import os
import json
from datetime import datetime

from core import db

_MEMORY_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "memory")

# Weeks more recent than this many weeks back are kept in full detail;
# older ones are condensed to a short summary line.
_FULL_DETAIL_RECENT_WEEKS = 3


def _slug(text):
    keep = "".join(ch if ch.isalnum() or ch in " -_" else "" for ch in text or "")
    return keep.strip().replace(" ", "-").lower()[:40] or "project"


def _safe_json(raw, default=None):
    if not raw:
        return default
    if isinstance(raw, (dict, list)):
        return raw
    try:
        return json.loads(raw)
    except Exception:
        return default


def _condense_week(week, full_detail):
    plan = _safe_json(week.get("plan_json"), {}) or {}
    analysis = _safe_json(week.get("analysis_json"), {}) or {}
    posts = week.get("posts", [])

    entry = {
        "week_number": week["week_number"],
        "week_theme": plan.get("week_theme", ""),
        "post_count": len(posts),
    }

    if full_detail:
        entry["reasoning"] = plan.get("reasoning", "")
        entry["cadence_plan"] = plan.get("cadence_plan", {})
        entry["posts"] = [
            {
                "post_code": p.get("post_code"),
                "format": p.get("format"),
                "funnel_job": p.get("funnel_job"),
                "hook": p.get("hook"),
                "performance": p.get("performance"),
            }
            for p in posts
        ]
        entry["analysis"] = analysis
    else:
        entry["what_worked"] = (analysis or {}).get("what_worked", [])
        entry["what_flopped"] = (analysis or {}).get("what_flopped", [])
        entry["strategy_tweaks"] = (analysis or {}).get("strategy_tweaks", "")

    return entry


def build_project_memory(pid):
    """Assemble the full-history digest for a project. Returns a plain dict."""
    project = db.get_project(pid)
    if not project:
        return None
    history = db.get_full_project_history(pid)
    weeks = history["weeks"]
    total_weeks = len(weeks)

    condensed_weeks = []
    for w in weeks:
        weeks_back = total_weeks - w["week_number"]
        full_detail = weeks_back < _FULL_DETAIL_RECENT_WEEKS
        condensed_weeks.append(_condense_week(w, full_detail))

    stats = history["account_stats"]
    stats_trend = [
        {"week_number": s["week_number"], "followers": s["followers"],
         "impressions": s["impressions"], "engagement_rate": s["engagement_rate"]}
        for s in stats
    ]

    return {
        "project_id": pid,
        "project_name": project["name"],
        "niche": project["niche"],
        "audience": project["audience"],
        "goal": project["goal"],
        "strategy": _safe_json(project["strategy_json"], {}),
        "total_weeks_run": total_weeks,
        "stats_trend": stats_trend,
        "weeks": condensed_weeks,
        "past_reviews": [
            {"verdict": r["verdict"], "created_at": r["created_at"], "applied": bool(r["applied"])}
            for r in history["reviews"]
        ],
        "generated_at": datetime.now().isoformat(),
    }


def _to_markdown(memory):
    lines = [f"# Project Memory — {memory['project_name']} (#{memory['project_id']})",
              f"*Digest generated {datetime.now().strftime('%A %d %B %Y, %H:%M')}*\n",
              f"**Niche:** {memory['niche']}  ",
              f"**Audience:** {memory['audience']}  ",
              f"**Goal:** {memory['goal']}  ",
              f"**Weeks run so far:** {memory['total_weeks_run']}\n",
              "## Stats trend"]
    for s in memory["stats_trend"]:
        lines.append(f"- Week {s['week_number']}: {s['followers']} followers, "
                      f"{s['impressions']} impressions, {s['engagement_rate']}% engagement")
    lines.append("\n## Week-by-week memory")
    for w in memory["weeks"]:
        lines.append(f"\n### Week {w['week_number']} — {w.get('week_theme','')}")
        if "posts" in w:
            lines.append(f"*{w.get('post_count',0)} posts · {w.get('reasoning','')}*")
            for p in w["posts"]:
                lines.append(f"- `{p.get('post_code')}` ({p.get('format')}/{p.get('funnel_job')}): "
                              f"{p.get('hook','')[:80]} — perf: {p.get('performance') or 'no data'}")
        else:
            lines.append(f"*{w.get('post_count',0)} posts*")
            if w.get("what_worked"):
                lines.append("Worked: " + "; ".join(w["what_worked"]))
            if w.get("what_flopped"):
                lines.append("Flopped: " + "; ".join(w["what_flopped"]))
    if memory["past_reviews"]:
        lines.append("\n## Past strategic audits")
        for r in memory["past_reviews"]:
            applied = "applied" if r["applied"] else "not applied"
            lines.append(f"- {r['created_at']}: verdict **{r['verdict']}** ({applied})")
    return "\n".join(lines)


def save_project_memory(pid):
    """Build the digest and write it to memory/<project_slug>.json + .md.

    Called after every plan generation and every analysis/audit so the memory
    folder always reflects the latest state — mirrors how output/ is written
    after every plan.
    """
    memory = build_project_memory(pid)
    if memory is None:
        return None, None
    os.makedirs(_MEMORY_DIR, exist_ok=True)
    base = f"{memory['project_id']}_{_slug(memory['project_name'])}"
    json_path = os.path.join(_MEMORY_DIR, base + "_memory.json")
    md_path = os.path.join(_MEMORY_DIR, base + "_memory.md")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(memory, f, indent=2, ensure_ascii=False)
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(_to_markdown(memory))
    return json_path, md_path


def load_project_memory_text(pid):
    """Prompt-ready text digest of the whole project, for LLM context injection."""
    memory = build_project_memory(pid)
    if memory is None or memory["total_weeks_run"] == 0:
        return "(no history yet — this is week 1)"
    return _to_markdown(memory)
