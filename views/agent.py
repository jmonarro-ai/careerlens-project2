"""
pages/agent.py
───────────────
AI Career Agent page — the core agentic experience.

The user can:
  1. Describe their background (major, skills, experience)
  2. Ask career questions in natural language
  3. Watch the agent fetch real data autonomously
  4. Receive a personalized, data-backed career analysis

The agent uses Claude's tool_use API to call BLS data,
salary benchmarks, and Google Trends in a reasoning loop.
This is what makes the app genuinely "agentic" vs. a chatbot.
"""

import streamlit as st
from utils.agent import run_career_agent
from utils.bls_api import get_all_roles
from components.kpi_card import section_header


# ── Example prompts shown to new users ───────────────────────
EXAMPLE_PROMPTS = [
    "I'm a business student with Excel and SQL skills. What career should I target?",
    "Compare Data Analyst vs Financial Analyst — which is better for someone who likes numbers?",
    "What skills should I learn to break into AI/ML engineering?",
    "I'm graduating with an MBA. What role has the best salary growth potential?",
    "Is Product Manager or Marketing Manager a better long-term career path?",
]


def render_agent():
    """Render the AI Career Agent page."""

    st.markdown("""
        <h2 style="margin-bottom:0.2rem;">🤖 AI Career Agent</h2>
        <p style="color:#8b949e; margin-bottom:0.5rem;">
            Ask anything about your career. The agent fetches <strong>real labor market data</strong>
            from BLS, Google Trends, and salary databases — then reasons over it to give you
            a personalized, evidence-backed answer.
        </p>
    """, unsafe_allow_html=True)

    # ── How it works callout ──────────────────────────────────
    with st.expander("ℹ️ How the Agent Works (Agentic AI)"):
        st.markdown("""
        This is not a simple chatbot. The AI uses a **multi-step reasoning loop**:

        1. **Parse** — reads your question and identifies relevant roles/skills
        2. **Decide** — autonomously chooses which data tools to call
        3. **Fetch** — retrieves real BLS salary data, job growth projections, or Google Trends
        4. **Synthesize** — combines all data into a coherent, personalized answer
        5. **Suggest** — recommends specific next steps based on your situation

        This is the core of **agentic AI**: the model takes actions in the world (tool calls)
        rather than just generating text from memory.
        """)

    st.divider()

    # ── Session state init ────────────────────────────────────
    # We store conversation history so the agent has full context
    if "conversation_history" not in st.session_state:
        st.session_state.conversation_history = []
    if "display_messages" not in st.session_state:
        st.session_state.display_messages = []
    if "agent_thinking" not in st.session_state:
        st.session_state.agent_thinking = False

    # ── Two-column layout: chat left, context right ───────────
    chat_col, ctx_col = st.columns([2, 1])

    with ctx_col:
        # ── Example prompts ───────────────────────────────────
        section_header("💡", "Example Questions")
        for prompt in EXAMPLE_PROMPTS:
            if st.button(prompt, key=f"ex_{prompt[:20]}", use_container_width=True):
                st.session_state.pending_prompt = prompt

        st.markdown("<br>", unsafe_allow_html=True)

        # ── Available roles ───────────────────────────────────
        section_header("📋", "Roles in Database")
        roles = get_all_roles()
        for role in roles:
            st.markdown(f"""
                <div style="font-size:0.8rem; color:#8b949e; padding:2px 0;">• {role}</div>
            """, unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        # ── Reset button ──────────────────────────────────────
        if st.button("🗑️ Clear Conversation", use_container_width=True):
            st.session_state.conversation_history = []
            st.session_state.display_messages = []
            st.rerun()

    with chat_col:
        # ── Display conversation history ──────────────────────
        if not st.session_state.display_messages:
            # Welcome message
            st.markdown("""
                <div class="agent-msg">
                    👋 <strong>Hi! I'm the CareerLens AI Career Agent.</strong><br><br>
                    I have access to real U.S. Bureau of Labor Statistics data, salary benchmarks,
                    and Google Trends for skills. Tell me about your background — your major, skills,
                    and experience — and ask me anything about career paths, salaries, or what to learn next.
                    <br><br>
                    <em>Try one of the example questions on the right, or type your own below.</em>
                </div>
            """, unsafe_allow_html=True)
        else:
            for msg in st.session_state.display_messages:
                if msg["role"] == "user":
                    st.markdown(f"""
                        <div class="user-msg">
                            <strong style="color:#3fb950;">You</strong><br>{msg["content"]}
                        </div>
                    """, unsafe_allow_html=True)
                else:
                    # Convert newlines to <br> for HTML display
                    content = msg["content"].replace("\n", "<br>")
                    st.markdown(f"""
                        <div class="agent-msg">
                            <strong style="color:#58a6ff;">CareerLens AI</strong><br><br>{content}
                        </div>
                    """, unsafe_allow_html=True)

        # ── Input area ────────────────────────────────────────
        st.markdown("<br>", unsafe_allow_html=True)

        user_input = st.text_area(
            "Your message",
            value=st.session_state.pop("pending_prompt", ""),
            placeholder="e.g. I'm a business student with Excel and Python skills. What career should I pursue?",
            height=100,
            key="user_input",
            label_visibility="collapsed",
        )

        send_col, _ = st.columns([1, 3])
        with send_col:
            send_clicked = st.button("Send ➤", use_container_width=True, type="primary")

        # ── Handle send ───────────────────────────────────────
        if send_clicked and user_input.strip():
            # Add user message to display history
            st.session_state.display_messages.append({
                "role": "user",
                "content": user_input.strip(),
            })

            # Run the agentic reasoning loop
            with st.spinner("Agent is reasoning and fetching data..."):
                status_placeholder = st.empty()

                def update_status(msg: str):
                    status_placeholder.markdown(
                        f'<div class="info-banner">{msg}</div>',
                        unsafe_allow_html=True,
                    )

                try:
                    response, updated_history = run_career_agent(
                        user_message=user_input.strip(),
                        conversation_history=st.session_state.conversation_history,
                        status_callback=update_status,
                    )

                    # Update histories
                    st.session_state.conversation_history = updated_history
                    st.session_state.display_messages.append({
                        "role": "assistant",
                        "content": response,
                    })

                    status_placeholder.empty()

                except Exception as e:
                    error_msg = str(e)
                    if "api_key" in error_msg.lower() or "authentication" in error_msg.lower():
                        response = (
                            "⚠️ **API Key Missing** — Please add your Anthropic API key to the `.env` file. "
                            "See the README for setup instructions."
                        )
                    else:
                        response = f"⚠️ Agent error: {error_msg}. Please try again."

                    st.session_state.display_messages.append({
                        "role": "assistant",
                        "content": response,
                    })
                    status_placeholder.empty()

            st.rerun()
