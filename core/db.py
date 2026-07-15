"""
db.py — The Memory System.

Uses SQLite, which is built into Python. No install, no server, no setup.
Everything is stored in one file: data/agency.db

Tables:
  projects         — one row per LinkedIn account/project (with its strategy JSON)
  weeks            — one row per weekly plan generated
  posts            — one row per post (each has a unique human-readable Post ID)
  performance      — the numbers the user types in per post next week
  account_stats    — weekly account-level numbers (followers, impressions, etc.)
  strategy_reviews — one row per full strategic audit (continue/tune/rebuild verdicts + history)
"""

import os
import json
import sqlite3
from datetime import datetime

_DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "agency.db")


def _conn():
    conn = sqlite3.connect(_DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _add_column_if_missing(c, table, column, coltype):
    cols = [r["name"] for r in c.execute(f"PRAGMA table_info({table})")]
    if column not in cols:
        c.execute(f"ALTER TABLE {table} ADD COLUMN {column} {coltype}")


def init_db():
    with _conn() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            niche TEXT, audience TEXT, goal TEXT, notes TEXT,
            strategy_json TEXT,
            created_at TEXT
        );
        CREATE TABLE IF NOT EXISTS weeks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER,
            week_number INTEGER,
            plan_json TEXT,
            analysis_json TEXT,
            created_at TEXT
        );
        CREATE TABLE IF NOT EXISTS posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER,
            week_id INTEGER,
            post_code TEXT,
            day TEXT, format TEXT, funnel_job TEXT,
            hook TEXT, caption TEXT,
            hashtags TEXT, tag_suggestions TEXT,
            best_time TEXT, image_idea TEXT, image_prompt TEXT
        );
        CREATE TABLE IF NOT EXISTS performance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            post_code TEXT,
            impressions INTEGER, likes INTEGER, comments INTEGER,
            shares INTEGER, clicks INTEGER, notes TEXT,
            created_at TEXT
        );
        CREATE TABLE IF NOT EXISTS account_stats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER,
            week_number INTEGER,
            followers INTEGER, impressions INTEGER,
            engagement_rate REAL, profile_views INTEGER,
            search_appearances INTEGER, notes TEXT,
            created_at TEXT
        );
        CREATE TABLE IF NOT EXISTS strategy_reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER,
            verdict TEXT,
            audit_json TEXT,
            generated_brief TEXT,
            applied INTEGER DEFAULT 0,
            created_at TEXT
        );
        """)
        # Additive columns for existing installs (safe to re-run every startup).
        _add_column_if_missing(c, "posts", "time_slot", "TEXT")
        _add_column_if_missing(c, "posts", "sequence_in_day", "INTEGER")
        _add_column_if_missing(c, "weeks", "cadence_json", "TEXT")


# ---------------- Projects ----------------
def create_project(name, niche, audience, goal, notes, strategy):
    with _conn() as c:
        cur = c.execute(
            "INSERT INTO projects (name,niche,audience,goal,notes,strategy_json,created_at) "
            "VALUES (?,?,?,?,?,?,?)",
            (name, niche, audience, goal, notes, json.dumps(strategy), datetime.now().isoformat()),
        )
        return cur.lastrowid


def list_projects():
    with _conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM projects ORDER BY id DESC")]


def get_project(pid):
    with _conn() as c:
        row = c.execute("SELECT * FROM projects WHERE id=?", (pid,)).fetchone()
        return dict(row) if row else None


def update_strategy(pid, strategy):
    with _conn() as c:
        c.execute("UPDATE projects SET strategy_json=? WHERE id=?", (json.dumps(strategy), pid))


# ---------------- Weeks & Posts ----------------
def next_week_number(pid):
    with _conn() as c:
        row = c.execute("SELECT MAX(week_number) AS m FROM weeks WHERE project_id=?", (pid,)).fetchone()
        return (row["m"] or 0) + 1


def save_week(pid, week_number, plan, posts):
    """Saves the plan and every post. Generates unique post codes like P3-W2-01.

    Posts are grouped by their `day` field to derive `sequence_in_day`, so a
    week with multiple posts on the same day (an aggressive cadence) still
    sorts/displays correctly.
    """
    with _conn() as c:
        cur = c.execute(
            "INSERT INTO weeks (project_id,week_number,plan_json,cadence_json,created_at) "
            "VALUES (?,?,?,?,?)",
            (pid, week_number, json.dumps(plan), json.dumps(plan.get("cadence_plan", {})),
             datetime.now().isoformat()),
        )
        week_id = cur.lastrowid
        codes = []
        day_counts = {}
        for i, p in enumerate(posts, start=1):
            code = f"P{pid}-W{week_number}-{i:02d}"
            codes.append(code)
            day = p.get("day") or ""
            day_counts[day] = day_counts.get(day, 0) + 1
            c.execute(
                "INSERT INTO posts (project_id,week_id,post_code,day,format,funnel_job,hook,"
                "caption,hashtags,tag_suggestions,best_time,image_idea,image_prompt,"
                "time_slot,sequence_in_day) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (pid, week_id, code, p.get("day"), p.get("format"), p.get("funnel_job"),
                 p.get("hook"), p.get("caption"), json.dumps(p.get("hashtags", [])),
                 p.get("tag_suggestions"), p.get("best_time"), p.get("image_idea"),
                 p.get("image_prompt", ""), p.get("time_slot", ""), day_counts[day]),
            )
        return week_id, codes


def list_weeks(pid):
    with _conn() as c:
        return [dict(r) for r in c.execute(
            "SELECT * FROM weeks WHERE project_id=? ORDER BY week_number DESC", (pid,))]


def get_posts_for_week(week_id):
    with _conn() as c:
        return [dict(r) for r in c.execute(
            "SELECT * FROM posts WHERE week_id=? ORDER BY id", (week_id,))]


def latest_week(pid):
    weeks = list_weeks(pid)
    return weeks[0] if weeks else None


def save_analysis(week_id, analysis):
    with _conn() as c:
        c.execute("UPDATE weeks SET analysis_json=? WHERE id=?", (json.dumps(analysis), week_id))


# ---------------- Performance & Stats ----------------
def save_performance(post_code, impressions, likes, comments, shares, clicks, notes):
    with _conn() as c:
        c.execute(
            "INSERT INTO performance (post_code,impressions,likes,comments,shares,clicks,notes,created_at) "
            "VALUES (?,?,?,?,?,?,?,?)",
            (post_code, impressions, likes, comments, shares, clicks, notes, datetime.now().isoformat()),
        )


def get_performance(post_code):
    with _conn() as c:
        row = c.execute(
            "SELECT * FROM performance WHERE post_code=? ORDER BY id DESC LIMIT 1", (post_code,)
        ).fetchone()
        return dict(row) if row else None


def save_account_stats(pid, week_number, followers, impressions, engagement_rate,
                       profile_views, search_appearances, notes):
    with _conn() as c:
        c.execute(
            "INSERT INTO account_stats (project_id,week_number,followers,impressions,"
            "engagement_rate,profile_views,search_appearances,notes,created_at) "
            "VALUES (?,?,?,?,?,?,?,?,?)",
            (pid, week_number, followers, impressions, engagement_rate,
             profile_views, search_appearances, notes, datetime.now().isoformat()),
        )


def get_account_stats_history(pid):
    with _conn() as c:
        return [dict(r) for r in c.execute(
            "SELECT * FROM account_stats WHERE project_id=? ORDER BY week_number", (pid,))]


# ---------------- Strategy Reviews (full-history audits) ----------------
def save_strategy_review(pid, verdict, audit, generated_brief=""):
    with _conn() as c:
        cur = c.execute(
            "INSERT INTO strategy_reviews (project_id,verdict,audit_json,generated_brief,"
            "applied,created_at) VALUES (?,?,?,?,0,?)",
            (pid, verdict, json.dumps(audit), generated_brief, datetime.now().isoformat()),
        )
        return cur.lastrowid


def mark_review_applied(review_id):
    with _conn() as c:
        c.execute("UPDATE strategy_reviews SET applied=1 WHERE id=?", (review_id,))


def list_strategy_reviews(pid):
    with _conn() as c:
        return [dict(r) for r in c.execute(
            "SELECT * FROM strategy_reviews WHERE project_id=? ORDER BY id DESC", (pid,))]


def get_strategy_review(review_id):
    with _conn() as c:
        row = c.execute("SELECT * FROM strategy_reviews WHERE id=?", (review_id,)).fetchone()
        return dict(row) if row else None


# ---------------- Full project history (feeds memory / audits) ----------------
def get_full_project_history(pid):
    """Everything ever generated/entered for a project, oldest week first.

    Used to build the local 'project memory' digest (core/memory.py) and the
    full strategic audit — never partial, so the agent reasons over the whole
    run instead of just the most recent week.
    """
    weeks = sorted(list_weeks(pid), key=lambda w: w["week_number"])
    out = []
    for w in weeks:
        posts = get_posts_for_week(w["id"])
        for p in posts:
            p["performance"] = get_performance(p["post_code"])
        out.append({
            "week_number": w["week_number"],
            "plan_json": w["plan_json"],
            "analysis_json": w["analysis_json"],
            "cadence_json": w.get("cadence_json"),
            "posts": posts,
        })
    return {
        "weeks": out,
        "account_stats": get_account_stats_history(pid),
        "reviews": list_strategy_reviews(pid),
    }
