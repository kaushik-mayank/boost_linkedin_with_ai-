"""
files.py — The File Output System.

Every weekly plan is saved to the /output folder as:
  1. A human-friendly Markdown file you can read/copy/paste when posting.
  2. A machine JSON file (backup / re-import).

Filenames include a timestamp so nothing is ever overwritten, exactly as required
(the user posts manually — this tool never touches LinkedIn).
"""

import os
import json
from datetime import datetime

_OUTPUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "output")


def _slug(text):
    keep = "".join(ch if ch.isalnum() or ch in " -_" else "" for ch in text)
    return keep.strip().replace(" ", "-").lower()[:40] or "project"


def save_weekly_plan(project_name, week_number, plan, posts):
    os.makedirs(_OUTPUT_DIR, exist_ok=True)
    ts = datetime.now().strftime("%Y-%m-%d_%H%M")
    base = f"{_slug(project_name)}_week-{week_number}_{ts}"
    md_path = os.path.join(_OUTPUT_DIR, base + ".md")
    json_path = os.path.join(_OUTPUT_DIR, base + ".json")

    lines = []
    lines.append(f"# {project_name} — Week {week_number} Content Plan")
    lines.append(f"*Generated {datetime.now().strftime('%A %d %B %Y, %H:%M')}*\n")
    lines.append(f"**Week theme:** {plan.get('week_theme','')}\n")
    lines.append(f"**Strategist's reasoning:** {plan.get('reasoning','')}\n")
    lines.append("---\n")

    for p in posts:
        tags = p.get("hashtags", [])
        if isinstance(tags, str):
            try:
                tags = json.loads(tags)
            except Exception:
                tags = [tags]
        hashtag_str = " ".join("#" + t.lstrip("#") for t in tags)

        lines.append(f"## `{p.get('post_code','')}` — {p.get('day','')} · {p.get('format','')}")
        lines.append(f"*Funnel job: {p.get('funnel_job','')} · Best time: {p.get('best_time','')}*\n")
        lines.append(f"**Hook:** {p.get('hook','')}\n")
        lines.append("**Caption (paste this):**\n")
        lines.append("```")
        lines.append(p.get("caption", ""))
        lines.append("")
        lines.append(hashtag_str)
        lines.append("```\n")
        lines.append(f"**Tag suggestions:** {p.get('tag_suggestions','')}\n")
        lines.append(f"**Image idea:** {p.get('image_idea','')}")
        if p.get("image_prompt"):
            lines.append(f"\n**Image generation prompt:** {p.get('image_prompt')}")
        lines.append("\n---\n")

    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump({"project": project_name, "week": week_number,
                   "plan": plan, "posts": posts}, f, indent=2, ensure_ascii=False)

    return md_path, json_path
