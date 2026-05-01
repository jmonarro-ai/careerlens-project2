"""
components/kpi_card.py
──────────────────────
Renders styled KPI metric cards using HTML/CSS.
Used across multiple pages for consistent stat display.
"""

import streamlit as st


def kpi_card(label: str, value: str, sub: str = "", color: str = "blue"):
    """
    Render a single KPI card.

    Args:
        label : Short uppercase label shown above the value.
        value : The main large number or text to display.
        sub   : Optional small subtitle below the value.
        color : Accent color — 'blue' | 'green' | 'amber' | 'red' | 'purple'
    """
    st.markdown(
        f"""
        <div class="kpi-card kpi-{color}">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
            {"" if not sub else f'<div class="kpi-sub">{sub}</div>'}
        </div>
        """,
        unsafe_allow_html=True,
    )


def section_header(icon: str, title: str):
    """Render a styled section divider with an icon and title."""
    st.markdown(
        f'<div class="section-header">{icon} {title}</div>',
        unsafe_allow_html=True,
    )
