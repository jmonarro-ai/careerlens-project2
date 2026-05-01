"""
views/roadmap.py
─────────────────
Career Roadmap page — Page 6 of CareerLens (Project 2).

This is the showcase page for the multi-agent architecture.

Flow:
  1. Reads the resume profile from st.session_state["resume_profile"]
     (set by the Resume Analyzer page). If no profile exists, prompts
     the user to go upload their resume first.
  2. User enters a career goal and selects a target role from the BLS catalog.
  3. On "Generate Roadmap", the multi-agent pipeline fires:
       Planner → Skill Gap → Salary → Trends → Learning → Synthesis
  4. Results are displayed in a rich dashboard:
       - Executive summary
       - Milestone timeline
       - Skill gap analysis (have vs. missing)
       - Salary progression arc
       - Trending skills
       - Learning recommendations
       - Key next actions
"""

import streamlit as st

from components.kpi_card import kpi_card, section_header
from utils.bls_api import get_all_roles, get_occupation_data
from utils.multi_agent import run_roadmap_pipeline


def _render_milestone_card(milestone: dict, index: int) -> None:
    """Render a single milestone as a styled HTML card."""
    colors = ["#58a6ff", "#3fb950", "#d29922", "#bc8cff", "#f85149", "#79c0ff"]
    color = colors[index % len(colors)]
    focus = milestone.get("focus_areas", [])
    focus_html = " · ".join(f"<span style='color:{color};'>{f}</span>" for f in focus)

    st.markdown(f"""
        <div style="background:#1c2333; border:1px solid #30363d;
                    border-left:4px solid {color}; border-radius:8px;
                    padding:1rem 1.2rem; margin-bottom:0.8rem;">
            <div style="display:flex; justify-content:space-between; align-items:flex-start;
                        margin-bottom:0.4rem;">
                <div style="font-weight:600; color:#e6edf3; font-size:0.95rem;">
                    Milestone {index + 1}: {milestone.get('title', 'Untitled')}
                </div>
                <div style="font-size:0.75rem; color:#8b949e; background:#0d1117;
                            padding:2px 8px; border-radius:4px; white-space:nowrap;
                            margin-left:0.8rem; flex-shrink:0;">
                    ⏱ {milestone.get('duration', 'TBD')}
                </div>
            </div>
            <div style="font-size:0.85rem; color:#8b949e; margin-bottom:0.5rem;
                        line-height:1.6;">
                {milestone.get('description', '')}
            </div>
            <div style="font-size:0.78rem;">{focus_html}</div>
        </div>
    """, unsafe_allow_html=True)


def _render_skill_tag(skill: str, has_skill: bool) -> None:
    """Render a skill as a colored tag indicating have vs. missing."""
    if has_skill:
        # Green — user already has this
        st.markdown(f"""
            <div style="display:inline-block; background:rgba(63,185,80,0.12);
                        border:1px solid rgba(63,185,80,0.35); border-radius:5px;
                        padding:3px 10px; font-size:0.8rem; color:#3fb950;
                        margin:3px 3px 3px 0;">
                ✓ {skill}
            </div>
        """, unsafe_allow_html=True)
    else:
        # Amber — user needs to learn this
        st.markdown(f"""
            <div style="display:inline-block; background:rgba(210,153,34,0.12);
                        border:1px solid rgba(210,153,34,0.35); border-radius:5px;
                        padding:3px 10px; font-size:0.8rem; color:#d29922;
                        margin:3px 3px 3px 0;">
                + {skill}
            </div>
        """, unsafe_allow_html=True)


def render_roadmap():
    """Render the Career Roadmap page."""

    st.markdown("""
        <h2 style="margin-bottom:0.2rem;">🗺️ Career Roadmap</h2>
        <p style="color:#8b949e; margin-bottom:1rem;">
            A <strong>multi-agent AI system</strong> builds your personalized roadmap —
            six specialized agents analyze your skills, salary trajectory, market trends,
            and learning path, then synthesize a step-by-step career plan.
        </p>
    """, unsafe_allow_html=True)

    # ── How it works expander ─────────────────────────────────
    with st.expander("ℹ️ How the Multi-Agent System Works"):
        st.markdown("""
        This page runs **6 AI agents in sequence**, each with a specific job:

        | Agent | Role |
        |---|---|
        | **Planner Agent** | Breaks your career goal into 4–6 ordered milestones |
        | **Skill Gap Agent** | Compares your resume skills vs. the target role's requirements |
        | **Salary Agent** | Fetches BLS compensation data and projects your salary arc |
        | **Trends Agent** | Checks Google Trends to confirm which missing skills are in demand |
        | **Learning Agent** | Recommends specific courses, certifications, and timelines |
        | **Synthesis Agent** | Assembles all outputs into a coherent, personalized roadmap |

        This is **not a single chatbot call** — each agent is a separate, focused AI call
        with its own system prompt and data. The Planner orchestrates the others.
        """)

    st.divider()

    # ── Check for resume profile ──────────────────────────────
    resume_profile = st.session_state.get("resume_profile")

    if resume_profile and resume_profile.get("parse_success"):
        # ── Profile summary banner ────────────────────────────
        skill_count = resume_profile.get("skill_count", 0)
        education = resume_profile.get("education", "Not specified")
        years = resume_profile.get("years_exp", 0)

        st.markdown(f"""
            <div style="background:rgba(63,185,80,0.06); border:1px solid rgba(63,185,80,0.25);
                        border-radius:8px; padding:0.8rem 1rem; margin-bottom:1.2rem;
                        font-size:0.88rem; color:#3fb950;">
                ✅ Resume loaded — <strong>{skill_count} skills</strong> detected ·
                <strong>{education}</strong> ·
                <strong>{f'{years} years exp' if years > 0 else 'experience not found'}</strong>
            </div>
        """, unsafe_allow_html=True)
    else:
        # ── No resume — show warning and allow manual entry ───
        st.markdown("""
            <div style="background:rgba(210,153,34,0.08); border:1px solid rgba(210,153,34,0.3);
                        border-radius:8px; padding:0.8rem 1rem; margin-bottom:1.2rem;
                        font-size:0.88rem; color:#d29922;">
                ⚠️ No resume uploaded yet. For the best results, go to
                <strong>📄 Resume Analyzer</strong> first.
                You can still generate a generic roadmap by describing your background below.
            </div>
        """, unsafe_allow_html=True)

        # Create a minimal empty profile so the pipeline still runs
        resume_profile = {
            "raw_text": "",
            "detected_skills": [],
            "education": "Bachelor's degree",
            "years_exp": 0,
            "skill_count": 0,
            "parse_success": False,
            "error": "",
        }

    # ── Goal input form ───────────────────────────────────────
    section_header("🎯", "Set Your Career Goal")

    all_roles = get_all_roles()

    goal_col, role_col = st.columns([2, 1])

    with goal_col:
        career_goal = st.text_area(
            "Describe your career goal",
            placeholder=(
                "e.g. I want to become an AI/ML Engineer within 2 years. "
                "I have a business background with Excel and some Python."
            ),
            height=110,
            help="Be specific — include your timeline and any relevant background not in your resume.",
            label_visibility="visible",
        )

    with role_col:
        st.markdown(
            "<div style='font-size:0.85rem; margin-bottom:0.3rem; color:#8b949e;'>"
            "Target role (BLS catalog)</div>",
            unsafe_allow_html=True,
        )
        target_role = st.selectbox(
            "Target role",
            all_roles,
            index=all_roles.index("AI/ML Engineer") if "AI/ML Engineer" in all_roles else 0,
            help="Select the closest match from our BLS role catalog.",
            label_visibility="collapsed",
        )

        # Show a quick preview of the selected role
        role_preview = get_occupation_data(target_role)
        if role_preview:
            st.markdown(f"""
                <div style="font-size:0.78rem; color:#8b949e; margin-top:0.4rem;
                            line-height:1.5;">
                    💰 ${role_preview['median_salary']:,} median ·
                    📈 {role_preview['growth_rate']}% growth<br>
                    🎓 {role_preview['education']}
                </div>
            """, unsafe_allow_html=True)

    # ── If no resume, let user describe background manually ───
    if not resume_profile.get("parse_success"):
        manual_skills = st.text_input(
            "Your current skills (comma-separated)",
            placeholder="e.g. Python, Excel, SQL, Project Management",
            help="List skills not captured from a resume upload.",
        )
        if manual_skills:
            # Parse manual skills into the profile
            skills_list = [s.strip() for s in manual_skills.split(",") if s.strip()]
            resume_profile["detected_skills"] = skills_list
            resume_profile["skill_count"] = len(skills_list)

    # ── Generate button ───────────────────────────────────────
    st.markdown("<br>", unsafe_allow_html=True)
    generate_clicked = st.button(
        "🚀 Generate My Roadmap",
        type="primary",
        use_container_width=False,
        help="Runs 6 AI agents — takes about 20–40 seconds",
    )

    # ── Validation ────────────────────────────────────────────
    if generate_clicked:
        if not career_goal.strip():
            st.warning("Please describe your career goal before generating.")
            return

        # ── Run the pipeline ──────────────────────────────────
        status_box = st.empty()

        def update_status(msg: str):
            """Updates the live status display during pipeline execution."""
            status_box.markdown(
                f'<div class="info-banner">{msg}</div>',
                unsafe_allow_html=True,
            )

        with st.spinner("Multi-agent pipeline running..."):
            try:
                roadmap = run_roadmap_pipeline(
                    career_goal=career_goal.strip(),
                    user_profile=resume_profile,
                    target_role=target_role,
                    status_callback=update_status,
                )
                # Store result in session state so it persists on rerun
                st.session_state["roadmap_result"] = roadmap
                st.session_state["roadmap_goal"] = career_goal.strip()
                st.session_state["roadmap_role"] = target_role

            except Exception as e:
                status_box.empty()
                err = str(e)
                if "api_key" in err.lower() or "authentication" in err.lower():
                    st.error(
                        "⚠️ API Key Missing — Please set your ANTHROPIC_API_KEY. "
                        "In the JupyterLab terminal: export ANTHROPIC_API_KEY=sk-ant-..."
                    )
                else:
                    st.error(f"Pipeline error: {err}")
                return

        status_box.empty()
        st.rerun()

    # ── Render stored roadmap result ──────────────────────────
    roadmap = st.session_state.get("roadmap_result")

    if not roadmap:
        # ── Empty state ───────────────────────────────────────
        st.markdown("""
            <div style="background:#1c2333; border:1px dashed #30363d; border-radius:10px;
                        padding:2.5rem; text-align:center; color:#8b949e; margin-top:1rem;">
                <div style="font-size:2rem; margin-bottom:0.8rem;">🗺️</div>
                <div style="font-size:0.95rem; font-weight:500; margin-bottom:0.4rem;
                            color:#e6edf3;">Your roadmap will appear here</div>
                <div style="font-size:0.83rem; line-height:1.6;">
                    Enter your career goal above and click <strong>Generate My Roadmap</strong>.
                </div>
            </div>
        """, unsafe_allow_html=True)
        return

    # ═══════════════════════════════════════════════════════════
    #  ROADMAP RESULTS DISPLAY
    # ═══════════════════════════════════════════════════════════

    stored_goal = st.session_state.get("roadmap_goal", "")
    stored_role = st.session_state.get("roadmap_role", "")

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Header ────────────────────────────────────────────────
    st.markdown(f"""
        <div style="background:#1c2333; border:1px solid #30363d;
                    border-top:3px solid #58a6ff; border-radius:8px;
                    padding:1.2rem 1.4rem; margin-bottom:1.5rem;">
            <div style="font-size:0.75rem; color:#8b949e; text-transform:uppercase;
                        letter-spacing:0.1em; margin-bottom:0.3rem;">
                Personalized Career Roadmap
            </div>
            <div style="font-size:1.2rem; font-weight:600; color:#e6edf3; margin-bottom:0.2rem;">
                {stored_goal}
            </div>
            <div style="font-size:0.85rem; color:#8b949e;">
                Target role: <span style="color:#58a6ff;">{stored_role}</span>
            </div>
        </div>
    """, unsafe_allow_html=True)

    synthesis   = roadmap.get("synthesis", {})
    skill_gap   = roadmap.get("skill_gap", {})
    salary_data = roadmap.get("salary_data", {})
    trends_data = roadmap.get("trends_data", {})
    learning    = roadmap.get("learning_data", {})
    milestones  = roadmap.get("milestones", [])

    # ── Executive Summary ─────────────────────────────────────
    section_header("📋", "Executive Summary")
    summary = synthesis.get("executive_summary", "")
    if summary:
        st.markdown(f"""
            <div class="agent-msg">
                <strong style="color:#58a6ff;">CareerLens AI · Roadmap Summary</strong><br><br>
                {summary}
            </div>
        """, unsafe_allow_html=True)

    # ── Top KPIs ──────────────────────────────────────────────
    st.markdown("<br>", unsafe_allow_html=True)
    c1, c2, c3, c4 = st.columns(4)

    match_pct = skill_gap.get("match_pct", 0)
    with c1:
        kpi_card(
            "Skills Match",
            f"{match_pct}%",
            f"{len(skill_gap.get('user_has', []))} of {len(skill_gap.get('required_skills', []))} skills",
            "green" if match_pct >= 60 else "amber" if match_pct >= 30 else "red",
        )
    with c2:
        kpi_card(
            "Starting Salary Est.",
            f"${salary_data.get('current_salary', 0):,}",
            "Based on your experience",
            "blue",
        )
    with c3:
        kpi_card(
            "Milestones",
            str(len(milestones)),
            "Ordered career steps",
            "purple",
        )
    with c4:
        kpi_card(
            "Est. Total Timeline",
            synthesis.get("timeline_total", "Unknown"),
            "To reach your goal",
            "amber",
        )

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Main content: two columns ─────────────────────────────
    left_col, right_col = st.columns([1.1, 1])

    with left_col:
        # ── Milestone Timeline ────────────────────────────────
        section_header("📍", "Your Milestone Timeline")
        if milestones:
            for i, milestone in enumerate(milestones):
                _render_milestone_card(milestone, i)
        else:
            st.info("No milestones generated.")

    with right_col:
        # ── Skill Gap Analysis ────────────────────────────────
        section_header("🎯", "Skill Gap Analysis")

        required = skill_gap.get("required_skills", [])
        user_has = skill_gap.get("user_has", [])
        user_missing = skill_gap.get("user_missing", [])

        if required:
            st.markdown(
                f"<div style='font-size:0.82rem; color:#8b949e; margin-bottom:0.6rem;'>"
                f"Required for <strong style='color:#e6edf3;'>{stored_role}</strong> — "
                f"you have {len(user_has)}/{len(required)}</div>",
                unsafe_allow_html=True,
            )
            for skill in required:
                _render_skill_tag(skill, skill in user_has)
        else:
            st.info("Skill gap data not available.")

        st.markdown("<br>", unsafe_allow_html=True)

        # ── Priority skills to learn ──────────────────────────
        priority = skill_gap.get("priority_skills", [])
        if priority:
            section_header("⚡", "Top Priority Skills")
            for i, skill in enumerate(priority[:3]):
                st.markdown(f"""
                    <div style="display:flex; align-items:center; gap:0.7rem;
                                padding:0.5rem 0; border-bottom:1px solid #30363d;">
                        <div style="width:22px; height:22px; border-radius:50%;
                                    background:#58a6ff; color:#0d1117; font-size:0.7rem;
                                    font-weight:700; display:flex; align-items:center;
                                    justify-content:center; flex-shrink:0;">{i+1}</div>
                        <div style="font-size:0.88rem;">{skill}</div>
                    </div>
                """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Salary Arc ────────────────────────────────────────────
    section_header("💰", "Salary Progression Arc")

    salary_arc = salary_data.get("salary_arc", [])
    if salary_arc:
        sal_cols = st.columns(len(salary_arc))
        arc_colors = ["#58a6ff", "#3fb950", "#d29922"]
        for i, stage in enumerate(salary_arc):
            with sal_cols[i]:
                color = arc_colors[i % len(arc_colors)]
                st.markdown(f"""
                    <div style="background:#1c2333; border:1px solid #30363d;
                                border-top:3px solid {color}; border-radius:8px;
                                padding:1rem; text-align:center;">
                        <div style="font-size:0.72rem; color:#8b949e; text-transform:uppercase;
                                    letter-spacing:0.06em; margin-bottom:0.3rem;">
                            {stage.get('timeline', '')}
                        </div>
                        <div style="font-size:1.5rem; font-weight:600; color:#e6edf3;
                                    margin-bottom:0.2rem;">
                            ${stage.get('salary', 0):,}
                        </div>
                        <div style="font-size:0.78rem; color:#8b949e;">
                            {stage.get('stage', '')}
                        </div>
                    </div>
                """, unsafe_allow_html=True)

    if salary_data.get("insight"):
        st.markdown(f"""
            <div class="info-banner" style="margin-top:0.8rem;">
                💡 {salary_data['insight']}
            </div>
        """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Skill Trends ──────────────────────────────────────────
    scores = trends_data.get("scores", {})
    if scores:
        section_header("📡", "Missing Skills · Google Trends Demand")
        st.markdown(
            "<div style='font-size:0.82rem; color:#8b949e; margin-bottom:0.8rem;'>"
            "Real-time search interest scores (0–100, past 12 months, US). Higher = more in demand.</div>",
            unsafe_allow_html=True,
        )

        # Sort by score descending
        sorted_skills = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        for skill, score in sorted_skills:
            bar_color = "#3fb950" if score > 60 else "#58a6ff" if score > 30 else "#d29922"
            bar_width = max(4, int(score))
            st.markdown(f"""
                <div style="display:flex; align-items:center; gap:0.8rem;
                            padding:0.4rem 0; border-bottom:1px solid #30363d;">
                    <div style="width:130px; font-size:0.82rem; flex-shrink:0;">{skill}</div>
                    <div style="flex:1; background:#1c2333; border-radius:4px; height:10px;">
                        <div style="width:{bar_width}%; background:{bar_color};
                                    border-radius:4px; height:100%;"></div>
                    </div>
                    <div style="width:36px; font-size:0.78rem; color:#8b949e;
                                text-align:right; flex-shrink:0;">{score:.0f}</div>
                </div>
            """, unsafe_allow_html=True)

        if trends_data.get("insight"):
            st.markdown(f"""
                <div class="info-banner" style="margin-top:0.8rem;">
                    📈 {trends_data['insight']}
                </div>
            """, unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

    # ── Learning Recommendations ──────────────────────────────
    recommendations = learning.get("recommendations", [])
    certs = learning.get("certifications", [])

    if recommendations:
        section_header("📚", "Learning Recommendations")

        for rec in recommendations:
            cost = rec.get("cost", "")
            cost_color = "#3fb950" if "free" in cost.lower() else "#d29922"
            st.markdown(f"""
                <div style="background:#1c2333; border:1px solid #30363d;
                            border-radius:8px; padding:0.9rem 1.1rem; margin-bottom:0.6rem;">
                    <div style="display:flex; justify-content:space-between;
                                align-items:center; margin-bottom:0.3rem;">
                        <div style="font-weight:600; color:#e6edf3; font-size:0.88rem;">
                            {rec.get('skill', '')}
                        </div>
                        <div style="font-size:0.75rem; color:{cost_color};
                                    background:rgba(0,0,0,0.2); padding:2px 8px;
                                    border-radius:4px;">
                            {cost}
                        </div>
                    </div>
                    <div style="font-size:0.85rem; color:#e6edf3; margin-bottom:0.2rem;">
                        {rec.get('resource', '')}
                    </div>
                    <div style="font-size:0.78rem; color:#8b949e;">
                        {rec.get('platform', '')} · ⏱ {rec.get('est_time', '')}
                    </div>
                </div>
            """, unsafe_allow_html=True)

    if certs:
        st.markdown("<br>", unsafe_allow_html=True)
        section_header("🏆", "Recommended Certifications")
        for cert in certs:
            st.markdown(f"""
                <div style="display:flex; align-items:center; gap:0.6rem;
                            padding:0.4rem 0; border-bottom:1px solid #30363d;
                            font-size:0.85rem;">
                    <span style="color:#d29922;">🏅</span> {cert}
                </div>
            """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Key Actions ───────────────────────────────────────────
    key_actions = synthesis.get("key_actions", [])
    if key_actions:
        section_header("⚡", "Your 3 Immediate Next Actions")
        for i, action in enumerate(key_actions[:3]):
            action_colors = ["#58a6ff", "#3fb950", "#d29922"]
            color = action_colors[i % len(action_colors)]
            st.markdown(f"""
                <div style="background:#1c2333; border:1px solid #30363d;
                            border-left:4px solid {color}; border-radius:8px;
                            padding:0.8rem 1.1rem; margin-bottom:0.6rem;
                            font-size:0.88rem;">
                    <strong style="color:{color};">Step {i+1}</strong> &nbsp;—&nbsp; {action}
                </div>
            """, unsafe_allow_html=True)

    # ── Closing encouragement ─────────────────────────────────
    encouragement = synthesis.get("encouragement", "")
    if encouragement:
        st.markdown(f"""
            <div style="background:rgba(88,166,255,0.06); border:1px solid rgba(88,166,255,0.2);
                        border-radius:8px; padding:1rem 1.2rem; margin-top:1rem;
                        font-size:0.9rem; color:#8b949e; font-style:italic; text-align:center;">
                💬 {encouragement}
            </div>
        """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Reset button ──────────────────────────────────────────
    if st.button("🔄 Generate New Roadmap", help="Clear results and start over"):
        st.session_state.pop("roadmap_result", None)
        st.session_state.pop("roadmap_goal", None)
        st.session_state.pop("roadmap_role", None)
        st.rerun()
