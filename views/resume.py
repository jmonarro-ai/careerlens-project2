"""
views/resume.py
────────────────
Resume Analyzer page — Page 5 of CareerLens (Project 2).

What this page does:
  1. User uploads their resume as a PDF
  2. The app extracts text and detects skills using resume_parser
  3. Shows the user a skill inventory (what they have)
  4. Stores the parsed profile in session_state so the
     Career Roadmap page (Page 6) can use it immediately

This page does NOT run any Claude API calls — all processing
is local (pypdf + regex). The AI calls happen on Page 6.

The parsed profile is stored in:
  st.session_state["resume_profile"]

So the user only uploads once — the roadmap page reads from
session state, not re-parsing the file.
"""

import streamlit as st

from components.kpi_card import kpi_card, section_header
from utils.resume_parser import parse_resume, SKILL_VOCABULARY


def render_resume():
    """Render the Resume Analyzer page."""

    st.markdown("""
        <h2 style="margin-bottom:0.2rem;">📄 Resume Analyzer</h2>
        <p style="color:#8b949e; margin-bottom:1rem;">
            Upload your resume to extract your current skills, education, and experience.
            CareerLens will build your profile and use it to generate a
            <strong>personalized career roadmap</strong> on the next page.
        </p>
    """, unsafe_allow_html=True)

    # ── Info banner ───────────────────────────────────────────
    st.markdown("""
        <div class="info-banner">
            📋 Your resume is <strong>processed locally</strong> — text is extracted on-server
            and never stored permanently. Only your detected skills and education level
            are carried to the Roadmap page.
        </div>
    """, unsafe_allow_html=True)

    # ── File uploader ─────────────────────────────────────────
    section_header("📤", "Upload Your Resume")

    uploaded_file = st.file_uploader(
        "Choose a PDF file",
        type=["pdf"],
        help="Must be a text-based PDF. Scanned image PDFs cannot be parsed.",
        label_visibility="collapsed",
    )

    # ── If a file is already parsed, show a success note ──────
    if st.session_state.get("resume_profile") and not uploaded_file:
        existing = st.session_state["resume_profile"]
        st.markdown(f"""
            <div style="background:rgba(63,185,80,0.08); border:1px solid rgba(63,185,80,0.3);
                        border-radius:8px; padding:0.8rem 1rem; margin-bottom:1rem;
                        font-size:0.88rem; color:#3fb950;">
                ✅ Resume already loaded — <strong>{existing.get('skill_count', 0)} skills detected</strong>.
                Upload a new file to replace it, or go to
                <em>🗺️ Career Roadmap</em> to generate your plan.
            </div>
        """, unsafe_allow_html=True)

    # ── Parse and display when a file is uploaded ─────────────
    if uploaded_file is not None:
        with st.spinner("Parsing resume..."):
            pdf_bytes = uploaded_file.read()
            profile = parse_resume(pdf_bytes)

        # ── Handle parse failure ──────────────────────────────
        if not profile["parse_success"]:
            st.error(profile["error"])
            st.markdown("""
                <div style="font-size:0.85rem; color:#8b949e; margin-top:0.5rem;">
                    <strong>Tip:</strong> If your resume is a scanned document, try:
                    <ol style="margin-top:0.3rem; padding-left:1.2rem;">
                        <li>Copy-pasting the text from your PDF into a Word doc and saving as PDF</li>
                        <li>Using Google Docs → File → Download → PDF to create a text-based PDF</li>
                    </ol>
                </div>
            """, unsafe_allow_html=True)
            return

        # ── Store profile in session state ────────────────────
        # This makes the profile available on the Roadmap page
        st.session_state["resume_profile"] = profile

        # ── Success header ────────────────────────────────────
        st.markdown("""
            <div style="background:rgba(63,185,80,0.08); border:1px solid rgba(63,185,80,0.3);
                        border-radius:8px; padding:0.8rem 1rem; margin-bottom:1.5rem;
                        font-size:0.88rem; color:#3fb950;">
                ✅ Resume parsed successfully!
            </div>
        """, unsafe_allow_html=True)

        # ── KPI row ───────────────────────────────────────────
        section_header("📊", "Your Profile At a Glance")

        c1, c2, c3 = st.columns(3)
        with c1:
            kpi_card(
                "Skills Detected",
                str(profile["skill_count"]),
                "From resume keyword scan",
                "blue",
            )
        with c2:
            kpi_card(
                "Education Level",
                profile["education"],
                "Highest detected",
                "green",
            )
        with c3:
            years = profile["years_exp"]
            kpi_card(
                "Years of Experience",
                f"{years} yrs" if years > 0 else "Not found",
                "From resume text",
                "amber",
            )

        st.markdown("<br>", unsafe_allow_html=True)

        # ── Two-column layout: skills left, raw text right ────
        skills_col, text_col = st.columns([1, 1])

        with skills_col:
            section_header("🛠️", "Detected Skills")

            detected = profile["detected_skills"]
            if detected:
                # Group skills into rows of 3 for a tag-style display
                for i in range(0, len(detected), 3):
                    row = detected[i:i+3]
                    cols = st.columns(len(row))
                    for j, skill in enumerate(row):
                        # Alternate accent colors for visual interest
                        accents = ["#58a6ff", "#3fb950", "#d29922", "#bc8cff", "#f85149"]
                        color = accents[i % len(accents)]
                        with cols[j]:
                            st.markdown(f"""
                                <div style="background:#1c2333; border:1px solid #30363d;
                                            border-left:3px solid {color}; border-radius:6px;
                                            padding:0.35rem 0.6rem; font-size:0.8rem;
                                            margin-bottom:0.4rem; text-align:center;">
                                    {skill}
                                </div>
                            """, unsafe_allow_html=True)
            else:
                st.markdown("""
                    <div style="color:#8b949e; font-size:0.85rem; padding:0.5rem 0;">
                        No skills from our vocabulary were detected.<br>
                        Your resume may use different terminology — the roadmap will
                        still work based on your stated goal.
                    </div>
                """, unsafe_allow_html=True)

            # ── Skills not detected ───────────────────────────
            st.markdown("<br>", unsafe_allow_html=True)
            with st.expander("📋 Full Skill Vocabulary (skills we scan for)"):
                st.markdown(
                    ", ".join(f"`{s}`" for s in SKILL_VOCABULARY),
                    unsafe_allow_html=False,
                )
                st.caption(
                    "If you have a skill that isn't in this list, it won't be auto-detected, "
                    "but you can mention it when describing your career goal on the Roadmap page."
                )

        with text_col:
            section_header("📝", "Extracted Resume Text")
            raw = profile["raw_text"]
            # Show a preview — first 1200 chars
            preview = raw[:1200] + ("..." if len(raw) > 1200 else "")
            st.markdown(f"""
                <div style="background:#1c2333; border:1px solid #30363d; border-radius:8px;
                            padding:1rem; font-size:0.78rem; color:#8b949e; line-height:1.6;
                            max-height:380px; overflow-y:auto; font-family:'DM Mono', monospace;
                            white-space:pre-wrap; word-break:break-word;">
{preview}
                </div>
            """, unsafe_allow_html=True)
            st.caption(f"Showing first 1,200 of {len(raw):,} characters extracted.")

        st.markdown("<br>", unsafe_allow_html=True)

        # ── Next step CTA ──────────────────────────────────────
        section_header("🗺️", "Next Step")
        st.markdown("""
            <div style="background:#1c2333; border:1px solid #30363d;
                        border-left:4px solid #58a6ff; border-radius:8px;
                        padding:1rem 1.2rem; font-size:0.9rem; line-height:1.7;">
                Your profile is saved. Head to the
                <strong style="color:#58a6ff;">🗺️ Career Roadmap</strong> page
                in the sidebar to enter your career goal and generate your
                personalized multi-agent roadmap.
            </div>
        """, unsafe_allow_html=True)

    else:
        # ── Empty state — no file uploaded yet ────────────────
        st.markdown("""
            <div style="background:#1c2333; border:1px dashed #30363d; border-radius:10px;
                        padding:2.5rem; text-align:center; color:#8b949e; margin-top:1rem;">
                <div style="font-size:2rem; margin-bottom:0.8rem;">📄</div>
                <div style="font-size:0.95rem; font-weight:500; margin-bottom:0.4rem;
                            color:#e6edf3;">Upload your resume to get started</div>
                <div style="font-size:0.83rem; line-height:1.6;">
                    Accepted format: PDF (text-based, not scanned)<br>
                    CareerLens will extract your skills and build your profile automatically.
                </div>
            </div>
        """, unsafe_allow_html=True)

        # ── What to expect section ────────────────────────────
        st.markdown("<br>", unsafe_allow_html=True)
        section_header("ℹ️", "What Happens After Upload")

        step1, step2, step3 = st.columns(3)

        with step1:
            st.markdown("""
            <div class="kpi-card kpi-blue" style="text-align:left; min-height:130px;">
                <div style="font-size:1.4rem; margin-bottom:0.5rem;">1️⃣</div>
                <div style="font-weight:600; margin-bottom:0.3rem; font-size:0.9rem;">
                    Skill Extraction
                </div>
                <div style="font-size:0.8rem; color:#8b949e; line-height:1.5;">
                    We scan your resume for 60+ skills across tech, business, data, and more.
                </div>
            </div>
            """, unsafe_allow_html=True)

        with step2:
            st.markdown("""
            <div class="kpi-card kpi-green" style="text-align:left; min-height:130px;">
                <div style="font-size:1.4rem; margin-bottom:0.5rem;">2️⃣</div>
                <div style="font-weight:600; margin-bottom:0.3rem; font-size:0.9rem;">
                    Profile Building
                </div>
                <div style="font-size:0.8rem; color:#8b949e; line-height:1.5;">
                    Education, experience level, and skill count are summarized automatically.
                </div>
            </div>
            """, unsafe_allow_html=True)

        with step3:
            st.markdown("""
            <div class="kpi-card kpi-purple" style="text-align:left; min-height:130px;">
                <div style="font-size:1.4rem; margin-bottom:0.5rem;">3️⃣</div>
                <div style="font-weight:600; margin-bottom:0.3rem; font-size:0.9rem;">
                    Roadmap Ready
                </div>
                <div style="font-size:0.8rem; color:#8b949e; line-height:1.5;">
                    Your profile feeds the multi-agent roadmap system on the next page.
                </div>
            </div>
            """, unsafe_allow_html=True)
