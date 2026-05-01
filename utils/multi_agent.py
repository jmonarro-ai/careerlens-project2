"""
utils/multi_agent.py
─────────────────────
Multi-Agent Career Roadmap system for CareerLens Project 2.

Architecture (matches the architecture diagram):
─────────────────────────────────────────────────
  User Profile (resume + career goal)
         │
         ▼
  [PLANNER AGENT]
  Breaks the goal into ordered milestones.
  Returns a list of milestone dicts.
         │
         ├──► [SKILL GAP AGENT]   — compares resume skills vs O*NET role skills
         ├──► [SALARY AGENT]      — fetches BLS salary arc across career stages
         ├──► [TRENDS AGENT]      — checks which required skills are in demand
         └──► [LEARNING AGENT]    — recommends certs, courses, and timelines
                    │
                    ▼
           [SYNTHESIS AGENT]
           Assembles all sub-agent outputs into a
           coherent, ordered, personalized roadmap.

Each "agent" is a targeted Claude API call with a focused
system prompt. This is a sequential multi-agent pipeline
(not concurrent) — the planner runs first, then sub-agents
run in order, then synthesis combines everything.

This uses the same Anthropic SDK pattern as utils/agent.py
but with multiple specialized calls instead of one loop.
"""

import os
import json
import anthropic

from utils.bls_api import (
    get_occupation_data,
    get_all_roles,
    salary_benchmark,
    BLS_OCCUPATIONS,
)
from utils.trends import get_skill_trend_summary


# ── Anthropic client ──────────────────────────────────────────
# Uses the same env var as the rest of the app (set via export or .env)
_client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY", ""))

# ── Model used across all agents ──────────────────────────────
_MODEL = "claude-sonnet-4-20250514"

# ── Max tokens per agent call ─────────────────────────────────
# Planner and synthesis need more room; sub-agents are focused.
_TOKENS_PLANNER    = 1200
_TOKENS_SUB_AGENT  = 800
_TOKENS_SYNTHESIS  = 2000


# ─────────────────────────────────────────────────────────────
#  HELPER: safe JSON extraction from Claude response
# ─────────────────────────────────────────────────────────────

def _extract_text(response) -> str:
    """Pull the text content from a Claude API response object."""
    text = ""
    for block in response.content:
        if hasattr(block, "text"):
            text += block.text
    return text.strip()


def _parse_json_response(text: str) -> dict | list | None:
    """
    Attempt to parse JSON from a Claude response.
    Claude sometimes wraps JSON in markdown code fences — strip those first.
    Returns None if parsing fails.
    """
    # Strip markdown code fences if present
    cleaned = text.strip()
    if cleaned.startswith("```"):
        # Remove opening fence (```json or ```)
        cleaned = re.sub(r"^```[a-z]*\n?", "", cleaned, flags=re.MULTILINE)
        # Remove closing fence
        cleaned = cleaned.rstrip("`").strip()
    try:
        return json.loads(cleaned)
    except (json.JSONDecodeError, ValueError):
        return None


# We need re for _parse_json_response
import re


# ─────────────────────────────────────────────────────────────
#  AGENT 1: PLANNER AGENT
# ─────────────────────────────────────────────────────────────

def run_planner_agent(
    career_goal: str,
    user_profile: dict,
    status_callback=None,
) -> list[dict]:
    """
    Planner Agent: Breaks the career goal into 4–6 ordered milestones.

    Each milestone has:
      - title       : short milestone name
      - description : what the user needs to accomplish
      - duration    : estimated time (e.g. "3 months")
      - focus_areas : list of 2–3 key areas to focus on

    Args:
        career_goal  : Free-text goal e.g. "Become an AI/ML Engineer in 2 years"
        user_profile : Dict from resume_parser.parse_resume()
        status_callback : Optional callable(str) for UI status updates

    Returns:
        List of milestone dicts. Returns a default 3-milestone plan on failure.
    """
    if status_callback:
        status_callback("🧠 Planner agent is breaking down your goal into milestones...")

    detected_skills = user_profile.get("detected_skills", [])
    education = user_profile.get("education", "Not specified")
    years_exp = user_profile.get("years_exp", 0)

    system_prompt = """You are a career planning expert. Your job is to break a career goal 
into a realistic, ordered sequence of milestones. You receive the user's current background 
and their target goal, and you return ONLY a JSON array of milestones.

Rules:
- Return ONLY valid JSON — no prose, no markdown, no explanation.
- 4 to 6 milestones, ordered from first to last.
- Each milestone is an object with exactly these keys:
  "title" (string, 3-6 words), 
  "description" (string, 1-2 sentences),
  "duration" (string, e.g. "2-3 months"),
  "focus_areas" (array of 2-3 strings)
- Be specific to the user's actual background — skip milestones they've already completed.
- Be realistic about timeline given their current level."""

    user_message = f"""Career goal: {career_goal}

Current background:
- Detected skills: {', '.join(detected_skills) if detected_skills else 'None detected'}
- Education: {education}
- Years of experience: {years_exp if years_exp > 0 else 'Not specified'}

Create a personalized milestone roadmap. Return only the JSON array."""

    try:
        response = _client.messages.create(
            model=_MODEL,
            max_tokens=_TOKENS_PLANNER,
            system=system_prompt,
            messages=[{"role": "user", "content": user_message}],
        )
        text = _extract_text(response)
        milestones = _parse_json_response(text)

        # Validate that we got a list of dicts
        if isinstance(milestones, list) and len(milestones) > 0:
            return milestones

    except Exception:
        pass

    # Fallback: return a generic 3-milestone plan
    return [
        {
            "title": "Build foundational skills",
            "description": "Identify and fill the core technical gaps for your target role.",
            "duration": "2-3 months",
            "focus_areas": ["Core technical skills", "Online courses", "Projects"],
        },
        {
            "title": "Build practical experience",
            "description": "Apply skills through projects, internships, or freelance work.",
            "duration": "3-6 months",
            "focus_areas": ["Portfolio projects", "Networking", "Applications"],
        },
        {
            "title": "Land your target role",
            "description": "Apply strategically and negotiate your first offer.",
            "duration": "1-3 months",
            "focus_areas": ["Job applications", "Interview prep", "Salary negotiation"],
        },
    ]


# ─────────────────────────────────────────────────────────────
#  AGENT 2: SKILL GAP AGENT
# ─────────────────────────────────────────────────────────────

def run_skill_gap_agent(
    target_role: str,
    user_profile: dict,
    status_callback=None,
) -> dict:
    """
    Skill Gap Agent: Compares the user's detected skills against
    the skills required for the target role (from BLS/O*NET data).

    Returns:
        Dict with keys:
          - target_role       : str
          - required_skills   : list of skills the role needs
          - user_has          : list of skills the user already has
          - user_missing      : list of skills the user needs to acquire
          - match_pct         : int, 0–100 (percentage of required skills the user has)
          - priority_skills   : list of top 3 most important missing skills to focus on
    """
    if status_callback:
        status_callback(f"🔍 Skill gap agent analyzing your skills vs {target_role} requirements...")

    # Get role requirements from our BLS catalog
    role_data = get_occupation_data(target_role)

    # Find the closest matching role if exact match fails
    if not role_data:
        all_roles = get_all_roles()
        # Try case-insensitive partial match
        for role in all_roles:
            if target_role.lower() in role.lower() or role.lower() in target_role.lower():
                role_data = get_occupation_data(role)
                target_role = role
                break

    # Fallback if still no match
    if not role_data:
        return {
            "target_role": target_role,
            "required_skills": [],
            "user_has": [],
            "user_missing": [],
            "match_pct": 0,
            "priority_skills": [],
        }

    required_skills = role_data.get("top_skills", [])
    detected_skills = user_profile.get("detected_skills", [])

    # Normalize to lowercase for comparison
    detected_lower = [s.lower() for s in detected_skills]

    user_has = []
    user_missing = []

    for skill in required_skills:
        if skill.lower() in detected_lower:
            user_has.append(skill)
        else:
            user_missing.append(skill)

    # Calculate match percentage
    match_pct = int((len(user_has) / len(required_skills)) * 100) if required_skills else 0

    # Use Claude to identify the 3 most important missing skills to prioritize
    # This is a lightweight call — the real reasoning is in synthesis
    priority_skills = user_missing[:3]  # Default: first 3 missing

    if user_missing:
        try:
            system_prompt = """You are a career skills expert. Given a target role and a list of 
missing skills, return ONLY a JSON array of the 3 most important skills to learn first, 
ordered by importance. Return only the JSON array of strings, no prose."""

            user_message = f"""Target role: {target_role}
Missing skills: {', '.join(user_missing)}
User already has: {', '.join(user_has) if user_has else 'none of the required skills'}

Return a JSON array of the 3 most important missing skills to prioritize."""

            response = _client.messages.create(
                model=_MODEL,
                max_tokens=_TOKENS_SUB_AGENT,
                system=system_prompt,
                messages=[{"role": "user", "content": user_message}],
            )
            text = _extract_text(response)
            parsed = _parse_json_response(text)
            if isinstance(parsed, list) and len(parsed) > 0:
                priority_skills = parsed[:3]
        except Exception:
            pass  # Fall back to default

    return {
        "target_role": target_role,
        "required_skills": required_skills,
        "user_has": user_has,
        "user_missing": user_missing,
        "match_pct": match_pct,
        "priority_skills": priority_skills,
    }


# ─────────────────────────────────────────────────────────────
#  AGENT 3: SALARY AGENT
# ─────────────────────────────────────────────────────────────

def run_salary_agent(
    target_role: str,
    user_profile: dict,
    status_callback=None,
) -> dict:
    """
    Salary Agent: Fetches BLS salary data for the target role
    and projects a salary arc based on the user's experience level.

    Returns:
        Dict with keys:
          - target_role     : str
          - current_salary  : int — estimated starting salary given user's background
          - salary_arc      : list of dicts [{stage, salary, timeline}]
          - median_salary   : int — BLS median
          - percentiles     : dict — p25/p50/p75/p90
          - insight         : str — one-sentence salary insight
    """
    if status_callback:
        status_callback(f"💰 Salary agent fetching BLS compensation data for {target_role}...")

    role_data = get_occupation_data(target_role)

    # Try fuzzy match if exact fails
    if not role_data:
        for role in get_all_roles():
            if target_role.lower() in role.lower() or role.lower() in target_role.lower():
                role_data = get_occupation_data(role)
                target_role = role
                break

    if not role_data:
        return {
            "target_role": target_role,
            "current_salary": 0,
            "salary_arc": [],
            "median_salary": 0,
            "percentiles": {},
            "insight": "Salary data not available for this role.",
        }

    percentiles = salary_benchmark(target_role)
    years_exp = user_profile.get("years_exp", 0)

    # Estimate current salary entry point based on experience
    if years_exp == 0:
        current_salary = percentiles.get("p25", 0)
        entry_label = "Entry level (0–2 years)"
    elif years_exp <= 3:
        current_salary = int((percentiles.get("p25", 0) + percentiles.get("p50", 0)) / 2)
        entry_label = f"Early career ({years_exp} years exp)"
    elif years_exp <= 7:
        current_salary = percentiles.get("p50", 0)
        entry_label = f"Mid career ({years_exp} years exp)"
    else:
        current_salary = percentiles.get("p75", 0)
        entry_label = f"Senior level ({years_exp} years exp)"

    # Build a salary arc (3 stages)
    salary_arc = [
        {
            "stage": entry_label,
            "salary": current_salary,
            "timeline": "Now → Year 1",
        },
        {
            "stage": "Mid-career",
            "salary": percentiles.get("p50", 0),
            "timeline": "Year 2–4",
        },
        {
            "stage": "Senior / specialist",
            "salary": percentiles.get("p75", 0),
            "timeline": "Year 5+",
        },
    ]

    median = role_data.get("median_salary", 0)
    insight = (
        f"The median {target_role} earns ${median:,}/year. "
        f"Top 25% earn ${percentiles.get('p75', 0):,}+ with 4–6 years of experience."
    )

    return {
        "target_role": target_role,
        "current_salary": current_salary,
        "salary_arc": salary_arc,
        "median_salary": median,
        "percentiles": percentiles,
        "insight": insight,
    }


# ─────────────────────────────────────────────────────────────
#  AGENT 4: TRENDS AGENT
# ─────────────────────────────────────────────────────────────

def run_trends_agent(
    target_role: str,
    missing_skills: list[str],
    status_callback=None,
) -> dict:
    """
    Trends Agent: Checks Google Trends for the missing skills
    to identify which ones are actually in demand right now.

    This adds a real-time signal on top of the static BLS skill list —
    confirming whether the skills are actively searched / growing.

    Returns:
        Dict with keys:
          - skills_checked  : list of skills that were checked
          - top_skill       : str — highest-trending skill
          - scores          : dict — {skill: avg_score}
          - hot_skills      : list — skills with score > 50 (actively trending)
          - insight         : str — one-sentence summary
    """
    if status_callback:
        status_callback(f"📈 Trends agent checking real-time skill demand on Google Trends...")

    # Cap at 5 skills — Google Trends hard limit
    skills_to_check = missing_skills[:5] if missing_skills else []

    if not skills_to_check:
        return {
            "skills_checked": [],
            "top_skill": "N/A",
            "scores": {},
            "hot_skills": [],
            "insight": "No missing skills to check.",
        }

    summary = get_skill_trend_summary(skills_to_check)
    scores = summary.get("scores", {})
    top_skill = summary.get("top_skill", skills_to_check[0])

    hot_skills = [skill for skill, score in scores.items() if score > 50]

    if scores:
        insight = (
            f"'{top_skill}' is the most searched skill among your gaps. "
            f"{len(hot_skills)} of {len(skills_to_check)} missing skills are "
            f"actively trending on Google (score >50)."
        )
    else:
        insight = "Google Trends data temporarily unavailable — skill demand scores could not be fetched."

    return {
        "skills_checked": skills_to_check,
        "top_skill": top_skill,
        "scores": scores,
        "hot_skills": hot_skills,
        "insight": insight,
    }


# ─────────────────────────────────────────────────────────────
#  AGENT 5: LEARNING AGENT
# ─────────────────────────────────────────────────────────────

def run_learning_agent(
    target_role: str,
    priority_skills: list[str],
    education: str,
    status_callback=None,
) -> dict:
    """
    Learning Agent: Recommends specific certifications, courses,
    and a realistic timeline for acquiring the priority skills.

    Uses Claude's built-in knowledge (no external API call needed
    for this — Claude knows the major certifications and platforms).

    Returns:
        Dict with keys:
          - recommendations : list of dicts [{skill, resource, platform, est_time, cost}]
          - certifications  : list of relevant certifications for the role
          - total_est_time  : str — total estimated learning time
          - insight         : str — one-sentence learning path summary
    """
    if status_callback:
        status_callback(f"📚 Learning agent building your personalized study plan...")

    if not priority_skills:
        return {
            "recommendations": [],
            "certifications": [],
            "total_est_time": "N/A",
            "insight": "No priority skills identified.",
        }

    system_prompt = """You are a learning path expert. Given a target role and priority skills to learn,
return ONLY a JSON object with specific, actionable learning recommendations.

Return ONLY valid JSON with exactly these keys:
{
  "recommendations": [
    {
      "skill": "skill name",
      "resource": "specific course or resource name",
      "platform": "Coursera / Udemy / edX / YouTube / LinkedIn Learning / etc.",
      "est_time": "e.g. 4 weeks",
      "cost": "Free / ~$50 / ~$200 / etc."
    }
  ],
  "certifications": ["Certification Name 1", "Certification Name 2"],
  "total_est_time": "e.g. 4-6 months",
  "insight": "One sentence summary of the learning path"
}

Be specific — name actual courses, not generic advice. Include free options where possible."""

    user_message = f"""Target role: {target_role}
Priority skills to learn: {', '.join(priority_skills)}
Current education: {education}

Provide specific, actionable learning recommendations."""

    try:
        response = _client.messages.create(
            model=_MODEL,
            max_tokens=_TOKENS_SUB_AGENT,
            system=system_prompt,
            messages=[{"role": "user", "content": user_message}],
        )
        text = _extract_text(response)
        parsed = _parse_json_response(text)

        if isinstance(parsed, dict) and "recommendations" in parsed:
            return parsed

    except Exception:
        pass

    # Fallback response
    return {
        "recommendations": [
            {
                "skill": skill,
                "resource": f"Search '{skill} for beginners' on YouTube or Coursera",
                "platform": "YouTube / Coursera",
                "est_time": "2-4 weeks",
                "cost": "Free",
            }
            for skill in priority_skills
        ],
        "certifications": [],
        "total_est_time": f"{len(priority_skills) * 3} weeks",
        "insight": f"Focus on learning {', '.join(priority_skills[:2])} first to build momentum.",
    }


# ─────────────────────────────────────────────────────────────
#  AGENT 6: SYNTHESIS AGENT
# ─────────────────────────────────────────────────────────────

def run_synthesis_agent(
    career_goal: str,
    user_profile: dict,
    milestones: list[dict],
    skill_gap: dict,
    salary_data: dict,
    trends_data: dict,
    learning_data: dict,
    status_callback=None,
) -> dict:
    """
    Synthesis Agent: Takes all sub-agent outputs and assembles
    them into a coherent, personalized career roadmap narrative.

    Returns:
        Dict with keys:
          - executive_summary : str — 2-3 sentence overview
          - milestone_details : list — milestones enriched with skill/learning data
          - key_actions       : list of str — top 3 immediate next steps
          - timeline_total    : str — total estimated timeline
          - encouragement     : str — personalized closing message
    """
    if status_callback:
        status_callback("✨ Synthesis agent assembling your personalized roadmap...")

    system_prompt = """You are a senior career advisor synthesizing research from multiple data sources.
Create a personalized, actionable career roadmap narrative.

Return ONLY valid JSON with exactly these keys:
{
  "executive_summary": "2-3 sentence overview of the person's path and realistic timeline",
  "key_actions": ["action 1", "action 2", "action 3"],
  "timeline_total": "e.g. 12-18 months",
  "encouragement": "One personalized, specific, genuine closing sentence"
}

Be specific, cite the data, and be honest about timeline. Reference actual skills and numbers."""

    # Build the context for synthesis
    user_message = f"""Career Goal: {career_goal}

User Background:
- Skills detected: {', '.join(user_profile.get('detected_skills', [])) or 'none'}
- Education: {user_profile.get('education', 'not specified')}
- Years experience: {user_profile.get('years_exp', 0)}

Skill Gap Analysis:
- Target role: {skill_gap.get('target_role', 'Unknown')}
- Already has: {', '.join(skill_gap.get('user_has', [])) or 'none'}
- Needs to learn: {', '.join(skill_gap.get('user_missing', [])) or 'none'}
- Match: {skill_gap.get('match_pct', 0)}% of required skills

Salary Data:
- Starting salary estimate: ${salary_data.get('current_salary', 0):,}
- Median salary: ${salary_data.get('median_salary', 0):,}
- Salary insight: {salary_data.get('insight', '')}

Trends Data:
- Top trending missing skill: {trends_data.get('top_skill', 'N/A')}
- Trends insight: {trends_data.get('insight', '')}

Learning Plan:
- Total estimated learning time: {learning_data.get('total_est_time', 'Unknown')}
- Learning insight: {learning_data.get('insight', '')}

Milestones planned: {len(milestones)} milestones

Synthesize this into an executive summary, top 3 key actions, total timeline, and an encouragement."""

    try:
        response = _client.messages.create(
            model=_MODEL,
            max_tokens=_TOKENS_SYNTHESIS,
            system=system_prompt,
            messages=[{"role": "user", "content": user_message}],
        )
        text = _extract_text(response)
        parsed = _parse_json_response(text)

        if isinstance(parsed, dict) and "executive_summary" in parsed:
            return parsed

    except Exception:
        pass

    # Fallback synthesis
    target = skill_gap.get("target_role", "your target role")
    missing = skill_gap.get("user_missing", [])
    return {
        "executive_summary": (
            f"Based on your background, you are well-positioned to pursue {target}. "
            f"You'll need to develop {len(missing)} key skills: {', '.join(missing[:3])}. "
            f"With focused effort, this goal is achievable in {learning_data.get('total_est_time', '6-12 months')}."
        ),
        "key_actions": [
            f"Start learning {missing[0]}" if missing else "Review the role requirements",
            "Update your resume with new projects as you build skills",
            "Begin networking in your target industry on LinkedIn",
        ],
        "timeline_total": learning_data.get("total_est_time", "6-12 months"),
        "encouragement": (
            f"You already have {skill_gap.get('match_pct', 0)}% of the skills needed — "
            f"you're closer to {target} than you think."
        ),
    }


# ─────────────────────────────────────────────────────────────
#  MAIN ORCHESTRATOR — run the full pipeline
# ─────────────────────────────────────────────────────────────

def run_roadmap_pipeline(
    career_goal: str,
    user_profile: dict,
    target_role: str,
    status_callback=None,
) -> dict:
    """
    Orchestrates the full multi-agent pipeline in sequence:
      1. Planner Agent    → milestones
      2. Skill Gap Agent  → gap analysis
      3. Salary Agent     → compensation data
      4. Trends Agent     → real-time skill demand
      5. Learning Agent   → courses and certs
      6. Synthesis Agent  → final roadmap narrative

    Args:
        career_goal     : User's free-text career goal
        user_profile    : Dict from resume_parser.parse_resume()
        target_role     : The closest matching BLS role name
        status_callback : Optional callable(str) for UI progress updates

    Returns:
        A complete roadmap dict with all agent outputs plus synthesis.
        Always returns a valid dict — never raises an exception.
    """
    if status_callback:
        status_callback("🚀 Starting multi-agent career roadmap pipeline...")

    # ── Step 1: Planner ───────────────────────────────────────
    milestones = run_planner_agent(career_goal, user_profile, status_callback)

    # ── Step 2: Skill Gap ─────────────────────────────────────
    skill_gap = run_skill_gap_agent(target_role, user_profile, status_callback)

    # ── Step 3: Salary ────────────────────────────────────────
    salary_data = run_salary_agent(target_role, user_profile, status_callback)

    # ── Step 4: Trends ────────────────────────────────────────
    # Use missing skills as input to trends check
    missing_skills = skill_gap.get("user_missing", [])
    trends_data = run_trends_agent(target_role, missing_skills, status_callback)

    # ── Step 5: Learning ──────────────────────────────────────
    priority_skills = skill_gap.get("priority_skills", missing_skills[:3])
    education = user_profile.get("education", "Bachelor's degree")
    learning_data = run_learning_agent(target_role, priority_skills, education, status_callback)

    # ── Step 6: Synthesis ─────────────────────────────────────
    synthesis = run_synthesis_agent(
        career_goal, user_profile, milestones,
        skill_gap, salary_data, trends_data, learning_data,
        status_callback,
    )

    if status_callback:
        status_callback("✅ Roadmap complete!")

    # ── Return complete pipeline output ───────────────────────
    return {
        "career_goal": career_goal,
        "target_role": target_role,
        "milestones": milestones,
        "skill_gap": skill_gap,
        "salary_data": salary_data,
        "trends_data": trends_data,
        "learning_data": learning_data,
        "synthesis": synthesis,
    }
