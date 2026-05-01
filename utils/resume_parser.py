"""
utils/resume_parser.py
───────────────────────
Handles resume ingestion for the CareerLens Project 2 features.

Responsibilities:
  1. Extract raw text from an uploaded PDF resume using pypdf.
  2. Parse that text to identify skills the user already has,
     by matching against a known skill vocabulary.
  3. Return a structured user profile dict that the multi-agent
     system can reason over.

No external AI call is made here — this is pure text processing.
The heavy reasoning (gap analysis, roadmap planning) happens in
utils/multi_agent.py using the Claude API.

Dependency: pypdf  (pip install pypdf)
"""

import io
import re
from typing import Optional

# pypdf is the modern successor to PyPDF2
try:
    from pypdf import PdfReader
    PYPDF_AVAILABLE = True
except ImportError:
    PYPDF_AVAILABLE = False


# ── Master skill vocabulary ───────────────────────────────────
# This is the union of all top_skills across every role in
# BLS_OCCUPATIONS, plus common adjacent skills we want to detect.
# Matching is case-insensitive substring search against resume text.
SKILL_VOCABULARY: list[str] = [
    # Data & Analytics
    "SQL", "Python", "R", "Excel", "Tableau", "Power BI", "Statistics",
    "Machine Learning", "Deep Learning", "TensorFlow", "PyTorch", "Pandas",
    "NumPy", "Spark", "Hadoop", "Databricks", "dbt", "Looker", "SAS",

    # Software Engineering
    "Java", "JavaScript", "TypeScript", "C++", "C#", "Go", "Rust", "Scala",
    "React", "Node.js", "Django", "FastAPI", "Docker", "Kubernetes",
    "Cloud", "AWS", "Azure", "GCP", "APIs", "Git", "Agile", "DevOps",
    "CI/CD", "Microservices", "REST",

    # AI / ML Ops
    "MLOps", "LangChain", "RAG", "LLM", "Prompt Engineering", "Hugging Face",
    "OpenAI", "Vector Database", "Pinecone", "Weaviate",

    # Business & Finance
    "Financial Modeling", "Forecasting", "Valuation", "CFA", "CPA",
    "Accounting", "Budgeting", "Risk Management", "Bloomberg", "QuickBooks",
    "SAP", "ERP", "Supply Chain", "Procurement", "Logistics",

    # Management & Strategy
    "Project Management", "PMP", "Scrum", "Kanban", "Jira", "Confluence",
    "Leadership", "Strategy", "Consulting", "Business Development",
    "Stakeholder Management", "Six Sigma", "Lean", "Process Improvement",

    # Marketing & Design
    "SEO", "SEM", "Google Analytics", "CRM", "Salesforce", "HubSpot",
    "Content Strategy", "Paid Media", "Social Media", "Figma", "Sketch",
    "User Research", "UX", "Prototyping", "Accessibility", "CSS",

    # Healthcare
    "Patient Care", "EMR", "Epic", "Pharmacology", "Diagnostics", "HIPAA",
    "Clinical Research", "ICD-10",

    # Cybersecurity
    "SIEM", "Penetration Testing", "Cloud Security", "CompTIA",
    "CISSP", "Networking", "Firewall", "SOC",

    # Soft skills (detectable from resume text)
    "Communication", "Presentation", "PowerPoint", "Problem Solving",
    "Negotiation", "Collaboration", "Cross-functional",
]

# ── Education keyword mapping ─────────────────────────────────
# Maps resume text patterns to a normalized education level.
EDUCATION_KEYWORDS: dict[str, str] = {
    "ph.d": "Doctorate",
    "phd": "Doctorate",
    "doctor": "Doctorate",
    "master": "Master's degree",
    "m.s.": "Master's degree",
    "m.b.a": "Master's degree",
    "mba": "Master's degree",
    "bachelor": "Bachelor's degree",
    "b.s.": "Bachelor's degree",
    "b.a.": "Bachelor's degree",
    "b.b.a": "Bachelor's degree",
    "associate": "Associate's degree",
    "high school": "High school diploma",
    "ged": "High school diploma",
    "bootcamp": "Bootcamp / certificate",
    "certificate": "Bootcamp / certificate",
}

# ── Years of experience pattern ───────────────────────────────
# Looks for phrases like "5 years", "3+ years", "two years"
_YEARS_PATTERN = re.compile(
    r"(\d+)\+?\s*(?:to\s*\d+\s*)?years?(?:\s+of)?\s+(?:experience|exp)",
    re.IGNORECASE,
)
_WORD_NUMBERS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
}


def extract_text_from_pdf(pdf_bytes: bytes) -> str:
    """
    Extract all text from a PDF given its raw bytes.

    Args:
        pdf_bytes: Raw bytes of the uploaded PDF file.

    Returns:
        A single string with all extracted text, pages joined by newlines.
        Returns empty string if extraction fails or pypdf is not installed.
    """
    if not PYPDF_AVAILABLE:
        return ""

    try:
        reader = PdfReader(io.BytesIO(pdf_bytes))
        pages_text = []
        for page in reader.pages:
            text = page.extract_text()
            if text:
                pages_text.append(text)
        return "\n".join(pages_text)
    except Exception:
        return ""


def parse_skills_from_text(text: str) -> list[str]:
    """
    Scan resume text and return a list of detected skills.
    Matching is case-insensitive. Skills are returned in the
    canonical casing defined in SKILL_VOCABULARY.

    Args:
        text: Raw resume text (from extract_text_from_pdf).

    Returns:
        Sorted list of detected skill names (no duplicates).
    """
    if not text:
        return []

    text_lower = text.lower()
    found: list[str] = []

    for skill in SKILL_VOCABULARY:
        # Use word-boundary-aware matching to avoid false positives
        # e.g. "R" should not match inside "Research"
        pattern = r"\b" + re.escape(skill.lower()) + r"\b"
        if re.search(pattern, text_lower):
            found.append(skill)

    return sorted(set(found))


def detect_education_level(text: str) -> str:
    """
    Detect the highest education level mentioned in the resume text.

    Returns:
        A normalized education string, e.g. "Master's degree".
        Defaults to "Not specified" if nothing is detected.
    """
    text_lower = text.lower()
    # Check in order from highest to lowest degree
    priority_order = [
        "ph.d", "phd", "doctor",
        "master", "m.s.", "m.b.a", "mba",
        "bachelor", "b.s.", "b.a.", "b.b.a",
        "associate",
        "bootcamp", "certificate",
        "high school", "ged",
    ]
    for keyword in priority_order:
        if keyword in text_lower:
            return EDUCATION_KEYWORDS[keyword]
    return "Not specified"


def estimate_years_experience(text: str) -> int:
    """
    Estimate total years of experience from resume text.
    Looks for explicit "X years of experience" phrases.
    Returns the maximum found (assumes the largest number is total career).
    Returns 0 if no explicit mention is found.
    """
    matches = _YEARS_PATTERN.findall(text)
    if not matches:
        return 0
    return max(int(m) for m in matches)


def parse_resume(pdf_bytes: bytes) -> dict:
    """
    Main entry point. Given raw PDF bytes, returns a structured
    user profile dict ready for the multi-agent system.

    Returns a dict with keys:
        raw_text       : str   — full extracted text (for Claude to read)
        detected_skills: list  — skills found via keyword matching
        education      : str   — highest detected education level
        years_exp      : int   — estimated years of experience (0 if unknown)
        skill_count    : int   — number of detected skills
        parse_success  : bool  — False if text extraction completely failed
        error          : str   — error message if parse_success is False
    """
    # Step 1: Extract text
    raw_text = extract_text_from_pdf(pdf_bytes)

    if not raw_text.strip():
        return {
            "raw_text": "",
            "detected_skills": [],
            "education": "Not specified",
            "years_exp": 0,
            "skill_count": 0,
            "parse_success": False,
            "error": (
                "Could not extract text from this PDF. "
                "Make sure it is a text-based PDF (not a scanned image). "
                "Try copying text from the PDF manually — if you cannot select text, "
                "it is a scanned document and requires OCR."
            ),
        }

    # Step 2: Parse skills
    detected_skills = parse_skills_from_text(raw_text)

    # Step 3: Detect education
    education = detect_education_level(raw_text)

    # Step 4: Estimate experience
    years_exp = estimate_years_experience(raw_text)

    return {
        "raw_text": raw_text,
        "detected_skills": detected_skills,
        "education": education,
        "years_exp": years_exp,
        "skill_count": len(detected_skills),
        "parse_success": True,
        "error": "",
    }
