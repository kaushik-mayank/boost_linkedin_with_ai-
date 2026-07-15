"""
app.py — The Dashboard (run this file).

Start it with:   streamlit run app.py
Then it opens in your browser automatically.

Five tabs:
  1. Projects       — create a new LinkedIn account/project (sets the strategy)
  2. Weekly Stats   — type in last week's account numbers by hand
  3. Generate Plan  — the AI decides its own cadence and writes next week's posts
  4. Track & Improve— enter how each post did; AI reviews this week's results
  5. Strategy       — current strategy + full-history Strategic Audit (continue/tune/rebuild)
"""

import json
import streamlit as st
import plotly.graph_objects as go

from core import db, files, memory
from agent import orchestrator, brain, images
import ui_components as ui

st.set_page_config(page_title="LinkedIn Agency AI", page_icon="in", layout="wide")
db.init_db()
ui.inject_theme()


# ---------- helpers ----------
def _load_json(field):
    if not field:
        return {}
    try:
        return json.loads(field)
    except Exception:
        return {}


def _project_picker(key):
    projects = db.list_projects()
    if not projects:
        st.info("No projects yet. Create one in the **Projects** tab first.")
        return None
    labels = {f"{p['name']} (#{p['id']})": p["id"] for p in projects}
    choice = st.selectbox("Choose project", list(labels.keys()), key=key)
    return db.get_project(labels[choice])


def _trend_chart(hist):
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=[h["week_number"] for h in hist], y=[h["followers"] for h in hist],
                             mode="lines+markers", name="Followers",
                             line=dict(color="#6C5CE7", width=3)))
    fig.add_trace(go.Scatter(x=[h["week_number"] for h in hist], y=[h["impressions"] for h in hist],
                             mode="lines+markers", name="Impressions",
                             line=dict(color="#00B894", width=3), yaxis="y2"))
    fig.update_layout(
        template="plotly_white", height=340, margin=dict(l=10, r=10, t=30, b=10),
        xaxis_title="Week",
        yaxis=dict(title="Followers", color="#6C5CE7"),
        yaxis2=dict(title="Impressions", overlaying="y", side="right", color="#00B894"),
        legend=dict(orientation="h", y=1.15),
    )
    return fig


# ---------- sidebar ----------
primary, fallback = brain.active_provider_info()
st.sidebar.title("LinkedIn Agency AI")
st.sidebar.caption("A free, local, agency-grade LinkedIn strategist.")
st.sidebar.markdown(f"**AI in use:** {primary}")
st.sidebar.markdown(f"**Backup AI:** {fallback}")
st.sidebar.divider()
st.sidebar.markdown(
    "Weekly rhythm:\n\n"
    "1. **Saturday** → Generate Plan (AI decides cadence)\n"
    "2. Post manually during the week\n"
    "3. **Next Saturday** → enter stats + results\n"
    "4. AI reviews → next plan adapts automatically\n"
    "5. Every so often → run a **Strategic Audit** in the Strategy tab\n"
)
st.sidebar.info("This tool NEVER connects to LinkedIn. You post manually. "
                "Plans are saved to `output/`, project memory to `memory/`.")

tab1, tab2, tab3, tab4, tab5 = st.tabs(
    ["1. Projects", "2. Weekly Stats", "3. Generate Plan", "4. Track & Improve", "5. Strategy"]
)


# ============ TAB 1: PROJECTS ============
with tab1:
    st.header("Create a Project")
    st.caption("Tell the strategist who this account is for. It builds a strategy once, then reuses it.")

    with st.form("new_project"):
        name = st.text_input("Project name", placeholder="e.g. Jane's Founder Brand")
        niche = st.text_input("Niche / industry", placeholder="e.g. B2B SaaS for HR teams")
        audience = st.text_area("Target audience / community",
                                placeholder="e.g. Heads of People at 50-500 person startups")
        goal = st.selectbox("Primary goal",
                            ["Grow followers", "Build authority", "Generate leads",
                             "Drive newsletter signups", "Land clients"])
        notes = st.text_area("Anything else? (optional)",
                             placeholder="tone preferences, topics to avoid, current follower count...")
        submitted = st.form_submit_button("Create project + build strategy")

    if submitted:
        if not (name and niche and audience):
            st.error("Please fill in name, niche, and audience.")
        else:
            with st.spinner("Strategist is building your positioning..."):
                try:
                    strategy = orchestrator.build_strategy(niche, audience, goal, notes)
                    pid = db.create_project(name, niche, audience, goal, notes, strategy)
                    memory.save_project_memory(pid)
                    st.success(f"Project created (#{pid}). See the **Strategy** tab.")
                    ui.render_strategy(strategy)
                except Exception as e:
                    st.error(f"Could not build strategy: {e}")

    st.divider()
    st.subheader("Existing projects")
    for p in db.list_projects():
        st.markdown(
            f'<div class="agency-card"><b>{p["name"]}</b> (#{p["id"]}) — {p["niche"]} '
            f'<span class="agency-pill">{p["goal"]}</span></div>', unsafe_allow_html=True)


# ============ TAB 2: WEEKLY STATS ============
with tab2:
    st.header("Enter Last Week's Account Stats")
    st.caption("Do this every Saturday before generating a new plan. Numbers come from your "
               "LinkedIn analytics page — type them in by hand.")
    proj = _project_picker("stats_proj")
    if proj:
        wk = db.next_week_number(proj["id"]) - 1
        wk = max(wk, 1)
        with st.form("stats_form"):
            c1, c2, c3 = st.columns(3)
            with c1:
                followers = st.number_input("Followers", min_value=0, step=1)
                profile_views = st.number_input("Profile views", min_value=0, step=1)
            with c2:
                impressions = st.number_input("Impressions", min_value=0, step=1)
                search_appearances = st.number_input("Search appearances", min_value=0, step=1)
            with c3:
                engagement_rate = st.number_input("Engagement rate (%)", min_value=0.0, step=0.1)
            week_number = st.number_input("Which week number is this?", min_value=1, value=wk, step=1)
            snotes = st.text_area("Notes (optional)")
            saved = st.form_submit_button("Save stats")
        if saved:
            db.save_account_stats(proj["id"], int(week_number), int(followers), int(impressions),
                                  float(engagement_rate), int(profile_views),
                                  int(search_appearances), snotes)
            memory.save_project_memory(proj["id"])
            st.success(f"Saved week {int(week_number)} stats.")

        hist = db.get_account_stats_history(proj["id"])
        if hist:
            st.subheader("Trend so far")
            st.plotly_chart(_trend_chart(hist), width="stretch")


# ============ TAB 3: GENERATE PLAN ============
with tab3:
    st.header("Generate This Week's Plan")
    st.caption("The strategist reads your full project memory and decides cadence itself — "
               "no manual post-count slider. It thinks like an agency planning a client's week.")
    proj = _project_picker("plan_proj")
    if proj:
        strategy = _load_json(proj["strategy_json"])
        trends = st.text_area("Trends or topics to weave in this week (optional)",
                              placeholder="e.g. everyone's talking about AI layoffs; a big industry report dropped")
        make_images = st.checkbox("Also generate image prompts for each post", value=True)
        download_imgs = st.checkbox("Download actual images (free, slower)", value=False)

        if st.button("Generate weekly plan", type="primary"):
            last = db.latest_week(proj["id"])
            last_stats = db.get_account_stats_history(proj["id"])
            last_stats = last_stats[-1] if last_stats else None
            last_analysis = _load_json(last["analysis_json"]) if last and last["analysis_json"] else None

            with st.spinner("Strategist is deciding cadence and planning the week..."):
                try:
                    plan = orchestrator.plan_week(proj["id"], strategy, last_stats, last_analysis, trends)
                    posts = plan.get("posts", [])
                    if make_images:
                        voice = strategy.get("voice", "professional, clean")
                        for p in posts:
                            p["image_prompt"] = orchestrator.build_image_prompt(
                                p.get("image_idea", ""), voice)
                    week_number = db.next_week_number(proj["id"])
                    week_id, codes = db.save_week(proj["id"], week_number, plan, posts)
                    for code, p in zip(codes, posts):
                        p["post_code"] = code
                    md_path, json_path = files.save_weekly_plan(proj["name"], week_number, plan, posts)
                    memory.save_project_memory(proj["id"])

                    st.success(f"Week {week_number} plan ready. Saved to output/ folder.")
                    ui.render_cadence(plan.get("cadence_plan", {}), plan.get("cadence_reasoning", ""),
                                      plan.get("phase", ""))
                    st.write(f"**Week theme:** {plan.get('week_theme','')}")
                    st.info(f"**Why this plan:** {plan.get('reasoning','')}")

                    for p in posts:
                        slot = f" · {p['time_slot']}" if p.get("time_slot") else ""
                        with st.expander(f"{p['post_code']} · {p.get('day','')}{slot} · {p.get('format','')}"):
                            st.markdown(ui.funnel_badge(p.get("funnel_job", "")), unsafe_allow_html=True)
                            st.markdown(f"**Hook:** {p.get('hook','')}")
                            st.text_area("Caption", p.get("caption", ""), height=180,
                                         key="cap_" + p["post_code"])
                            tags = p.get("hashtags", [])
                            st.markdown("**Hashtags:** " + " ".join("#" + t.lstrip("#") for t in tags))
                            st.markdown(f"**Tag suggestions:** {p.get('tag_suggestions','')}")
                            st.markdown(f"**Best time:** {p.get('best_time','')}")
                            st.markdown(f"**Image idea:** {p.get('image_idea','')}")
                            if p.get("image_prompt"):
                                st.markdown(f"**Image prompt:** `{p['image_prompt']}`")
                                if download_imgs:
                                    try:
                                        img_path = images.download_image(p["image_prompt"], p["post_code"])
                                        st.image(img_path, width=320)
                                    except Exception as e:
                                        st.caption(f"(Image download skipped: {e})")
                                else:
                                    st.image(images.image_url(p["image_prompt"], 512, 512), width=320)

                    with open(md_path, "r", encoding="utf-8") as f:
                        st.download_button("Download plan (.md)", f.read(),
                                           file_name=md_path.split("/")[-1])
                except Exception as e:
                    st.error(f"Planning failed: {e}")


# ============ TAB 4: TRACK & IMPROVE ============
with tab4:
    st.header("Track Performance & Improve")
    st.caption("Enter how each post did, then let the AI review this week's results. "
               "For a full-history strategy audit, use the Strategy tab.")
    proj = _project_picker("track_proj")
    if proj:
        weeks = db.list_weeks(proj["id"])
        if not weeks:
            st.info("Generate a plan first (Tab 3).")
        else:
            wlabels = {f"Week {w['week_number']} (#{w['id']})": w for w in weeks}
            wchoice = st.selectbox("Which week's posts?", list(wlabels.keys()))
            week = wlabels[wchoice]
            posts = db.get_posts_for_week(week["id"])

            st.subheader("Enter results per post")
            for p in posts:
                existing = db.get_performance(p["post_code"]) or {}
                with st.expander(f"{p['post_code']} — {p.get('hook','')[:60]}"):
                    st.markdown(ui.funnel_badge(p.get("funnel_job", "")), unsafe_allow_html=True)
                    c1, c2, c3 = st.columns(3)
                    with c1:
                        imp = st.number_input("Impressions", min_value=0,
                                              value=int(existing.get("impressions", 0)),
                                              key="i_" + p["post_code"])
                        likes = st.number_input("Likes", min_value=0,
                                                value=int(existing.get("likes", 0)),
                                                key="l_" + p["post_code"])
                    with c2:
                        comments = st.number_input("Comments", min_value=0,
                                                   value=int(existing.get("comments", 0)),
                                                   key="c_" + p["post_code"])
                        shares = st.number_input("Shares/Reposts", min_value=0,
                                                 value=int(existing.get("shares", 0)),
                                                 key="s_" + p["post_code"])
                    with c3:
                        clicks = st.number_input("Clicks", min_value=0,
                                                 value=int(existing.get("clicks", 0)),
                                                 key="k_" + p["post_code"])
                    pnotes = st.text_input("Notes", value=existing.get("notes", ""),
                                           key="n_" + p["post_code"])
                    if st.button("Save this post's results", key="b_" + p["post_code"]):
                        db.save_performance(p["post_code"], int(imp), int(likes), int(comments),
                                            int(shares), int(clicks), pnotes)
                        st.success("Saved.")

            st.divider()
            if st.button("Run AI review of this week", type="primary"):
                results = []
                for p in posts:
                    perf = db.get_performance(p["post_code"])
                    results.append({
                        "post_code": p["post_code"], "format": p.get("format"),
                        "funnel_job": p.get("funnel_job"), "hook": p.get("hook"),
                        "performance": perf or "no data entered",
                    })
                stats_hist = db.get_account_stats_history(proj["id"])
                strategy = _load_json(proj["strategy_json"])
                with st.spinner("Strategist is reviewing the numbers..."):
                    try:
                        analysis = orchestrator.analyze_last_week(
                            strategy, results, stats_hist[-1] if stats_hist else None)
                        db.save_analysis(week["id"], analysis)
                        memory.save_project_memory(proj["id"])
                        st.success("Review complete. This feeds into your project memory automatically.")
                        ui.render_analysis(analysis)
                    except Exception as e:
                        st.error(f"Review failed: {e}")


# ============ TAB 5: STRATEGY ============
with tab5:
    st.header("Current Strategy")
    proj = _project_picker("strat_proj")
    if proj:
        pid = proj["id"]
        strategy = _load_json(proj["strategy_json"])
        ui.render_strategy(strategy)

        st.divider()
        st.subheader("Strategic Audit")
        st.caption("Loads EVERY week's plans, results, and past reviews for this project, then decides "
                   "whether to keep the current strategy, tune it, or rebuild it. If a rebuild is "
                   "recommended, the AI writes its own brief for the rebuild — informed by everything "
                   "learned so far — before any new strategy is generated. Nothing is applied without "
                   "your confirmation.")

        if st.button("Run Strategic Audit", type="primary"):
            with st.spinner("Strategist is reviewing the full project history..."):
                try:
                    audit = orchestrator.audit_strategy(pid)
                    st.session_state[f"audit_{pid}"] = audit
                    st.session_state.pop(f"brief_{pid}", None)
                except Exception as e:
                    st.error(f"Audit failed: {e}")

        audit = st.session_state.get(f"audit_{pid}")
        if audit:
            ui.render_audit(audit)
            verdict = audit.get("verdict", "continue")

            if verdict in ("tune", "rebuild"):
                if st.button("Generate rebuild brief (AI writes its own prompt)"):
                    with st.spinner("Strategist is writing the rebuild brief..."):
                        try:
                            brief = orchestrator.generate_rebuild_brief(pid, audit)
                            st.session_state[f"brief_{pid}"] = brief
                        except Exception as e:
                            st.error(f"Could not generate rebuild brief: {e}")

                brief = st.session_state.get(f"brief_{pid}")
                if brief:
                    st.markdown(
                        f'<div class="agency-card">'
                        f'<div class="agency-section-title">Updated goal</div>{brief.get("updated_goal","")}'
                        f'<div class="agency-section-title">Rebuild notes (AI-generated)</div>'
                        f'{brief.get("rebuild_notes","")}</div>', unsafe_allow_html=True)
                    st.warning("Review the brief above. Applying it replaces the current strategy.")
                    if st.button("Apply new strategy", type="primary"):
                        with st.spinner("Rebuilding strategy from the AI-generated brief..."):
                            try:
                                new_strategy = orchestrator.apply_rebuild(
                                    pid, brief, review_id=audit.get("_review_id"))
                                memory.save_project_memory(pid)
                                st.session_state.pop(f"audit_{pid}", None)
                                st.session_state.pop(f"brief_{pid}", None)
                                st.success("Strategy rebuilt and applied.")
                                ui.render_strategy(new_strategy)
                            except Exception as e:
                                st.error(f"Could not apply rebuild: {e}")

        past = db.list_strategy_reviews(pid)
        if past:
            st.divider()
            st.subheader("Audit history")
            for r in past:
                applied = "applied" if r["applied"] else "not applied"
                st.markdown(f'{ui.verdict_badge(r["verdict"])} {r["created_at"][:16]} — {applied}',
                           unsafe_allow_html=True)
