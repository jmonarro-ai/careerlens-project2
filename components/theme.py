"""
components/theme.py
───────────────────
Injects a cohesive dark-mode CSS theme across the entire app.
Inspired by the professor's WebLog Observatory example:
dark background, colored accent cards, clean sans-serif type.
"""

import streamlit as st


def inject_theme():
    """Call once in app.py to apply the global visual theme."""
    st.markdown(
        """
        <style>
        /* ── Google Font import ─────────────────────────── */
        @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@300;400;500;600&family=DM+Mono:wght@400;500&display=swap');

        /* ── Root variables ─────────────────────────────── */
        :root {
            --bg-primary:    #0d1117;
            --bg-secondary:  #161b22;
            --bg-card:       #1c2333;
            --accent-blue:   #58a6ff;
            --accent-green:  #3fb950;
            --accent-amber:  #d29922;
            --accent-red:    #f85149;
            --accent-purple: #bc8cff;
            --text-primary:  #e6edf3;
            --text-muted:    #8b949e;
            --border:        #30363d;
            --font-main:     'DM Sans', sans-serif;
            --font-mono:     'DM Mono', monospace;
        }

        /* ── Global resets ──────────────────────────────── */
        html, body, [class*="css"] {
            font-family: var(--font-main) !important;
            background-color: var(--bg-primary) !important;
            color: var(--text-primary) !important;
        }

        }

        /* ── Sidebar ────────────────────────────────────── */
        section[data-testid="stSidebar"] {
            background-color: var(--bg-secondary) !important;
            border-right: 1px solid var(--border) !important;
        }
        section[data-testid="stSidebar"] * {
            color: var(--text-primary) !important;
        }

        /* ── Main content area ──────────────────────────── */
        .main .block-container {
            padding-top: 1.5rem !important;
            max-width: 1200px !important;
        }

        /* ── Headings ───────────────────────────────────── */
        h1, h2, h3, h4 {
            color: var(--text-primary) !important;
            font-weight: 600 !important;
        }

        /* ── KPI metric cards ───────────────────────────── */
        .kpi-card {
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: 10px;
            padding: 1.2rem 1.4rem;
            text-align: center;
        }
        .kpi-label {
            font-size: 0.72rem;
            color: var(--text-muted);
            text-transform: uppercase;
            letter-spacing: 0.08em;
            margin-bottom: 0.4rem;
        }
        .kpi-value {
            font-size: 1.8rem;
            font-weight: 600;
            color: var(--text-primary);
            line-height: 1;
        }
        .kpi-sub {
            font-size: 0.75rem;
            color: var(--text-muted);
            margin-top: 0.3rem;
        }

        /* ── Accent borders for KPI cards ───────────────── */
        .kpi-blue   { border-top: 3px solid var(--accent-blue)   !important; }
        .kpi-green  { border-top: 3px solid var(--accent-green)  !important; }
        .kpi-amber  { border-top: 3px solid var(--accent-amber)  !important; }
        .kpi-red    { border-top: 3px solid var(--accent-red)    !important; }
        .kpi-purple { border-top: 3px solid var(--accent-purple) !important; }

        /* ── Section headers ────────────────────────────── */
        .section-header {
            display: flex;
            align-items: center;
            gap: 0.5rem;
            font-size: 1rem;
            font-weight: 500;
            color: var(--accent-blue);
            margin-bottom: 0.8rem;
            padding-bottom: 0.4rem;
            border-bottom: 1px solid var(--border);
        }

        /* ── Chat / agent messages ──────────────────────── */
        .agent-msg {
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-left: 3px solid var(--accent-blue);
            border-radius: 8px;
            padding: 1rem 1.2rem;
            margin-bottom: 0.8rem;
            font-size: 0.92rem;
            line-height: 1.7;
            color: #e6edf3 !important;        
        }
        .user-msg {
            background: var(--bg-secondary);
            border: 1px solid var(--border);
            border-left: 3px solid var(--accent-green);
            border-radius: 8px;
            padding: 0.8rem 1.2rem;
            margin-bottom: 0.8rem;
            font-size: 0.92rem;
        }

        /* ── Info / warning banners ─────────────────────── */
        .info-banner {
            background: rgba(88,166,255,0.08);
            border: 1px solid rgba(88,166,255,0.25);
            border-radius: 8px;
            padding: 0.8rem 1rem;
            font-size: 0.88rem;
            color: var(--accent-blue);
            margin-bottom: 1rem;
        }

        /* ── Streamlit native widget overrides ──────────── */
        .stButton > button {
            background-color: var(--accent-blue) !important;
            color: #0d1117 !important;
            font-weight: 600 !important;
            border: none !important;
            border-radius: 6px !important;
        }
        .stButton > button:hover {
            background-color: #79baff !important;
        }
        .stTextInput > div > div > input,
        .stTextArea > div > div > textarea,
        .stSelectbox > div > div {
            background-color: var(--bg-card) !important;
            color: var(--text-primary) !important;
            border: 1px solid var(--border) !important;
            border-radius: 6px !important;
        }
        div[data-testid="stMetric"] {
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: 10px;
            padding: 0.8rem 1rem;
        }
        div[data-testid="stMetricValue"] {
            color: var(--text-primary) !important;
        }

        /* ── Plotly chart backgrounds ───────────────────── */
        .js-plotly-plot .plotly,
        .js-plotly-plot .plotly .main-svg {
            background: transparent !important;
        }

        /* ── Dividers ───────────────────────────────────── */
        hr {
            border-color: var(--border) !important;
        }

        /* ── Hide Streamlit branding ─────────────────────── */
        #MainMenu, footer, header { visibility: hidden; }

        /* ── Prevent sidebar from being fully hidden ─────── */
        [data-testid="collapsedControl"] {
            display: block !important;
            visibility: visible !important;
            opacity: 1 !important;
            left: 0 !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
