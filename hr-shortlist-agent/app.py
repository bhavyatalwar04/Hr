"""TalentIQ — HR Resume & LinkedIn Shortlisting Agent (Streamlit UI)."""

import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dotenv import load_dotenv

# Ensure project root is on path
sys.path.insert(0, str(Path(__file__).parent))
load_dotenv()

from models.schemas import (
    ShortlistReport, CandidateScorecard, RecommendationEnum, DimensionScore,
)
from models.rubric import DEFAULT_WEIGHTS, DIMENSION_LABELS, HIRE_THRESHOLD, HOLD_THRESHOLD
from agents.jd_parser import parse_jd
from agents.resume_parser import parse_resume, parse_resumes_batch
from agents.scoring_agent import score_all, apply_override
from agents.report_generator import generate_pdf_report, generate_json_report
from utils.cache import setup_cache

# ── Stitch Design Tokens ─────────────────────────────────────────────────────
# NOTE: We must NOT override font-family on bare `span` elements — Streamlit
# uses <span> tags with Material Symbols font for icons (arrow_right,
# keyboard_double_arrow_up, upload, etc.).  Overriding their font-family
# causes the ligature text to render literally instead of as glyphs.
STITCH_THEME = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');
:root {
    --bg-primary: #0F1117;
    --bg-surface: #1A1D27;
    --bg-elevated: #242835;
    --bg-zebra: #141720;
    --accent: #6366F1;
    --accent-hover: #4F46E5;
    --text-primary: #E2E8F0;
    --text-secondary: #94A3B8;
    --border: #2D313E;
    --success: #22C55E;
    --warning: #F59E0B;
    --danger: #EF4444;
}
.stApp { background-color: var(--bg-primary) !important; }
.block-container { padding: 1.5rem 2rem !important; max-width: 1440px !important; }

/* Typography — only target non-icon text */
h1, h2, h3, h4 { color: var(--text-primary) !important; font-family: 'Inter', sans-serif !important; }
p, li, label { color: var(--text-secondary) !important; font-family: 'Inter', sans-serif !important; }

/* Metrics */
.stMetric label { color: var(--text-secondary) !important; }
.stMetric [data-testid="stMetricValue"] { color: var(--text-primary) !important; font-family: 'Inter', sans-serif !important; }
.stMetric [data-testid="stMetricDelta"] { font-family: 'Inter', sans-serif !important; }

/* Sidebar */
div[data-testid="stSidebar"] { background-color: var(--bg-surface) !important; border-right: 1px solid var(--border) !important; }
div[data-testid="stSidebar"] label { color: var(--text-primary) !important; }
div[data-testid="stSidebar"] p { color: var(--text-primary) !important; }
div[data-testid="stSidebar"] .stMarkdown p { color: var(--text-primary) !important; }

/* Buttons */
.stButton > button {
    background-color: var(--accent) !important; color: white !important;
    border: none !important; border-radius: 8px !important;
    font-weight: 600 !important; font-family: 'Inter', sans-serif !important;
    transition: background-color 0.2s ease !important;
}
.stButton > button:hover { background-color: var(--accent-hover) !important; }

/* Download buttons */
.stDownloadButton > button {
    background-color: var(--bg-surface) !important; color: var(--text-primary) !important;
    border: 1px solid var(--border) !important; border-radius: 8px !important;
    font-weight: 500 !important;
}
.stDownloadButton > button:hover { border-color: var(--accent) !important; }

/* Text inputs */
.stTextArea textarea, .stTextInput input {
    background-color: var(--bg-primary) !important; color: var(--text-primary) !important;
    border: 1px solid var(--border) !important; border-radius: 6px !important;
    font-family: 'Inter', sans-serif !important;
}
.stTextArea textarea:focus, .stTextInput input:focus { border-color: var(--accent) !important; }

/* Number inputs */
.stNumberInput input {
    background-color: var(--bg-primary) !important; color: var(--text-primary) !important;
    border: 1px solid var(--border) !important; border-radius: 6px !important;
}

/* Select boxes */
div[data-baseweb="select"] { background-color: var(--bg-primary) !important; }
div[data-baseweb="select"] > div { background-color: var(--bg-primary) !important; border-color: var(--border) !important; }

/* Expanders */
div[data-testid="stExpander"] { background-color: var(--bg-surface) !important; border: 1px solid var(--border) !important; border-radius: 8px !important; }
div[data-testid="stExpander"] summary p { color: var(--text-primary) !important; }

/* Sliders */
.stSlider label { color: var(--text-secondary) !important; }

/* File uploaders */
div[data-testid="stFileUploader"] section { border: 2px dashed var(--border) !important; border-radius: 8px !important; background-color: var(--bg-surface) !important; }

/* Progress */
.stProgress > div > div { background-color: var(--accent) !important; }

/* Tabs */
.stTabs [data-baseweb="tab-list"] { gap: 4px !important; }
.stTabs [data-baseweb="tab"] {
    background-color: var(--bg-surface) !important; color: var(--text-secondary) !important;
    border: 1px solid var(--border) !important; border-radius: 999px !important;
    margin-right: 4px !important; padding: 8px 20px !important;
}
.stTabs [aria-selected="true"] { background-color: var(--accent) !important; color: white !important; }

/* Dataframes */
div[data-testid="stDataFrame"] { border: 1px solid var(--border) !important; border-radius: 8px !important; }

/* Alerts */
div[data-testid="stAlert"] { border-radius: 8px !important; }

/* Radio buttons — style the text, not icons */
div[data-testid="stRadio"] label p { color: var(--text-primary) !important; font-family: 'Inter', sans-serif !important; }

/* Divider */
hr { border-color: var(--border) !important; }

/* Caption text */
.stCaption, div[data-testid="stCaptionContainer"] p { color: var(--text-secondary) !important; font-family: 'Inter', sans-serif !important; }
</style>
"""

# ── Page Config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="TalentIQ — HR Shortlisting Agent",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)
st.markdown(STITCH_THEME, unsafe_allow_html=True)

# ── Cache Setup ───────────────────────────────────────────────────────────────
if "cache_init" not in st.session_state:
    setup_cache()
    st.session_state.cache_init = True

# ── Session State Defaults ────────────────────────────────────────────────────
DEFAULTS = {
    "page": "upload",
    "jd_parsed": None,
    "candidates": [],
    "scorecards": [],
    "report": None,
    "selected_candidate_idx": None,
    "weights": dict(DEFAULT_WEIGHTS),
    "override_log": [],
}
for k, v in DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v


def _color_for_rec(rec):
    return {"HIRE": "#22C55E", "HOLD": "#F59E0B", "REJECT": "#EF4444"}.get(rec, "#94A3B8")


def _score_color(score):
    if score >= 7.5: return "#22C55E"
    if score >= 4.0: return "#F59E0B"
    return "#EF4444"


# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### 🧠 TalentIQ")
    st.caption("AI-Powered HR Shortlisting")
    st.divider()
    page = st.radio(
        "Navigation",
        ["Upload & Configure", "Dashboard", "Candidate Detail", "Report & Export"],
        index=["upload", "dashboard", "detail", "report"].index(st.session_state.page),
        label_visibility="collapsed",
    )
    page_map = {"Upload & Configure": "upload", "Dashboard": "dashboard",
                "Candidate Detail": "detail", "Report & Export": "report"}
    st.session_state.page = page_map[page]
    st.divider()
    st.caption(f"Candidates loaded: {len(st.session_state.candidates)}")
    st.caption(f"Scored: {len(st.session_state.scorecards)}")


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 1 — UPLOAD & CONFIGURE
# ══════════════════════════════════════════════════════════════════════════════
if st.session_state.page == "upload":
    st.title("Upload & Configure")
    st.caption("Paste a Job Description and upload candidate resumes to begin analysis.")

    col_jd, col_res = st.columns(2, gap="large")

    with col_jd:
        st.subheader("Job Description")
        jd_text = st.text_area("Paste your Job Description here...", height=250, key="jd_textarea")
        jd_file = st.file_uploader("Or upload a .txt / .pdf file", type=["txt", "pdf"], key="jd_file")
        if jd_file and not jd_text:
            if jd_file.name.endswith(".txt"):
                jd_text = jd_file.read().decode("utf-8", errors="ignore")
            elif jd_file.name.endswith(".pdf"):
                import pdfplumber
                with pdfplumber.open(jd_file) as pdf:
                    jd_text = "\n".join(p.extract_text() or "" for p in pdf.pages)

    with col_res:
        st.subheader("Candidate Resumes")
        resume_files = st.file_uploader(
            "Drag & drop PDF / DOCX / TXT files", type=["pdf", "docx", "txt"],
            accept_multiple_files=True, key="resume_files",
        )
        if resume_files:
            st.info(f"{len(resume_files)} file(s) selected")
        use_linkedin = st.toggle("Include LinkedIn JSON", key="linkedin_toggle")
        if use_linkedin:
            linkedin_files = st.file_uploader("Upload LinkedIn JSON exports", type=["json"],
                                               accept_multiple_files=True, key="linkedin_files")

    # Weight sliders
    with st.expander("Advanced Settings - Rubric Weights"):
        w = st.session_state.weights
        c1, c2, c3, c4, c5 = st.columns(5)
        w["skills_match"] = c1.slider("Skills Match", 0, 100, int(w["skills_match"] * 100), key="w_sm") / 100
        w["experience_relevance"] = c2.slider("Experience", 0, 100, int(w["experience_relevance"] * 100), key="w_er") / 100
        w["education_certs"] = c3.slider("Education", 0, 100, int(w["education_certs"] * 100), key="w_ec") / 100
        w["project_portfolio"] = c4.slider("Portfolio", 0, 100, int(w["project_portfolio"] * 100), key="w_pp") / 100
        w["communication_quality"] = c5.slider("Communication", 0, 100, int(w["communication_quality"] * 100), key="w_cq") / 100
        total_w = sum(w.values())
        if abs(total_w - 1.0) > 0.01:
            st.warning(f"Weights sum to {total_w*100:.0f}% - must equal 100%")
        else:
            st.success("Weights sum to 100%")

    st.divider()

    if st.button("Analyse Candidates", use_container_width=True, type="primary"):
        if not jd_text:
            st.error("Please provide a Job Description.")
        elif not resume_files:
            st.error("Please upload at least one resume.")
        elif abs(sum(st.session_state.weights.values()) - 1.0) > 0.01:
            st.error("Rubric weights must sum to 100%.")
        else:
            progress = st.progress(0, text="Parsing Job Description...")

            # Step 1: Parse JD
            jd_parsed = parse_jd(jd_text)
            st.session_state.jd_parsed = jd_parsed
            progress.progress(20, text="JD parsed. Processing resumes...")

            # Step 2: Save uploaded files temporarily and parse
            tmp_paths = []
            with tempfile.TemporaryDirectory() as tmp_dir:
                for f in resume_files:
                    p = Path(tmp_dir) / f.name
                    p.write_bytes(f.read())
                    tmp_paths.append(str(p))
                if use_linkedin and "linkedin_files" in st.session_state:
                    for f in (st.session_state.get("linkedin_files") or []):
                        p = Path(tmp_dir) / f.name
                        p.write_bytes(f.read())
                        tmp_paths.append(str(p))

                candidates = parse_resumes_batch(tmp_paths)
                st.session_state.candidates = candidates
                progress.progress(50, text=f"Parsed {len(candidates)} resumes. Scoring...")

            # Step 3: Score all
            scorecards = score_all(jd_parsed, candidates, st.session_state.weights)
            st.session_state.scorecards = scorecards
            progress.progress(85, text="Scoring complete. Building report...")

            # Step 4: Build report
            shortlisted = sum(1 for sc in scorecards if sc.recommendation == RecommendationEnum.HIRE)
            report = ShortlistReport(
                job_title=jd_parsed.role_title,
                generated_at=datetime.now(timezone.utc),
                total_candidates=len(scorecards),
                shortlisted=shortlisted,
                scorecards=scorecards,
                override_log=st.session_state.override_log,
            )
            st.session_state.report = report
            progress.progress(100, text="Analysis complete!")
            st.session_state.page = "dashboard"
            st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 2 — DASHBOARD
# ══════════════════════════════════════════════════════════════════════════════
elif st.session_state.page == "dashboard":
    scorecards = st.session_state.scorecards
    if not scorecards:
        st.warning("No candidates scored yet. Go to Upload & Configure first.")
        st.stop()

    report = st.session_state.report
    st.title("Candidate Dashboard")
    st.caption(f"Job: {report.job_title}")

    # Stat cards
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Candidates", report.total_candidates)
    hire_n = sum(1 for s in scorecards if s.recommendation == RecommendationEnum.HIRE)
    hold_n = sum(1 for s in scorecards if s.recommendation == RecommendationEnum.HOLD)
    c2.metric("Shortlisted", hire_n, delta=f"{hire_n}/{report.total_candidates}")
    avg_score = sum(s.weighted_total for s in scorecards) / len(scorecards) if scorecards else 0
    c3.metric("Avg Score", f"{avg_score:.1f}/10")
    c4.metric("Time Saved", f"~{len(scorecards) * 8} min", delta="vs manual review")

    st.divider()

    # Candidate Pipeline table
    st.subheader("Candidate Pipeline")
    rows = []
    for sc in scorecards:
        rows.append({
            "Rank": sc.rank,
            "Candidate": sc.candidate.name,
            "Skills": f"{sc.skills_match.score:.1f}",
            "Experience": f"{sc.experience_relevance.score:.1f}",
            "Education": f"{sc.education_certs.score:.1f}",
            "Portfolio": f"{sc.project_portfolio.score:.1f}",
            "Comms": f"{sc.communication_quality.score:.1f}",
            "Total": f"{sc.weighted_total:.2f}",
            "Status": sc.recommendation.value,
        })
    df = pd.DataFrame(rows)
    st.dataframe(df, use_container_width=True, hide_index=True)

    # Select candidate for detail view
    names = [sc.candidate.name for sc in scorecards]
    selected = st.selectbox("Select candidate for detail view:", names, key="dash_select")
    if st.button("View Details"):
        idx = names.index(selected)
        st.session_state.selected_candidate_idx = idx
        st.session_state.page = "detail"
        st.rerun()

    st.divider()

    # Charts
    ch1, ch2 = st.columns(2)
    with ch1:
        st.subheader("Score Distribution")
        scores = [sc.weighted_total for sc in scorecards]
        fig = px.histogram(x=scores, nbins=10, labels={"x": "Score", "y": "Count"},
                           color_discrete_sequence=["#6366F1"])
        fig.update_layout(paper_bgcolor="#1A1D27", plot_bgcolor="#0F1117",
                          font_color="#E2E8F0", margin=dict(l=20, r=20, t=30, b=20))
        st.plotly_chart(fig, use_container_width=True)

    with ch2:
        st.subheader("Top Skills Gaps")
        if st.session_state.jd_parsed:
            req_skills = set(s.lower() for s in st.session_state.jd_parsed.required_skills)
            found = {}
            for sc in scorecards:
                for sk in sc.candidate.skills:
                    if sk.lower() in req_skills:
                        found[sk.lower()] = found.get(sk.lower(), 0) + 1
            gaps = {s: len(scorecards) - found.get(s, 0) for s in req_skills}
            top_gaps = sorted(gaps.items(), key=lambda x: x[1], reverse=True)[:8]
            if top_gaps:
                fig2 = px.bar(x=[v for _, v in top_gaps], y=[k for k, _ in top_gaps],
                              orientation="h", labels={"x": "Candidates Missing", "y": "Skill"},
                              color_discrete_sequence=["#EF4444"])
                fig2.update_layout(paper_bgcolor="#1A1D27", plot_bgcolor="#0F1117",
                                   font_color="#E2E8F0", margin=dict(l=20, r=20, t=30, b=20))
                st.plotly_chart(fig2, use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 3 — CANDIDATE DETAIL & OVERRIDE
# ══════════════════════════════════════════════════════════════════════════════
elif st.session_state.page == "detail":
    scorecards = st.session_state.scorecards
    idx = st.session_state.selected_candidate_idx
    if not scorecards or idx is None:
        st.warning("No candidate selected. Go to Dashboard.")
        st.stop()

    sc = scorecards[idx]
    cand = sc.candidate

    if st.button("Back to Dashboard"):
        st.session_state.page = "dashboard"
        st.rerun()

    # Header
    col_h1, col_h2, col_h3 = st.columns([3, 1, 1])
    with col_h1:
        st.markdown(f"## {cand.name}")
        st.caption(f"{cand.current_role or 'N/A'} | {cand.years_experience} yrs experience")
    with col_h2:
        color = _score_color(sc.weighted_total)
        st.markdown(f"<h2 style='color:{color};text-align:center'>{sc.weighted_total:.1f}<small>/10</small></h2>",
                    unsafe_allow_html=True)
    with col_h3:
        rc = _color_for_rec(sc.recommendation.value)
        r, g, b = int(rc[1:3], 16), int(rc[3:5], 16), int(rc[5:7], 16)
        st.markdown(
            f"<div style='text-align:center;padding:12px;background:rgba({r},{g},{b},0.2);"
            f"border-radius:999px;color:{rc};font-weight:600;margin-top:8px'>"
            f"{sc.recommendation.value}</div>",
            unsafe_allow_html=True,
        )

    st.divider()

    # Five dimension cards
    st.subheader("Scoring Breakdown")
    dims = ["skills_match", "experience_relevance", "education_certs", "project_portfolio", "communication_quality"]
    cols = st.columns(5)
    for i, dim in enumerate(dims):
        ds: DimensionScore = getattr(sc, dim)
        weight = int(DEFAULT_WEIGHTS[dim] * 100)
        with cols[i]:
            fig = go.Figure(go.Indicator(
                mode="gauge+number", value=ds.score,
                gauge=dict(axis=dict(range=[0, 10], tickcolor="#94A3B8"),
                           bar=dict(color="#6366F1"), bgcolor="#1A1D27",
                           borderwidth=0),
                number=dict(font=dict(color="#E2E8F0", size=28)),
            ))
            fig.update_layout(height=160, margin=dict(l=20, r=20, t=30, b=10),
                              paper_bgcolor="#1A1D27", font_color="#E2E8F0")
            st.plotly_chart(fig, use_container_width=True)
            st.markdown(f"**{DIMENSION_LABELS[dim]}** ({weight}%)")
            st.caption(ds.justification[:120])
            if ds.overridden:
                st.info(f"Overridden by {ds.override_by}")

    st.divider()

    # Two panels
    col_l, col_r = st.columns(2)

    with col_l:
        st.subheader("Extracted Profile")
        st.markdown(f"**Name:** {cand.name}")
        st.markdown(f"**Email:** {cand.email or 'N/A'}")
        st.markdown(f"**Experience:** {cand.years_experience} years")
        st.markdown(f"**Current Role:** {cand.current_role or 'N/A'}")
        st.markdown(f"**Education:** {cand.education}")
        if cand.skills:
            pills = " ".join(f"`{s}`" for s in cand.skills[:15])
            st.markdown(f"**Skills:** {pills}")
        if cand.portfolio_links:
            for link in cand.portfolio_links[:5]:
                st.markdown(f"[{link}]({link})")

    with col_r:
        st.subheader("Override Scores")
        for dim in dims:
            ds = getattr(sc, dim)
            with st.expander(f"{DIMENSION_LABELS[dim]} - Current: {ds.score:.1f}"):
                st.caption(f"AI Justification: {ds.justification}")
                new_score = st.number_input(f"New score (0-10)", 0.0, 10.0, ds.score, 0.5,
                                            key=f"override_{dim}")
                reason = st.text_input("Reason for override", key=f"reason_{dim}")
                if st.button("Save Override", key=f"save_{dim}"):
                    if reason.strip():
                        sc = apply_override(sc, dim, new_score, reason, "HR_Reviewer")
                        st.session_state.scorecards[idx] = sc
                        st.session_state.override_log.append({
                            "timestamp": datetime.now(timezone.utc).isoformat(),
                            "candidate_hash": cand.raw_text_hash,
                            "dimension": dim, "old_score": ds.score,
                            "new_score": new_score, "reason": reason,
                            "reviewer": "HR_Reviewer",
                        })
                        st.success(f"{DIMENSION_LABELS[dim]} updated to {new_score}")
                        st.rerun()
                    else:
                        st.error("Please provide a reason for the override.")


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 4 — REPORT & EXPORT
# ══════════════════════════════════════════════════════════════════════════════
elif st.session_state.page == "report":
    report = st.session_state.report
    if not report:
        st.warning("No report generated yet. Run analysis first.")
        st.stop()

    st.title("Shortlist Report")
    st.caption(f"Job: {report.job_title} | {report.total_candidates} candidates analysed | {report.shortlisted} shortlisted")

    col_main, col_side = st.columns([3, 1])

    with col_main:
        rows = []
        for sc in report.scorecards:
            rows.append({
                "Rank": f"#{sc.rank}", "Candidate": sc.candidate.name,
                "Skills": sc.skills_match.score, "Experience": sc.experience_relevance.score,
                "Education": sc.education_certs.score, "Portfolio": sc.project_portfolio.score,
                "Comms": sc.communication_quality.score, "Total": round(sc.weighted_total, 2),
                "Recommendation": sc.recommendation.value,
            })
        df = pd.DataFrame(rows)
        st.dataframe(df, use_container_width=True, hide_index=True)

    with col_side:
        st.subheader("Export Options")

        # Update report with latest override log
        report.override_log = st.session_state.override_log

        if st.button("Download PDF Report", use_container_width=True):
            path = generate_pdf_report(report)
            with open(path, "rb") as f:
                st.download_button("Save PDF", f.read(), file_name=Path(path).name,
                                    mime="application/pdf", use_container_width=True)

        if st.button("Export JSON", use_container_width=True):
            path = generate_json_report(report)
            with open(path, "r") as f:
                st.download_button("Save JSON", f.read(), file_name=Path(path).name,
                                    mime="application/json", use_container_width=True)

        st.divider()
        st.subheader("Summary")
        hire_n = sum(1 for s in report.scorecards if s.recommendation == RecommendationEnum.HIRE)
        hold_n = sum(1 for s in report.scorecards if s.recommendation == RecommendationEnum.HOLD)
        rej_n = sum(1 for s in report.scorecards if s.recommendation == RecommendationEnum.REJECT)
        fig = go.Figure(go.Bar(x=[hire_n, hold_n, rej_n], y=["HIRE", "HOLD", "REJECT"],
                               orientation="h", marker_color=["#22C55E", "#F59E0B", "#EF4444"]))
        fig.update_layout(height=180, paper_bgcolor="#1A1D27", plot_bgcolor="#0F1117",
                          font_color="#E2E8F0", margin=dict(l=10, r=10, t=10, b=10), showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

        if st.session_state.override_log:
            st.divider()
            st.subheader("Override Log")
            for entry in st.session_state.override_log[-5:]:
                st.caption(f"{entry['dimension']} -> {entry['new_score']} | {entry['reason'][:40]}")
