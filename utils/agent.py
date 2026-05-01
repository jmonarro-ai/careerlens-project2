"""
utils/agent.py
───────────────
The core Agentic AI loop for CareerLens.

This module implements a multi-step reasoning agent that:
  1. PARSES the user's career question / background
  2. DECIDES which data tools to call (BLS, Trends, salary)
  3. FETCHES the relevant data autonomously
  4. SYNTHESIZES a personalized, data-backed career report
  5. SUGGESTS follow-up actions

This is what makes the app "agentic" — the AI doesn't just
answer from memory. It reasons about what data it needs,
retrieves it from real sources, and grounds its advice in
actual labor market evidence.

Uses the Anthropic Claude API via the anthropic Python SDK.
"""

import os
import json
import anthropic
import streamlit as st

from utils.bls_api import (
    get_occupation_data,
    get_all_roles,
    salary_benchmark,
    BLS_OCCUPATIONS,
)
from utils.trends import get_skill_trend_summary


# ── Anthropic client ─────────────────────────────────────────
# Reads ANTHROPIC_API_KEY from environment (set in .env or shell)
_client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY", ""))


# ── Tool definitions for the agent ──────────────────────────
# These tools tell Claude WHAT it can call autonomously.
# Claude decides which tools to use based on the user's question.
AGENT_TOOLS = [
    {
        "name": "get_role_data",
        "description": (
            "Fetch detailed BLS labor market data for a specific job role. "
            "Returns median salary, growth rate, total jobs, required education, "
            "and top skills. Use this when the user asks about a specific career."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "role": {
                    "type": "string",
                    "description": f"The job role name. Must be one of: {', '.join(get_all_roles())}",
                }
            },
            "required": ["role"],
        },
    },
    {
        "name": "get_salary_percentiles",
        "description": (
            "Fetch salary percentile breakdown (P25, P50, P75, P90) for a role. "
            "Use this when the user asks about salary ranges or compensation."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "role": {
                    "type": "string",
                    "description": "The job role name to get salary data for.",
                }
            },
            "required": ["role"],
        },
    },
    {
        "name": "get_skill_trends",
        "description": (
            "Fetch Google Trends data for a list of skills to see which are "
            "growing in search interest. Use this when the user asks about "
            "which skills to learn or what's in demand."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "skills": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of 2–5 skill keywords to compare.",
                }
            },
            "required": ["skills"],
        },
    },
    {
        "name": "compare_roles",
        "description": (
            "Compare two job roles side-by-side on salary, growth, and outlook. "
            "Use this when the user is deciding between two career paths."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "role_a": {"type": "string", "description": "First role to compare."},
                "role_b": {"type": "string", "description": "Second role to compare."},
            },
            "required": ["role_a", "role_b"],
        },
    },
]


def _execute_tool(tool_name: str, tool_input: dict) -> str:
    """
    Execute a tool call requested by the agent and return the result as JSON.
    This is the 'action' step of the agentic loop.
    """
    if tool_name == "get_role_data":
        role = tool_input.get("role", "")
        data = get_occupation_data(role)
        if data:
            return json.dumps({"role": role, **data})
        return json.dumps({"error": f"Role '{role}' not found in database."})

    elif tool_name == "get_salary_percentiles":
        role = tool_input.get("role", "")
        data = salary_benchmark(role)
        if data:
            return json.dumps({"role": role, "salary_percentiles": data})
        return json.dumps({"error": f"No salary data for '{role}'."})

    elif tool_name == "get_skill_trends":
        skills = tool_input.get("skills", [])
        summary = get_skill_trend_summary(skills)
        return json.dumps({"skills_analyzed": skills, **summary})

    elif tool_name == "compare_roles":
        role_a = tool_input.get("role_a", "")
        role_b = tool_input.get("role_b", "")
        data_a = get_occupation_data(role_a) or {}
        data_b = get_occupation_data(role_b) or {}
        return json.dumps({
            role_a: data_a,
            role_b: data_b,
            "comparison": {
                "higher_salary": role_a if data_a.get("median_salary", 0) > data_b.get("median_salary", 0) else role_b,
                "higher_growth": role_a if data_a.get("growth_rate", 0) > data_b.get("growth_rate", 0) else role_b,
            },
        })

    return json.dumps({"error": f"Unknown tool: {tool_name}"})


def run_career_agent(
    user_message: str,
    conversation_history: list[dict],
    status_callback=None,
) -> tuple[str, list[dict]]:
    """
    Run the agentic reasoning loop for a career intelligence query.

    This implements an agentic loop:
      1. Send user message + history to Claude with tool definitions
      2. Claude decides if it needs data (calls a tool) or can answer directly
      3. If tool call: execute it, feed result back to Claude
      4. Claude synthesizes the data into a final answer
      5. Repeat until Claude produces a final text response

    Args:
        user_message         : The user's current question or input.
        conversation_history : List of prior messages in the conversation.
        status_callback      : Optional callable(str) for streaming status updates.

    Returns:
        Tuple of (final_response_text, updated_conversation_history)
    """

    # ── System prompt ─────────────────────────────────────────
    system_prompt = """You are CareerLens AI, an expert career intelligence agent powered by real U.S. Bureau of Labor Statistics (BLS) data, Google Trends, and occupational research.

Your job is to give personalized, data-backed career advice. You are NOT a generic chatbot — you have access to real tools that fetch live labor market data, and you should use them to ground every recommendation in evidence.

## How you work (agentic behavior):
1. PARSE the user's question and background carefully
2. IDENTIFY which roles, skills, or comparisons are relevant
3. CALL the appropriate tools to fetch real data
4. SYNTHESIZE a clear, data-backed, personalized answer
5. CITE the data you used (e.g., "According to BLS data, Data Analysts have a median salary of $103,500")

## Your response style:
- Lead with the most important insight
- Use specific numbers from the data, not vague claims
- Structure your response with clear sections when appropriate
- Be direct and actionable — tell the user exactly what to do next
- Keep responses focused and scannable (use bullet points for lists)
- Acknowledge uncertainty honestly when data is limited

## Available roles in your database:
""" + ", ".join(get_all_roles()) + """

## Important:
- Always use tools before answering role-specific questions
- If the user mentions a role not in your database, suggest the closest match
- Ground salary claims in actual BLS figures, not estimates
- When comparing roles, always call compare_roles tool first"""

    # ── Build message list ────────────────────────────────────
    messages = conversation_history + [{"role": "user", "content": user_message}]

    # ── Agentic loop ─────────────────────────────────────────
    # Claude may call multiple tools before delivering its final answer.
    # We loop until we get a final text response (stop_reason = "end_turn").
    max_iterations = 6      # safety cap to prevent infinite loops
    iteration = 0

    while iteration < max_iterations:
        iteration += 1

        if status_callback:
            status_callback(f"🤖 Agent reasoning... (step {iteration})")

        # ── Call Claude ───────────────────────────────────────
        response = _client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1500,
            system=system_prompt,
            tools=AGENT_TOOLS,
            messages=messages,
        )

        # ── Check stop reason ─────────────────────────────────
        if response.stop_reason == "end_turn":
            # Claude is done — extract the final text response
            final_text = ""
            for block in response.content:
                if hasattr(block, "text"):
                    final_text += block.text

            # Append assistant turn to history
            messages.append({
                "role": "assistant",
                "content": final_text,
            })
            return final_text, messages

        elif response.stop_reason == "tool_use":
            # Claude wants to call one or more tools
            # First, add Claude's response (with tool_use blocks) to history
            messages.append({
                "role": "assistant",
                "content": response.content,
            })

            # Execute each tool call and collect results
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    if status_callback:
                        status_callback(f"📊 Fetching data: {block.name}({block.input})")

                    result = _execute_tool(block.name, block.input)
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result,
                    })

            # Feed tool results back to Claude for the next iteration
            messages.append({
                "role": "user",
                "content": tool_results,
            })

        else:
            # Unexpected stop reason — break out and return what we have
            break

    # Fallback if loop exits without a final answer
    return (
        "I wasn't able to complete the analysis. Please try rephrasing your question.",
        messages,
    )
