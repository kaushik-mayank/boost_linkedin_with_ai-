"""
ui_components.py — Shared, colorful rendering helpers for app.py.

Centralizes the "pretty" rendering used across tabs so raw dicts from the LLM
(strategy / weekly analysis / strategic audit) never get dumped to the screen
as raw JSON, and so the light/colorful theme is applied consistently.
"""

import streamlit as st

_FUNNEL_COLORS = {"reach": "#0984E3", "trust": "#6C5CE7", "convert": "#00B894"}
_PHASE_COLORS = {"launch": "#E17055", "growth": "#00B894", "steady": "#0984E3", "reset": "#D63031"}
_VERDICT_COLORS = {"continue": "#00B894", "tune": "#E1A100", "rebuild": "#D63031"}

_DAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def inject_theme():
    st.markdown("""
    <style>
    .block-container { padding-top: 2rem; }
    .agency-card {
        background: linear-gradient(135deg, #F5F3FF 0%, #FFFFFF 100%);
        border: 1px solid #E4DEFF;
        border-radius: 14px;
        padding: 1.1rem 1.3rem;
        margin-bottom: 0.9rem;
    }
    .agency-badge {
        display: inline-block;
        padding: 0.18rem 0.7rem;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 600;
        color: white;
        margin-right: 0.4rem;
        margin-bottom: 0.3rem;
    }
    .agency-pill {
        display: inline-block;
        padding: 0.15rem 0.6rem;
        border-radius: 999px;
        font-size: 0.75rem;
        background: #F0EEFF;
        color: #4B3FCE;
        margin-right: 0.3rem;
        margin-bottom: 0.3rem;
        border: 1px solid #D9D1FF;
    }
    .agency-section-title {
        font-weight: 700;
        font-size: 0.95rem;
        color: #4B3FCE;
        margin-top: 0.6rem;
        margin-bottom: 0.2rem;
    }
    .cadence-strip { display: flex; gap: 0.4rem; flex-wrap: wrap; margin: 0.4rem 0 0.8rem 0; }
    .cadence-day {
        flex: 1 1 auto;
        min-width: 78px;
        text-align: center;
        border-radius: 10px;
        padding: 0.5rem 0.3rem;
        background: #F5F3FF;
        border: 1px solid #E4DEFF;
    }
    .cadence-day .n { font-size: 1.3rem; font-weight: 700; color: #6C5CE7; }
    .cadence-day .d { font-size: 0.72rem; color: #6B7280; }
    </style>
    """, unsafe_allow_html=True)


def badge(text, color_map_key, color_map, prefix=""):
    color = color_map.get((color_map_key or "").lower(), "#636E72")
    label = f"{prefix}{(color_map_key or 'n/a').title()}"
    return f'<span class="agency-badge" style="background:{color}">{label}</span>'


def funnel_badge(job):
    return badge(job, job, _FUNNEL_COLORS)


def phase_badge(phase):
    return badge(phase, phase, _PHASE_COLORS, prefix="Phase: ")


def verdict_badge(verdict):
    return badge(verdict, verdict, _VERDICT_COLORS, prefix="Verdict: ")


def pill_list(items):
    return "".join(f'<span class="agency-pill">{i}</span>' for i in (items or []))


def render_strategy(strategy: dict):
    """Card-based strategy view — used in Tab1 (after create), Tab5 (current + audits)."""
    if not strategy:
        st.info("No strategy yet.")
        return
    phase = strategy.get("phase", "")
    st.markdown(
        f'<div class="agency-card">'
        f'{phase_badge(phase) if phase else ""}'
        f'<div class="agency-section-title">Positioning</div>{strategy.get("positioning","")}'
        f'<div class="agency-section-title">Audience Persona</div>{strategy.get("audience_persona","")}'
        f'<div class="agency-section-title">Content Pillars</div>{pill_list(strategy.get("content_pillars", []))}'
        f'<div class="agency-section-title">Voice</div>{strategy.get("voice","")}'
        f'<div class="agency-section-title">Funnel Focus</div>{strategy.get("funnel_focus","")}'
        f'<div class="agency-section-title">North Star Metric</div>{strategy.get("north_star_metric","")}'
        f'<div class="agency-section-title">KPI Targets</div>{strategy.get("kpi_targets","")}'
        f'</div>', unsafe_allow_html=True)


def render_cadence(cadence_plan: dict, reasoning: str = "", phase: str = ""):
    """Weekly cadence strip — shows the AI's own posting-volume decision per day."""
    if not cadence_plan:
        return
    ordered = sorted(cadence_plan.items(),
                     key=lambda kv: _DAY_ORDER.index(kv[0]) if kv[0] in _DAY_ORDER else 99)
    cells = "".join(
        f'<div class="cadence-day"><div class="n">{n}</div><div class="d">{d[:3]}</div></div>'
        for d, n in ordered)
    total = sum(cadence_plan.values())
    header = f"{phase_badge(phase) if phase else ''} <b>{total} posts this week</b> — the AI's cadence call"
    st.markdown(f'<div>{header}</div><div class="cadence-strip">{cells}</div>',
               unsafe_allow_html=True)
    if reasoning:
        st.caption(f"Why this cadence: {reasoning}")


def render_analysis(analysis: dict):
    """Per-week tactical review — Tab4 'Run AI review' output."""
    if not analysis:
        st.info("No analysis yet.")
        return
    c1, c2 = st.columns(2)
    with c1:
        st.markdown('<div class="agency-section-title">What worked</div>', unsafe_allow_html=True)
        for item in analysis.get("what_worked", []):
            st.markdown(f"- {item}")
    with c2:
        st.markdown('<div class="agency-section-title">What flopped</div>', unsafe_allow_html=True)
        for item in analysis.get("what_flopped", []):
            st.markdown(f"- {item}")
    if analysis.get("insights"):
        st.markdown('<div class="agency-section-title">Non-obvious insights</div>', unsafe_allow_html=True)
        for item in analysis["insights"]:
            st.markdown(f"- {item}")
    if analysis.get("next_week_directives"):
        st.markdown('<div class="agency-section-title">Directives for next week</div>', unsafe_allow_html=True)
        for item in analysis["next_week_directives"]:
            st.markdown(f"- {item}")
    if analysis.get("cadence_recommendation"):
        st.info(f"Cadence recommendation: {analysis['cadence_recommendation']}")
    tweak = analysis.get("strategy_tweaks", "")
    if tweak and "hold course" not in tweak.lower():
        st.warning(f"Suggested strategy shift: {tweak}")
    if analysis.get("confidence_note"):
        st.caption(analysis["confidence_note"])


def render_audit(audit: dict):
    """Full strategic-audit output — Tab5 'Run Strategic Audit'."""
    if not audit:
        st.info("No audit yet.")
        return
    verdict = audit.get("verdict", "")
    st.markdown(f'<div class="agency-card">{verdict_badge(verdict)}'
               f'<div class="agency-section-title">Reasoning</div>{audit.get("verdict_reasoning","")}'
               f'<div class="agency-section-title">Trend Read</div>{audit.get("trend_read","")}'
               f'</div>', unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    with c1:
        st.markdown('<div class="agency-section-title">Working across multiple weeks</div>',
                   unsafe_allow_html=True)
        for item in audit.get("cumulative_what_works", []):
            st.markdown(f"- {item}")
    with c2:
        st.markdown('<div class="agency-section-title">Consistently failing</div>', unsafe_allow_html=True)
        for item in audit.get("cumulative_what_fails", []):
            st.markdown(f"- {item}")
    if audit.get("recommended_actions"):
        st.markdown('<div class="agency-section-title">Recommended actions</div>', unsafe_allow_html=True)
        for item in audit["recommended_actions"]:
            st.markdown(f"- {item}")
