"""
utils/charts.py
────────────────
Centralized Plotly chart factory.
All charts use a consistent dark theme matching our CSS variables.
Keeping charts here avoids duplication across pages.
"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


# ── Shared dark theme layout applied to all charts ───────────
_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="DM Sans, sans-serif", color="#e6edf3"),
    margin=dict(l=20, r=20, t=40, b=20),
    legend=dict(
        bgcolor="rgba(28,35,51,0.8)",
        bordercolor="#30363d",
        borderwidth=1,
    ),
    xaxis=dict(gridcolor="#30363d", linecolor="#30363d"),
    yaxis=dict(gridcolor="#30363d", linecolor="#30363d"),
)

# Accent color palette
COLORS = ["#58a6ff", "#3fb950", "#d29922", "#f85149", "#bc8cff", "#79c0ff"]


def salary_bar_chart(role: str, salary_data: dict) -> go.Figure:
    """
    Horizontal bar chart showing salary percentiles (P25/P50/P75/P90).
    """
    labels = ["Entry (P25)", "Median (P50)", "Senior (P75)", "Top 10% (P90)"]
    values = [
        salary_data.get("p25", 0),
        salary_data.get("p50", 0),
        salary_data.get("p75", 0),
        salary_data.get("p90", 0),
    ]
    colors = ["#30363d", "#58a6ff", "#3fb950", "#d29922"]

    fig = go.Figure(go.Bar(
        x=values,
        y=labels,
        orientation="h",
        marker_color=colors,
        text=[f"${v:,.0f}" for v in values],
        textposition="outside",
        textfont=dict(color="#e6edf3", size=12),
    ))
    fig.update_layout(
        **_LAYOUT,
        title=dict(text=f"{role} · Salary Ranges", font=dict(size=14)),
        xaxis_title="Annual Salary (USD)",
        height=260,
    )
    fig.update_xaxes(tickformat="$,.0f")
    return fig


def trends_line_chart(df: pd.DataFrame, title: str = "Search Interest Over Time") -> go.Figure:
    """
    Multi-line chart for Google Trends interest-over-time data.
    df: DatetimeIndex with keyword columns (values 0–100).
    """
    fig = go.Figure()
    for i, col in enumerate(df.columns):
        fig.add_trace(go.Scatter(
            x=df.index,
            y=df[col],
            name=col,
            mode="lines",
            line=dict(color=COLORS[i % len(COLORS)], width=2),
            fill="tozeroy" if i == 0 else None,
            fillcolor=f"rgba(88,166,255,0.05)" if i == 0 else None,
        ))
    fig.update_layout(
        **_LAYOUT,
        title=dict(text=title, font=dict(size=14)),
        yaxis_title="Relative Interest (0–100)",
        height=300,
        hovermode="x unified",
    )
    return fig


def growth_comparison_bar(roles: list[dict]) -> go.Figure:
    """
    Vertical bar chart comparing growth rates across multiple roles.
    roles: list of dicts with keys 'role' and 'growth_rate'.
    """
    roles_sorted = sorted(roles, key=lambda x: x["growth_rate"], reverse=True)
    names = [r["role"] for r in roles_sorted]
    rates = [r["growth_rate"] for r in roles_sorted]
    bar_colors = [
        "#3fb950" if r >= 20 else "#58a6ff" if r >= 8 else "#d29922"
        for r in rates
    ]

    fig = go.Figure(go.Bar(
        x=names,
        y=rates,
        marker_color=bar_colors,
        text=[f"{r}%" for r in rates],
        textposition="outside",
        textfont=dict(color="#e6edf3", size=11),
    ))
    fig.update_layout(
        **_LAYOUT,
        title=dict(text="Projected Job Growth (2023–2033)", font=dict(size=14)),
        yaxis_title="Growth Rate (%)",
        height=340,
        xaxis_tickangle=-25,
    )
    return fig


def unemployment_line_chart(df: pd.DataFrame) -> go.Figure:
    """
    Line chart of historical national unemployment rate from BLS.
    df must have columns: date, value.
    """
    fig = go.Figure(go.Scatter(
        x=df["date"],
        y=df["value"],
        mode="lines",
        line=dict(color="#58a6ff", width=2),
        fill="tozeroy",
        fillcolor="rgba(88,166,255,0.08)",
        name="Unemployment Rate",
    ))
    fig.update_layout(
        **_LAYOUT,
        title=dict(text="National Unemployment Rate (BLS)", font=dict(size=14)),
        yaxis_title="Rate (%)",
        height=280,
        hovermode="x unified",
    )
    return fig


def skill_radar_chart(skills: list[str], scores: list[float], role: str) -> go.Figure:
    """
    Radar / spider chart showing skill demand scores for a role.
    skills: list of skill names
    scores: list of float values 0–100
    """
    # Close the polygon by repeating first element
    skills_closed = skills + [skills[0]]
    scores_closed = scores + [scores[0]]

    fig = go.Figure(go.Scatterpolar(
        r=scores_closed,
        theta=skills_closed,
        fill="toself",
        fillcolor="rgba(88,166,255,0.15)",
        line=dict(color="#58a6ff", width=2),
        name=role,
    ))
    fig.update_layout(
        **_LAYOUT,
        polar=dict(
            bgcolor="rgba(0,0,0,0)",
            radialaxis=dict(
                visible=True,
                range=[0, 100],
                gridcolor="#30363d",
                tickfont=dict(color="#8b949e", size=9),
            ),
            angularaxis=dict(gridcolor="#30363d"),
        ),
        title=dict(text=f"{role} · Skill Profile", font=dict(size=14)),
        height=340,
    )
    return fig


def salary_comparison_chart(role_a: str, role_b: str, data_a: dict, data_b: dict) -> go.Figure:
    """
    Grouped bar chart comparing salary percentiles between two roles.
    """
    categories = ["Entry (P25)", "Median", "Senior (P75)", "Top 10%"]
    vals_a = [data_a.get("p25",0), data_a.get("p50",0), data_a.get("p75",0), data_a.get("p90",0)]
    vals_b = [data_b.get("p25",0), data_b.get("p50",0), data_b.get("p75",0), data_b.get("p90",0)]

    fig = go.Figure([
        go.Bar(name=role_a, x=categories, y=vals_a, marker_color="#58a6ff"),
        go.Bar(name=role_b, x=categories, y=vals_b, marker_color="#3fb950"),
    ])
    fig.update_layout(
        **_LAYOUT,
        barmode="group",
        title=dict(text="Salary Comparison", font=dict(size=14)),
        yaxis_title="Annual Salary (USD)",
        yaxis_tickformat="$,.0f",
        height=320,
    )
    return fig
