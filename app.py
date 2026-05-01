"""
=============================================================
 CIS-438 Agentic AI Application — Project 2
 Job Market Intelligence Agent (Extended)
 Author: Jonathan
 Description:
   A Streamlit app that acts as an AI-powered job market
   advisor. The user describes their background and career
   questions; an AI agent fetches real BLS, O*NET, and
   Google Trends data, reasons over it, and delivers a
   personalized, data-backed career intelligence report.

 Project 2 additions:
   - Page 5: Resume Analyzer — upload PDF, extract skills
   - Page 6: Career Roadmap — multi-agent pipeline that
             builds a personalized roadmap using 6 specialized
             AI agents (Planner, Skill Gap, Salary, Trends,
             Learning, Synthesis)
=============================================================
"""

import os
from dotenv import load_dotenv
import streamlit as st

# Load environment variables from .env file automatically
# This makes ANTHROPIC_API_KEY available to all modules
load_dotenv()

# ── Page config (must be the FIRST Streamlit call) ──────────
st.set_page_config(
    page_title="CareerLens · Job Market Intelligence",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Force sidebar to always stay visible
st.markdown("""
    <style>
    [data-testid="stSidebar"] {
        display: block !important;
        visibility: visible !important;
        transform: none !important;
        min-width: 250px !important;
    }
    [data-testid="collapsedControl"] {
        display: none !important;
    }
    </style>
""", unsafe_allow_html=True)


# ── Import views ──────────────────────────────────────────────
# Project 1 pages (unchanged)
from views.home import render_home
from views.explorer import render_explorer
from views.agent import render_agent
from views.compare import render_compare

# Project 2 pages (new)
from views.resume import render_resume
from views.roadmap import render_roadmap

# ── Inject global CSS theme ───────────────────────────────────
from components.theme import inject_theme
inject_theme()

# ── Sidebar navigation ────────────────────────────────────────
with st.sidebar:
    st.markdown("## 📊 CareerLens")
    st.markdown("*AI-Powered Job Market Intelligence*")
    st.divider()

    page = st.radio(
        "Navigate",
        [
            # ── Project 1 pages ────────────────────────────────
            "🏠 Home",
            "🔍 Role Explorer",
            "🤖 AI Career Agent",
            "⚖️ Role Comparison",
            # ── Project 2 pages ────────────────────────────────
            "📄 Resume Analyzer",
            "🗺️ Career Roadmap",
        ],
        label_visibility="collapsed",
    )

    st.divider()
    st.caption("Data Sources")
    st.caption("• Bureau of Labor Statistics (BLS)")
    st.caption("• O*NET Occupation Database")
    st.caption("• Google Trends (via pytrends)")
    st.caption("• FRED Economic Data")
    st.divider()
    st.caption("CIS-438 · Simon Business School")
    st.caption("University of Rochester · Spring B")

# ── Route to the selected page ────────────────────────────────
if page == "🏠 Home":
    render_home()
elif page == "🔍 Role Explorer":
    render_explorer()
elif page == "🤖 AI Career Agent":
    render_agent()
elif page == "⚖️ Role Comparison":
    render_compare()
elif page == "📄 Resume Analyzer":
    render_resume()
elif page == "🗺️ Career Roadmap":
    render_roadmap()
