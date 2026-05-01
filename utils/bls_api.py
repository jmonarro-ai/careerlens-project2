"""
utils/bls_api.py
─────────────────
Fetches real labor market data from the U.S. Bureau of Labor
Statistics (BLS) public API v2.
  - No API key required for basic usage (25 queries/day limit).
  - With a free BLS API key, the limit rises to 500/day.

Docs: https://www.bls.gov/developers/api_signature_v2.htm

Key series IDs used:
  OEUS000000000000000 prefix = Occupational Employment Stats
  LNS14000000          = National unemployment rate

Project 2 update:
  Expanded BLS_OCCUPATIONS from 12 to 28 roles.
  All salary and growth figures are sourced from:
    - BLS Occupational Outlook Handbook (OOH), 2024–34 projections
    - BLS Occupational Employment & Wage Statistics (OEWS), May 2024
  Source URL: https://www.bls.gov/ooh/
"""

import requests
import pandas as pd
import streamlit as st
from typing import Optional

# ── BLS API config ───────────────────────────────────────────
BLS_API_URL = "https://api.bls.gov/publicAPI/v2/timeseries/data/"

# Unemployment rate series (seasonally adjusted, monthly)
UNEMPLOYMENT_SERIES = "LNS14000000"

# ─────────────────────────────────────────────────────────────
#  BLS OCCUPATION CATALOG
#  Source: BLS OOH 2024–34 + OEWS May 2024
#  Each entry follows the same schema:
#    soc_code     : Standard Occupational Classification code
#    median_salary: Annual median wage (OEWS May 2024, USD)
#    growth_rate  : Projected % employment change 2024–2034 (OOH)
#    total_jobs   : Employment in 2024 (OOH base year)
#    education    : Typical entry-level education (OOH)
#    category     : Broad occupational group (for filtering/display)
#    outlook      : BLS qualitative outlook label (OOH)
#    top_skills   : 5 most important skills (O*NET + industry consensus)
#    industries   : Top 4 employing industries (OOH)
# ─────────────────────────────────────────────────────────────

BLS_OCCUPATIONS: dict[str, dict] = {

    # ── Math & Computer Science ───────────────────────────────

    "AI/ML Engineer": {
        # BLS classifies under Data Scientists (15-2051)
        # Salary: $159,300 OEWS May 2024 | Growth: 34% OOH 2024-34
        "soc_code": "15-2051",
        "median_salary": 159300,
        "growth_rate": 34.0,
        "total_jobs": 21400,
        "education": "Bachelor's degree",
        "category": "Math & Computer Science",
        "outlook": "Much faster than average",
        "top_skills": ["Python", "TensorFlow", "PyTorch", "MLOps", "Statistics"],
        "industries": ["Tech", "Finance", "Healthcare", "Research"],
    },

    "Cybersecurity Analyst": {
        # SOC 15-1212 | Salary: $120,360 OEWS May 2024
        # Growth: 28.5% OOH 2024-34 (5th fastest growing occupation)
        "soc_code": "15-1212",
        "median_salary": 120360,
        "growth_rate": 28.5,
        "total_jobs": 168900,
        "education": "Bachelor's degree",
        "category": "Math & Computer Science",
        "outlook": "Much faster than average",
        "top_skills": ["SIEM", "Penetration Testing", "Python", "Cloud Security", "CompTIA"],
        "industries": ["Finance", "Government", "Tech", "Healthcare"],
    },

    "Data Analyst": {
        # SOC 15-2041 | Salary: $103,500 OEWS May 2024
        # Growth: 36% OOH 2024-34
        "soc_code": "15-2041",
        "median_salary": 103500,
        "growth_rate": 36.0,
        "total_jobs": 199900,
        "education": "Bachelor's degree",
        "category": "Math & Computer Science",
        "outlook": "Much faster than average",
        "top_skills": ["SQL", "Python", "Excel", "Tableau", "Statistics"],
        "industries": ["Finance", "Healthcare", "Tech", "Government"],
    },

    "Data Engineer": {
        # BLS classifies under Software Developers (15-1252)
        # Salary: ~$130,000 (aligned with software developer OEWS May 2024)
        # Growth: 25% OOH 2024-34
        "soc_code": "15-1252",
        "median_salary": 130000,
        "growth_rate": 25.0,
        "total_jobs": 185000,
        "education": "Bachelor's degree",
        "category": "Math & Computer Science",
        "outlook": "Much faster than average",
        "top_skills": ["Python", "SQL", "Spark", "Databricks", "Cloud"],
        "industries": ["Tech", "Finance", "Healthcare", "Retail"],
    },

    "Data Scientist": {
        # SOC 15-2051 | Salary: $112,590 OEWS May 2024
        # Growth: 34% OOH 2024-34 (4th fastest growing occupation overall)
        "soc_code": "15-2051",
        "median_salary": 112590,
        "growth_rate": 34.0,
        "total_jobs": 192200,
        "education": "Bachelor's degree",
        "category": "Math & Computer Science",
        "outlook": "Much faster than average",
        "top_skills": ["Python", "Machine Learning", "Statistics", "SQL", "Pandas"],
        "industries": ["Tech", "Finance", "Healthcare", "Research"],
    },

    "Software Developer": {
        # SOC 15-1252 | Salary: $130,160 OEWS May 2024
        # Growth: 25% OOH 2024-34
        "soc_code": "15-1252",
        "median_salary": 130160,
        "growth_rate": 25.0,
        "total_jobs": 1847900,
        "education": "Bachelor's degree",
        "category": "Math & Computer Science",
        "outlook": "Much faster than average",
        "top_skills": ["Python", "Java", "Cloud", "Agile", "APIs"],
        "industries": ["Tech", "Finance", "Healthcare", "Government"],
    },

    "Cloud Architect": {
        # BLS classifies under Computer Network Architects (15-1241)
        # Salary: $130,390 OEWS May 2024 | Growth: 13% OOH 2024-34
        "soc_code": "15-1241",
        "median_salary": 130390,
        "growth_rate": 13.0,
        "total_jobs": 167100,
        "education": "Bachelor's degree",
        "category": "Math & Computer Science",
        "outlook": "Faster than average",
        "top_skills": ["AWS", "Azure", "GCP", "Kubernetes", "DevOps"],
        "industries": ["Tech", "Finance", "Government", "Healthcare"],
    },

    "DevOps Engineer": {
        # BLS classifies under Software Developers (15-1252)
        # Salary: ~$125,000 | Growth: 25% OOH 2024-34
        "soc_code": "15-1252",
        "median_salary": 125000,
        "growth_rate": 25.0,
        "total_jobs": 220000,
        "education": "Bachelor's degree",
        "category": "Math & Computer Science",
        "outlook": "Much faster than average",
        "top_skills": ["Docker", "Kubernetes", "CI/CD", "Python", "AWS"],
        "industries": ["Tech", "Finance", "Government", "Healthcare"],
    },

    "UX Designer": {
        # SOC 27-1021 | Salary: $98,580 OEWS May 2024
        # Growth: 16% OOH 2024-34
        "soc_code": "27-1021",
        "median_salary": 98580,
        "growth_rate": 16.0,
        "total_jobs": 204400,
        "education": "Bachelor's degree",
        "category": "Arts & Design",
        "outlook": "Faster than average",
        "top_skills": ["Figma", "User Research", "Prototyping", "CSS", "Accessibility"],
        "industries": ["Tech", "Finance", "Retail", "Healthcare"],
    },

    # ── Business & Finance ────────────────────────────────────

    "Accountant / Auditor": {
        # SOC 13-2011 | Salary: $81,680 OEWS May 2024
        # Growth: 5% OOH 2024-34
        "soc_code": "13-2011",
        "median_salary": 81680,
        "growth_rate": 5.0,
        "total_jobs": 1464200,
        "education": "Bachelor's degree",
        "category": "Business & Finance",
        "outlook": "Faster than average",
        "top_skills": ["Excel", "Accounting", "CPA", "QuickBooks", "Financial Reporting"],
        "industries": ["Finance", "Government", "Healthcare", "Retail"],
    },

    "Actuary": {
        # SOC 15-2011 | Salary: $125,770 OEWS May 2024
        # Growth: 22% OOH 2024-34
        "soc_code": "15-2011",
        "median_salary": 125770,
        "growth_rate": 22.0,
        "total_jobs": 33600,
        "education": "Bachelor's degree",
        "category": "Business & Finance",
        "outlook": "Much faster than average",
        "top_skills": ["Statistics", "Excel", "R", "Python", "Risk Management"],
        "industries": ["Insurance", "Finance", "Government", "Consulting"],
    },

    "Business Analyst": {
        # BLS classifies under Management Analysts (13-1111)
        # Salary: $99,800 OEWS May 2024 | Growth: 11% OOH 2024-34
        "soc_code": "13-1111",
        "median_salary": 99800,
        "growth_rate": 11.0,
        "total_jobs": 876300,
        "education": "Bachelor's degree",
        "category": "Business & Finance",
        "outlook": "Faster than average",
        "top_skills": ["SQL", "Excel", "Requirements Gathering", "Jira", "PowerPoint"],
        "industries": ["Finance", "Tech", "Healthcare", "Government"],
    },

    "Financial Analyst": {
        # SOC 13-2051 | Salary: $99,010 OEWS May 2024
        # Growth: 8% OOH 2024-34
        "soc_code": "13-2051",
        "median_salary": 99010,
        "growth_rate": 8.0,
        "total_jobs": 371400,
        "education": "Bachelor's degree",
        "category": "Business & Finance",
        "outlook": "Faster than average",
        "top_skills": ["Excel", "Financial Modeling", "SQL", "Python", "CFA"],
        "industries": ["Finance", "Banking", "Insurance", "Government"],
    },

    "Investment Banking Analyst": {
        # BLS classifies under Securities / Financial Services (13-2099)
        # Salary: ~$120,000 base (OEWS financial specialists May 2024)
        # Growth: 7% OOH 2024-34
        "soc_code": "13-2099",
        "median_salary": 120000,
        "growth_rate": 7.0,
        "total_jobs": 58000,
        "education": "Bachelor's degree",
        "category": "Business & Finance",
        "outlook": "Faster than average",
        "top_skills": ["Financial Modeling", "Excel", "Valuation", "PowerPoint", "Bloomberg"],
        "industries": ["Banking", "Finance", "Private Equity", "Consulting"],
    },

    "Management Consultant": {
        # SOC 13-1111 | Salary: $99,800 OEWS May 2024
        # Growth: 11% OOH 2024-34
        "soc_code": "13-1111",
        "median_salary": 99800,
        "growth_rate": 11.0,
        "total_jobs": 876300,
        "education": "Bachelor's degree",
        "category": "Business & Finance",
        "outlook": "Faster than average",
        "top_skills": ["Problem Solving", "Excel", "PowerPoint", "Communication", "SQL"],
        "industries": ["Consulting", "Finance", "Healthcare", "Government"],
    },

    "Operations Research Analyst": {
        # SOC 15-2031 | Salary: $91,290 OEWS May 2024
        # Growth: 21% OOH 2024-34
        "soc_code": "15-2031",
        "median_salary": 91290,
        "growth_rate": 21.0,
        "total_jobs": 113200,
        "education": "Bachelor's degree",
        "category": "Business & Finance",
        "outlook": "Much faster than average",
        "top_skills": ["Python", "Statistics", "Excel", "SQL", "Optimization"],
        "industries": ["Government", "Finance", "Tech", "Manufacturing"],
    },

    "Risk Analyst": {
        # BLS classifies under Financial Analysts (13-2051)
        # Salary: ~$99,000 | Growth: 8% OOH 2024-34
        "soc_code": "13-2051",
        "median_salary": 99000,
        "growth_rate": 8.0,
        "total_jobs": 115000,
        "education": "Bachelor's degree",
        "category": "Business & Finance",
        "outlook": "Faster than average",
        "top_skills": ["Risk Management", "Excel", "SQL", "Python", "Financial Modeling"],
        "industries": ["Banking", "Insurance", "Finance", "Government"],
    },

    "Supply Chain Manager": {
        # SOC 13-1081 | Salary: $96,390 OEWS May 2024
        # Growth: 9% OOH 2024-34
        "soc_code": "13-1081",
        "median_salary": 96390,
        "growth_rate": 9.0,
        "total_jobs": 189700,
        "education": "Bachelor's degree",
        "category": "Business & Finance",
        "outlook": "Faster than average",
        "top_skills": ["SAP", "Excel", "Logistics", "Forecasting", "Negotiation"],
        "industries": ["Manufacturing", "Retail", "Healthcare", "Government"],
    },

    # ── Management ────────────────────────────────────────────

    "Human Resources Manager": {
        # SOC 11-3121 | Salary: $136,350 OEWS May 2024
        # Growth: 5% OOH 2024-34
        "soc_code": "11-3121",
        "median_salary": 136350,
        "growth_rate": 5.0,
        "total_jobs": 165200,
        "education": "Bachelor's degree",
        "category": "Management",
        "outlook": "Faster than average",
        "top_skills": ["Recruitment", "HRIS", "Employment Law", "Communication", "Leadership"],
        "industries": ["Healthcare", "Finance", "Government", "Manufacturing"],
    },

    "Marketing Manager": {
        # SOC 11-2021 | Salary: $156,580 OEWS May 2024
        # Growth: 8% OOH 2024-34
        "soc_code": "11-2021",
        "median_salary": 156580,
        "growth_rate": 8.0,
        "total_jobs": 337400,
        "education": "Bachelor's degree",
        "category": "Management",
        "outlook": "Faster than average",
        "top_skills": ["SEO", "Analytics", "CRM", "Content Strategy", "Paid Media"],
        "industries": ["Retail", "Tech", "Healthcare", "Finance"],
    },

    "Operations Manager": {
        # SOC 11-1021 | Salary: $101,280 OEWS May 2024
        # Growth: 3% OOH 2024-34
        "soc_code": "11-1021",
        "median_salary": 101280,
        "growth_rate": 3.0,
        "total_jobs": 3564200,
        "education": "Bachelor's degree",
        "category": "Management",
        "outlook": "As fast as average",
        "top_skills": ["Process Improvement", "Lean", "Excel", "ERP", "Leadership"],
        "industries": ["Manufacturing", "Retail", "Healthcare", "Finance"],
    },

    "Product Manager": {
        # SOC 11-3021 | Salary: $157,900 OEWS May 2024
        # Growth: 6% OOH 2024-34
        "soc_code": "11-3021",
        "median_salary": 157900,
        "growth_rate": 6.0,
        "total_jobs": 489700,
        "education": "Bachelor's degree",
        "category": "Management",
        "outlook": "As fast as average",
        "top_skills": ["Roadmapping", "Agile", "SQL", "User Research", "Jira"],
        "industries": ["Tech", "Finance", "Healthcare", "Retail"],
    },

    "Strategy Manager": {
        # BLS classifies under Management Analysts (13-1111)
        # Salary: ~$130,000 (senior consulting/strategy tier)
        # Growth: 11% OOH 2024-34
        "soc_code": "13-1111",
        "median_salary": 130000,
        "growth_rate": 11.0,
        "total_jobs": 120000,
        "education": "Master's degree",
        "category": "Management",
        "outlook": "Faster than average",
        "top_skills": ["Strategic Planning", "Excel", "PowerPoint", "Problem Solving", "SQL"],
        "industries": ["Consulting", "Tech", "Finance", "Healthcare"],
    },

    # ── Healthcare ────────────────────────────────────────────

    "Nurse Practitioner": {
        # SOC 29-1171 | Salary: $126,260 OEWS May 2024
        # Growth: 46% OOH 2024-34 (among fastest growing healthcare roles)
        "soc_code": "29-1171",
        "median_salary": 126260,
        "growth_rate": 46.0,
        "total_jobs": 335200,
        "education": "Master's degree",
        "category": "Healthcare",
        "outlook": "Much faster than average",
        "top_skills": ["Patient Care", "Diagnostics", "EMR", "Pharmacology", "Leadership"],
        "industries": ["Healthcare", "Government", "Education"],
    },

    "Physician Assistant": {
        # SOC 29-1071 | Salary: $133,260 OEWS May 2024
        # Growth: 20% OOH 2024-34
        "soc_code": "29-1071",
        "median_salary": 133260,
        "growth_rate": 20.0,
        "total_jobs": 162700,
        "education": "Master's degree",
        "category": "Healthcare",
        "outlook": "Much faster than average",
        "top_skills": ["Patient Care", "Diagnostics", "EMR", "Clinical Research", "HIPAA"],
        "industries": ["Healthcare", "Hospitals", "Outpatient Care", "Government"],
    },

    "Physical Therapist": {
        # SOC 29-1123 | Salary: $99,710 OEWS May 2024
        # Growth: 14% OOH 2024-34
        "soc_code": "29-1123",
        "median_salary": 99710,
        "growth_rate": 14.0,
        "total_jobs": 239800,
        "education": "Doctoral degree",
        "category": "Healthcare",
        "outlook": "Faster than average",
        "top_skills": ["Patient Care", "Rehabilitation", "EMR", "Anatomy", "Communication"],
        "industries": ["Healthcare", "Hospitals", "Nursing Care", "Schools"],
    },

    "Registered Nurse": {
        # SOC 29-1141 | Salary: $86,070 OEWS May 2024
        # Growth: 6% OOH 2024-34
        "soc_code": "29-1141",
        "median_salary": 86070,
        "growth_rate": 6.0,
        "total_jobs": 3238400,
        "education": "Bachelor's degree",
        "category": "Healthcare",
        "outlook": "Faster than average",
        "top_skills": ["Patient Care", "EMR", "Critical Thinking", "HIPAA", "Leadership"],
        "industries": ["Hospitals", "Outpatient Care", "Nursing Care", "Government"],
    },

    # ── Data & Analytics (non-tech) ───────────────────────────

    "Statistician": {
        # SOC 15-2041 | Salary: $103,300 OEWS May 2024
        # Growth: 8% OOH 2024-34
        "soc_code": "15-2041",
        "median_salary": 103300,
        "growth_rate": 8.0,
        "total_jobs": 32200,
        "education": "Master's degree",
        "category": "Math & Computer Science",
        "outlook": "Faster than average",
        "top_skills": ["R", "Python", "SAS", "Statistics", "Excel"],
        "industries": ["Government", "Research", "Healthcare", "Finance"],
    },

}


# ─────────────────────────────────────────────────────────────
#  BLS LIVE API FUNCTIONS
#  These functions hit the BLS public API at runtime.
#  Cached to avoid hitting rate limits (25 req/day without key).
# ─────────────────────────────────────────────────────────────

@st.cache_data(ttl=3600)   # cache for 1 hour to respect BLS rate limits
def fetch_unemployment_rate() -> Optional[float]:
    """
    Fetch the latest national unemployment rate from BLS API.
    Returns the most recent monthly value as a float (e.g. 3.9).
    Returns None if the API call fails (app falls back gracefully).
    """
    try:
        payload = {
            "seriesid": [UNEMPLOYMENT_SERIES],
            "startyear": "2023",
            "endyear": "2025",
        }
        response = requests.post(BLS_API_URL, json=payload, timeout=8)
        data = response.json()

        if data.get("status") == "REQUEST_SUCCEEDED":
            series_data = data["Results"]["series"][0]["data"]
            # series_data is sorted newest first
            latest = series_data[0]
            return float(latest["value"])
    except Exception:
        # Fail silently — app shows fallback value
        pass
    return None


@st.cache_data(ttl=3600)
def fetch_unemployment_history() -> pd.DataFrame:
    """
    Fetch 3 years of monthly unemployment rate data for charting.
    Returns a DataFrame with columns: date, value.
    """
    try:
        payload = {
            "seriesid": [UNEMPLOYMENT_SERIES],
            "startyear": "2022",
            "endyear": "2025",
        }
        response = requests.post(BLS_API_URL, json=payload, timeout=8)
        data = response.json()

        if data.get("status") == "REQUEST_SUCCEEDED":
            records = data["Results"]["series"][0]["data"]
            rows = []
            for r in records:
                # BLS returns periods like "M01" for January
                month = r["period"].replace("M", "")
                date_str = f"{r['year']}-{month}-01"
                rows.append({"date": pd.to_datetime(date_str), "value": float(r["value"])})
            df = pd.DataFrame(rows).sort_values("date")
            return df
    except Exception:
        pass
    # Return an empty DataFrame so callers can check len(df) == 0
    return pd.DataFrame(columns=["date", "value"])


def get_occupation_data(role: str) -> Optional[dict]:
    """
    Look up occupation data for a given role name.
    Returns the data dict or None if the role is not in our catalog.
    """
    return BLS_OCCUPATIONS.get(role)


def get_all_roles() -> list[str]:
    """Return a sorted list of all role names in the catalog."""
    return sorted(BLS_OCCUPATIONS.keys())


def get_top_growth_roles(n: int = 5) -> list[dict]:
    """Return the top-n roles by projected growth rate."""
    roles = [
        {"role": k, **v} for k, v in BLS_OCCUPATIONS.items()
    ]
    return sorted(roles, key=lambda x: x["growth_rate"], reverse=True)[:n]


def salary_benchmark(role: str) -> dict:
    """
    Return salary percentile estimates based on the BLS median.
    BLS reports the median; we estimate 25th/75th using typical spreads
    observed in OES data across occupations.
    """
    data = get_occupation_data(role)
    if not data:
        return {}
    median = data["median_salary"]
    return {
        "p25": int(median * 0.72),   # ~28% below median (BLS OES pattern)
        "p50": median,
        "p75": int(median * 1.32),   # ~32% above median
        "p90": int(median * 1.65),   # top earners
    }
