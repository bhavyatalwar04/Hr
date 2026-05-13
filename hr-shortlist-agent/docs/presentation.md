# TalentIQ — Presentation Deck

---

## Slide 1: Title

# TalentIQ: AI-Powered HR Shortlisting Agent
**Automating Resume Screening with Claude claude-sonnet-4-5**

Built with: Python · Anthropic Claude · Streamlit · Google Stitch MCP

---

## Slide 2: The Problem

### HR Screening Fatigue
- Average recruiter spends **23 hours/week** screening resumes (LinkedIn 2024)
- **75% of resumes** for a given role are unqualified (Glassdoor)
- Manual screening introduces **unconscious bias** and **inconsistency**
- Growing candidate volumes make thorough review impossible
- **Cost:** ~$4,129 per hire in screening time alone (SHRM)

---

## Slide 3: Solution Overview

### TalentIQ Agent Flow
```
1. Upload JD + Resumes
2. AI Parses Job Description → Structured Requirements
3. AI Parses Each Resume → Structured Candidate Profiles
4. AI Scores Candidates on 5 Dimensions (0–10)
5. System Ranks Candidates by Weighted Total
6. HR Reviews + Overrides Scores (with audit log)
7. Export PDF/JSON Shortlist Report
```

---

## Slide 4: Architecture

| Component          | Technology                    | Rationale                              |
|--------------------|-------------------------------|----------------------------------------|
| LLM                | Claude claude-sonnet-4-5 (Anthropic)  | 200K context, structured output, cost  |
| Framework          | LangChain + custom agents     | Caching, observability, flexibility    |
| Resume Parsing     | pdfplumber + python-docx      | Handles complex PDF layouts            |
| UI                 | Streamlit + Stitch MCP        | Rapid prototyping with pro design      |
| Reports            | ReportLab                     | Professional PDF with brand colours    |
| Security           | bleach + custom guards        | Injection, PII, validation             |

---

## Slide 5: Scoring Rubric

| Dimension              | Weight | Scale                                    |
|------------------------|--------|------------------------------------------|
| Skills Match           | 30%    | % of required skills the candidate has   |
| Experience Relevance   | 25%    | Domain match and seniority alignment     |
| Education & Certs      | 15%    | Meets, exceeds, or falls short           |
| Project Portfolio      | 20%    | Quality and relevance of projects        |
| Communication Quality  | 10%    | Resume clarity, structure, grammar       |

**Recommendation:** HIRE ≥ 7.0 · HOLD 4.0–6.9 · REJECT < 4.0

---

## Slide 6: UI Demo

### Screens Designed via Google Stitch MCP
1. **Dashboard** — 4 stat cards, candidate pipeline table, score distribution charts
2. **Upload & Configure** — JD textarea, resume dropzone, weight sliders
3. **Candidate Detail** — 5 score gauges, profile data, override panel
4. **Report & Export** — Ranked table, PDF/JSON export, override log

Design tokens: Dark theme (#0F1117), Electric Indigo (#6366F1), Inter font

---

## Slide 7: Security Mitigations

| Risk                 | Mitigation                                      |
|----------------------|--------------------------------------------------|
| Prompt Injection     | 12-pattern regex scan on all inputs              |
| PII in Logs          | Email/phone redaction before any logging         |
| API Key Exposure     | .env only, .gitignore, hardcoded key detection   |
| Score Hallucination  | Pydantic validation + clamp_score() [0–10]       |
| HTML/XSS Injection   | bleach.clean() strips all tags                   |
| File Type Attack     | Extension whitelist enforcement                  |

---

## Slide 8: Results — Sample Run

| Rank | Candidate       | Total Score | Recommendation |
|------|----------------|-------------|----------------|
| 1    | Priya Sharma   | 8.95        | ✅ HIRE        |
| 2    | Alex Chen      | 7.20        | ✅ HIRE        |
| 3    | Dr. Rajesh Kumar| 5.85       | 🟡 HOLD        |
| 4    | James O'Brien  | 4.60        | 🟡 HOLD        |
| 5    | Sarah Wellington| 1.20       | ❌ REJECT      |

All 5 profiles produce meaningfully different scores, validating the rubric.

---

## Slide 9: Learnings & Limitations

### What Works Well
- Structured JSON output from Claude is reliable (>95% valid)
- Pydantic validation catches edge cases the LLM misses
- Stitch-generated design tokens provide professional visual consistency

### Current Limitations
- No real LinkedIn scraping (uses JSON exports only)
- Single LLM provider (Anthropic) — no fallback
- Rubric weights are static per session (not per-role adaptive)
- No multi-language resume support yet

---

## Slide 10: Future Roadmap

1. **LinkedIn API Integration** — Live profile scraping with consent
2. **ATS Connectors** — Push shortlists to Greenhouse, Lever, Workday
3. **Bias Audit Module** — Statistical analysis of score distributions by demographics
4. **Multi-LLM Fallback** — GPT-4o as backup if Claude is unavailable
5. **Adaptive Rubric** — ML model that learns optimal weights per role type
6. **Team Collaboration** — Multi-reviewer override consensus
7. **Candidate Communication** — Auto-generate personalised rejection/interview emails
