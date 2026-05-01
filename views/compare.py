"""
pages/compare.py
─────────────────
Role Comparison page.
Side-by-side analysis of two career paths:
  - KPI comparison cards
  - Salary comparison chart
  - Growth rate comparison
  - Google Trends skill overlap
  - AI-generated verdict
"""

import os
import streamlit as st
import anthropic

from components.kpi_card import kpi_card, section_header
from utils.bls_api import get_all_roles, get_occupation_data, salary_benchmark
from utils.trends import get_interest_over_time
from utils.charts import salary_comparison_chart, trends_line_chart, growth_comparison_bar


def _generate_comparison_verdict(role_a: str, data_a: dict, role_b: str, data_b: dict) -> str:
    """
    Use Claude to generate a brief comparison verdict based on the two roles' data.
    This is a single-turn call (not the full agentic loop) for a quick summary.
    """
    try:
        client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY", ""))
        prompt = f"""
You are a career advisor. Compare these two roles based on the BLS data below and give a concise 3-paragraph verdict.

{role_a}:
- Median salary: ${data_a.get('median_salary', 0):,}
- 10-year growth: {data_a.get('growth_rate', 0)}%
- Total jobs: {data_a.get('total_jobs', 0):,}
- Top skills: {', '.join(data_a.get('top_skills', []))}
- Outlook: {data_a.get('outlook', '')}

{role_b}:
- Median salary: ${data_b.get('median_salary', 0):,}
- 10-year growth: {data_b.get('growth_rate', 0)}%
- Total jobs: {data_b.get('total_jobs', 0):,}
- Top skills: {', '.join(data_b.get('top_skills', []))}
- Outlook: {data_b.get('outlook', '')}

Structure your response as:
1. **Overall Winner** (1 sentence stating which role wins overall and why)
2. **Best for Salary** (1-2 sentences)
3. **Best for Growth & Future-Proofing** (1-2 sentences)

Be specific and cite the actual numbers.
"""
        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=400,
            messages=[{"role": "user", "content": prompt}],
        )
        return response.content[0].text
    except Exception:
        return (
            "Add your Anthropic API key to `.env` to get an AI-generated comparison verdict. "
            "The charts above show the raw BLS data comparison."
        )


def render_compare():
    """Render the Role Comparison page."""

    st.markdown("""
        <h2 style="margin-bottom:0.2rem;">⚖️ Role Comparison</h2>
        <p style="color:#8b949e; margin-bottom:1.5rem;">
            Compare two career paths side-by-side on salary, growth, skills, and future outlook.
        </p>
    """, unsafe_allow_html=True)

    # ── Role selectors ────────────────────────────────────────
    roles = get_all_roles()
    col_a, col_b = st.columns(2)

    with col_a:
        role_a = st.selectbox(
            "Career Path A",
            roles,
            index=roles.index("Data Analyst"),
            key="role_a",
        )

    with col_b:
        role_b = st.selectbox(
            "Career Path B",
            roles,
            index=roles.index("Financial Analyst"),
            key="role_b",
        )

    if role_a == role_b:
        st.warning("Please select two different roles to compare.")
        return

    # ── Fetch data for both roles ─────────────────────────────
    data_a = get_occupation_data(role_a)
    data_b = get_occupation_data(role_b)
    sal_a = salary_benchmark(role_a)
    sal_b = salary_benchmark(role_b)

    if not data_a or not data_b:
        st.error("Could not load data for one or both selected roles.")
        return

    # ── Header comparison ─────────────────────────────────────
    st.markdown("<br>", unsafe_allow_html=True)
    section_header("📊", "Head-to-Head Comparison")

    # Determine winner indicators
    sal_winner_a = data_a["median_salary"] > data_b["median_salary"]
    growth_winner_a = data_a["growth_rate"] > data_b["growth_rate"]
    jobs_winner_a = data_a["total_jobs"] > data_b["total_jobs"]

    def badge(is_winner: bool) -> str:
        return "🏆" if is_winner else ""

    # KPI comparison table
    metrics = [
        ("Median Salary", f"${data_a['median_salary']:,}", f"${data_b['median_salary']:,}", sal_winner_a, "green"),
        ("10-Yr Growth", f"{data_a['growth_rate']}%", f"{data_b['growth_rate']}%", growth_winner_a, "blue"),
        ("Total U.S. Jobs", f"{data_a['total_jobs']:,}", f"{data_b['total_jobs']:,}", jobs_winner_a, "purple"),
        ("Education Required", data_a["education"], data_b["education"], None, "amber"),
        ("BLS Outlook", data_a["outlook"], data_b["outlook"], None, "blue"),
    ]

    # Header row
    h0, h1, h2 = st.columns([1, 1, 1])
    h0.markdown(f"**Metric**")
    h1.markdown(f"**{role_a}**")
    h2.markdown(f"**{role_b}**")
    st.markdown('<hr style="margin:0.3rem 0;">', unsafe_allow_html=True)

    for metric_name, val_a, val_b, a_wins, color in metrics:
        c0, c1, c2 = st.columns([1, 1, 1])
        c0.markdown(f"<span style='color:#8b949e; font-size:0.85rem;'>{metric_name}</span>", unsafe_allow_html=True)
        c1.markdown(
            f"<span style='color:#e6edf3; font-size:0.9rem;'>{val_a} "
            f"{'🏆' if a_wins else ''}</span>",
            unsafe_allow_html=True,
        )
        c2.markdown(
            f"<span style='color:#e6edf3; font-size:0.9rem;'>{val_b} "
            f"{'🏆' if a_wins is False else ''}</span>",
            unsafe_allow_html=True,
        )

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Charts ────────────────────────────────────────────────
    chart_left, chart_right = st.columns(2)

    with chart_left:
        section_header("💰", "Salary Comparison")
        st.plotly_chart(
            salary_comparison_chart(role_a, role_b, sal_a, sal_b),
            use_container_width=True,
        )

    with chart_right:
        section_header("🚀", "Growth Rate")
        st.plotly_chart(
            growth_comparison_bar([
                {"role": role_a, "growth_rate": data_a["growth_rate"]},
                {"role": role_b, "growth_rate": data_b["growth_rate"]},
            ]),
            use_container_width=True,
        )

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Google Trends — combined skill view ───────────────────
    section_header("📡", "Skill Demand · Google Trends (Top Skills, US, Past 5 Years)")

    # Pick 2–3 top skills from each role (no duplicates, max 5 total)
    skills_a = data_a.get("top_skills", [])[:2]
    skills_b = data_b.get("top_skills", [])[:3]
    combined_skills = list(dict.fromkeys(skills_a + skills_b))[:5]  # dedupe, cap at 5

    with st.spinner("Fetching Google Trends data..."):
        trends_df = get_interest_over_time(combined_skills, timeframe="today 5-y")

    if not trends_df.empty:
        st.plotly_chart(
            trends_line_chart(
                trends_df,
                title=f"{role_a} vs {role_b} · Top Skill Search Interest",
            ),
            use_container_width=True,
        )
    else:
        st.info("Google Trends data temporarily unavailable. Try again in a few minutes.")

    st.markdown("<br>", unsafe_allow_html=True)

    # ── AI Verdict ────────────────────────────────────────────
    section_header("🤖", "AI Career Verdict")

    with st.spinner("Generating AI comparison summary..."):
        verdict = _generate_comparison_verdict(role_a, data_a, role_b, data_b)

    verdict_html = verdict.replace("\n", "<br>").replace("**", "<strong>").replace("</strong>", "</strong>")
    st.markdown(f"""
        <div class="agent-msg">
            <strong style="color:#58a6ff;">CareerLens AI · Comparison Verdict</strong><br><br>
            {verdict}
        </div>
    """, unsafe_allow_html=True)

    # ── Skills overlap ────────────────────────────────────────
    st.markdown("<br>", unsafe_allow_html=True)
    section_header("🛠️", "Skills Overview")

    sk_a, sk_b = st.columns(2)
    with sk_a:
        st.markdown(f"**{role_a}**")
        for skill in data_a.get("top_skills", []):
            overlap = skill in data_b.get("top_skills", [])
            color = "#d29922" if overlap else "#58a6ff"
            tag = " ↔ shared" if overlap else ""
            st.markdown(f"""
                <div style="font-size:0.85rem; padding:3px 0; color:{color};">• {skill}{tag}</div>
            """, unsafe_allow_html=True)

    with sk_b:
        st.markdown(f"**{role_b}**")
        for skill in data_b.get("top_skills", []):
            overlap = skill in data_a.get("top_skills", [])
            color = "#d29922" if overlap else "#3fb950"
            tag = " ↔ shared" if overlap else ""
            st.markdown(f"""
                <div style="font-size:0.85rem; padding:3px 0; color:{color};">• {skill}{tag}</div>
            """, unsafe_allow_html=True)

    st.caption("🟡 Amber = shared skill between both roles  ·  Source: O*NET / BLS OOH")
