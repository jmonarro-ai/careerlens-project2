"""
utils/trends.py
────────────────
Fetches Google Trends data for job-related skill keywords
using the pytrends library (unofficial Google Trends API).

This gives us a real-time signal of what skills/roles people
are actively searching for — a demand proxy that complements
the BLS supply-side employment data.

pytrends docs: https://github.com/GeneralMills/pytrends
"""

import time
import pandas as pd
import streamlit as st
from pytrends.request import TrendReq


@st.cache_data(ttl=7200)   # cache for 2 hours — Trends rate-limits aggressively
def get_interest_over_time(keywords: list[str], timeframe: str = "today 5-y") -> pd.DataFrame:
    """
    Fetch Google Trends interest-over-time for up to 5 keywords.

    Args:
        keywords  : List of search terms (max 5 per Google Trends API).
        timeframe : Trends timeframe string. Examples:
                    'today 5-y'  = past 5 years
                    'today 12-m' = past 12 months
                    'today 3-m'  = past 3 months

    Returns:
        DataFrame indexed by date with one column per keyword.
        Values are relative interest (0–100). Returns empty
        DataFrame if the API call fails.
    """
    try:
        pytrends = TrendReq(hl="en-US", tz=360, timeout=(10, 25))
        # Cap at 5 keywords — Google Trends hard limit
        kw_list = keywords[:5]
        pytrends.build_payload(kw_list, timeframe=timeframe, geo="US")
        df = pytrends.interest_over_time()

        if df.empty:
            return pd.DataFrame()

        # Drop the 'isPartial' column added by pytrends
        if "isPartial" in df.columns:
            df = df.drop(columns=["isPartial"])

        return df

    except Exception:
        # Trends can be flaky; return empty so app degrades gracefully
        return pd.DataFrame()


@st.cache_data(ttl=7200)
def get_related_queries(keyword: str) -> dict:
    """
    Fetch the top related search queries for a keyword.
    Useful for discovering what people search alongside a job title.

    Returns:
        Dict with 'top' and 'rising' DataFrames, or empty dicts on failure.
    """
    try:
        pytrends = TrendReq(hl="en-US", tz=360, timeout=(10, 25))
        pytrends.build_payload([keyword], timeframe="today 12-m", geo="US")
        related = pytrends.related_queries()
        result = related.get(keyword, {})
        return {
            "top":    result.get("top", pd.DataFrame()),
            "rising": result.get("rising", pd.DataFrame()),
        }
    except Exception:
        return {"top": pd.DataFrame(), "rising": pd.DataFrame()}


@st.cache_data(ttl=7200)
def get_regional_interest(keyword: str) -> pd.DataFrame:
    """
    Fetch US state-level interest for a keyword.
    Used to build the geographic heatmap on the Role Explorer page.

    Returns:
        DataFrame with columns: geoName, value (interest 0–100).
    """
    try:
        pytrends = TrendReq(hl="en-US", tz=360, timeout=(10, 25))
        pytrends.build_payload([keyword], timeframe="today 12-m", geo="US")
        df = pytrends.interest_by_region(resolution="REGION", inc_low_vol=True)
        df = df.reset_index()
        df.columns = ["geoName", "value"]
        df = df[df["value"] > 0].sort_values("value", ascending=False)
        return df
    except Exception:
        return pd.DataFrame(columns=["geoName", "value"])


def get_skill_trend_summary(skills: list[str]) -> dict:
    """
    Given a list of skills, return a simple summary dict of
    which skill has the highest average interest over the past year.

    Returns:
        {'top_skill': str, 'scores': {skill: avg_score}}
    """
    df = get_interest_over_time(skills, timeframe="today 12-m")
    if df.empty:
        return {"top_skill": skills[0] if skills else "N/A", "scores": {}}

    scores = {col: round(df[col].mean(), 1) for col in df.columns if col in skills}
    top = max(scores, key=scores.get) if scores else (skills[0] if skills else "N/A")
    return {"top_skill": top, "scores": scores}
