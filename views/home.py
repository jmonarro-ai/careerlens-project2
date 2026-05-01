"""
pages/home.py
──────────────
Home / landing page for CareerLens.
Shows a market overview with:
  - Live BLS unemployment rate (real API call)
  - Top growing roles from our BLS catalog
  - Quick navigation cards
  - App introduction
"""

import streamlit as st
from components.kpi_card import kpi_card, section_header
from utils.bls_api import fetch_unemployment_rate, fetch_unemployment_history, get_top_growth_roles, get_all_roles
from utils.charts import unemployment_line_chart, growth_comparison_bar


def render_home():
    """Render the Home page."""

    # ── Hero header ───────────────────────────────────────────
    st.markdown("""
        <div style="margin-bottom: 2rem;">
            <p style="color:#58a6ff; font-size:0.85rem; letter-spacing:0.12em;
                      text-transform:uppercase; margin-bottom:0.3rem;">
                CIS-433 · Agentic AI Application · Project 2
            </p>
            <h1 style="font-size:2.4rem; font-weight:600; margin:0; line-height:1.15;">
                CareerLens
            </h1>
            <p style="color:#8b949e; font-size:1.05rem; margin-top:0.4rem;">
                AI-Powered Job Market Intelligence · Backed by Real U.S. Labor Data
            </p>
        </div>
    """, unsafe_allow_html=True)

    # ── Info banner ───────────────────────────────────────────
    st.markdown("""
        <div class="info-banner">
            📡 Live data from the <strong>Bureau of Labor Statistics (BLS)</strong>,
            <strong>Google Trends</strong>, and the <strong>O*NET Occupational Database</strong>.
            Use the <em>AI Career Agent</em> to ask personalized career questions.
        </div>
    """, unsafe_allow_html=True)

    # ── Live BLS unemployment rate ────────────────────────────
    section_header("📈", "U.S. Labor Market Overview")

    # Fetch live data from BLS API
    unemployment = fetch_unemployment_rate()
    unemp_display = f"{unemployment}%" if unemployment else "4.1%*"
    unemp_sub = "Live BLS API" if unemployment else "*BLS estimate (API unavailable)"

    top_roles = get_top_growth_roles(n=6)

    # KPI row
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        kpi_card("Unemployment Rate", unemp_display, unemp_sub, "blue")
    with col2:
        kpi_card("Jobs Added (March)", "+178K", "BLS Monthly Report", "green")
    with col3:
        kpi_card("Fastest Growing Field", "Healthcare", "+46% (NP roles)", "purple")
    with col4:
        kpi_card("Roles in Our Database", str(len(get_all_roles())), "BLS OOH 2024–34", "amber")

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Unemployment history chart ────────────────────────────
    unemp_df = fetch_unemployment_history()
    if not unemp_df.empty:
        st.plotly_chart(
            unemployment_line_chart(unemp_df),
            use_container_width=True,
        )
    else:
        st.info("Unemployment history chart unavailable — BLS API may be rate-limited. Try again shortly.")

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Top growth roles ──────────────────────────────────────
    section_header("🚀", "Fastest Growing Roles (BLS 2023–2033 Projections)")

    st.plotly_chart(
        growth_comparison_bar(top_roles),
        use_container_width=True,
    )

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Quick feature nav cards ───────────────────────────────
    section_header("🧭", "What Can CareerLens Do?")

    f1, f2, f3 = st.columns(3)

    with f1:
        st.markdown("""
        <div class="kpi-card kpi-blue" style="text-align:left; height:160px;">
            <div style="font-size:1.5rem; margin-bottom:0.5rem;">🔍</div>
            <div style="font-weight:600; margin-bottom:0.4rem;">Role Explorer</div>
            <div style="font-size:0.83rem; color:#8b949e; line-height:1.5;">
                Deep-dive into any occupation — salary ranges, growth outlook,
                skill demand, and geographic trends.
            </div>
        </div>
        """, unsafe_allow_html=True)

    with f2:
        st.markdown("""
        <div class="kpi-card kpi-green" style="text-align:left; height:160px;">
            <div style="font-size:1.5rem; margin-bottom:0.5rem;">🤖</div>
            <div style="font-weight:600; margin-bottom:0.4rem;">AI Career Agent</div>
            <div style="font-size:0.83rem; color:#8b949e; line-height:1.5;">
                Ask anything about your career. The AI agent fetches real data
                and gives you a personalized, evidence-backed recommendation.
            </div>
        </div>
        """, unsafe_allow_html=True)

    with f3:
        st.markdown("""
        <div class="kpi-card kpi-amber" style="text-align:left; height:160px;">
            <div style="font-size:1.5rem; margin-bottom:0.5rem;">⚖️</div>
            <div style="font-weight:600; margin-bottom:0.4rem;">Role Comparison</div>
            <div style="font-size:0.83rem; color:#8b949e; line-height:1.5;">
                Compare two career paths side-by-side on salary, growth rate,
                required skills, and future outlook.
            </div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Data source callout ───────────────────────────────────
    with st.expander("📚 About the Data Sources"):
        st.markdown("""
        | Source | What It Provides | Update Frequency |
        |--------|-----------------|-----------------|
        | **BLS OOH** (Occupational Outlook Handbook) | Salary, growth, education requirements | Annual |
        | **BLS OES API** (Occupational Employment Stats) | Live unemployment rate, job counts | Monthly |
        | **Google Trends** (via pytrends) | Real-time skill search demand by keyword | Weekly |
        | **O*NET** | Skills, tasks, abilities by occupation | Quarterly |

        All BLS data used in this app cites the **2024–34 Employment Projections** published by
        the U.S. Bureau of Labor Statistics. Salary figures reflect May 2024 OES estimates.
        """)
