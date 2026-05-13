# TalentIQ — HR Resume & LinkedIn Shortlisting Agent

## Project Overview

TalentIQ is a production-ready AI-powered HR shortlisting agent that automates the resume screening process. It accepts a Job Description and a batch of candidate resumes (PDF/DOCX/TXT/JSON), scores each candidate across 5 weighted dimensions using Claude claude-sonnet-4-5, and produces a ranked shortlist with PDF and JSON reports.

**Key Features:**
- 🤖 LLM-powered scoring across 5 weighted dimensions
- 📄 PDF, DOCX, TXT, and LinkedIn JSON resume parsing
- 🔒 Input sanitisation, prompt injection detection, and PII masking
- ✏️ Human override system with full audit logging
- 📊 Streamlit UI designed via Google Stitch MCP
- 📑 Professional PDF & JSON report generation

## Architecture Diagram

```
┌──────────────────────────────────────────────────────────────┐
│                    Streamlit UI (app.py)                       │
│   ┌─────────┐  ┌───────────┐  ┌──────────┐  ┌────────────┐ │
│   │ Upload  │→│ Dashboard │→│  Detail  │→│  Report    │ │
│   └────┬────┘  └─────┬─────┘  └────┬─────┘  └──────┬─────┘ │
└────────┼────────────┼───────────┼───────────────┼──────────┘
         │            │           │               │
         ▼            ▼           ▼               ▼
┌─────────────┐ ┌──────────┐ ┌──────────────┐ ┌──────────────┐
│  JD Parser  │ │ Resume   │ │  Scoring     │ │  Report      │
│  Agent      │ │ Parser   │ │  Agent       │ │  Generator   │
└──────┬──────┘ └────┬─────┘ └──────┬───────┘ └──────┬───────┘
       │              │              │                │
       ▼              ▼              ▼                ▼
┌──────────────────────────────────────────────────────────────┐
│              Claude claude-sonnet-4-5 (Anthropic API)                        │
│              + LangChain SQLite Cache                        │
└──────────────────────────────────────────────────────────────┘
       │              │              │                │
       ▼              ▼              ▼                ▼
┌──────────────────────────────────────────────────────────────┐
│              Pydantic Validation Layer                        │
│    ParsedJD │ ParsedCandidate │ CandidateScorecard │ Report │
└──────────────────────────────────────────────────────────────┘
       │
       ▼
┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐
│ Security     │  │ Audit Logger │  │ PDF/JSON Output      │
│ (sanitise,   │  │ (JSONL)      │  │ (ReportLab)          │
│  PII mask)   │  │              │  │                      │
└──────────────┘  └──────────────┘  └──────────────────────┘
```

## Agent Flow

1. **Input** → HR uploads JD + resumes via Streamlit UI
2. **JD Parse** → `jd_parser.py` extracts structured fields via Claude
3. **Resume Parse** → `resume_parser.py` extracts candidate profiles (batch, async)
4. **Score** → `scoring_agent.py` evaluates each candidate on 5 dimensions
5. **Rank** → Candidates sorted by weighted total, ranks assigned
6. **Report** → PDF and JSON reports generated with scoring details
7. **Override** → HR can manually adjust scores with logged justification

## Tech Stack & Decision Log

### LLM: Claude claude-sonnet-4-5 (Anthropic)
- **Why:** 200K context window handles long resumes, native JSON output reduces parsing errors, competitive cost (~$3/1M input tokens vs GPT-4o's $5), strong instruction following for structured extraction.

### Agent Framework: LangChain + Custom Agent Loop
- **Why:** LangChain provides caching infrastructure (SQLiteCache) and LangSmith observability. Custom agent loop gives precise control over prompt engineering and validation.

### Embeddings: sentence-transformers/all-MiniLM-L6-v2 (local)
- **Why:** Runs locally — no PII sent to cloud embedding services. Fast enough for skills matching augmentation.

### Resume Parsing: pdfplumber + python-docx
- **Why:** pdfplumber handles complex PDF layouts better than PyPDF2. python-docx is the standard for DOCX. Both are MIT-licensed.

### UI: Streamlit + Google Stitch MCP
- **Why:** Stitch generates professional UI designs as HTML, providing design tokens (colours, typography, spacing) that drive the Streamlit theme. Streamlit enables rapid prototyping with built-in widgets.

## Security Mitigations

### Prompt Injection
- All user inputs pass through `sanitise_input()` which detects 12+ injection patterns
- Raw text is truncated to 15,000 chars max
- HTML tags stripped via bleach

### Data Privacy / PII
- `mask_pii_for_log()` redacts emails and phone numbers before any logging
- `candidate_hash()` creates non-reversible SHA-256 IDs for audit trails
- No raw resume text stored in logs — only hashes and skill counts

### API Key Handling
- Keys loaded exclusively from `.env` via python-dotenv
- `.env` is in `.gitignore`; `.env.example` has placeholders only
- `ensure_no_hardcoded_keys()` detects accidentally pasted keys

### Hallucination Risk
- All LLM outputs validated against Pydantic schemas
- `clamp_score()` enforces 0–10 range even if model hallucinates
- Justifications limited to 300 chars to prevent verbose fabrication

### Unauthorised Access
- DRY_RUN mode available for development without API keys
- File extension validation prevents processing of unexpected formats

## Setup Instructions

```bash
git clone <repo>
cd hr-shortlist-agent
pip install -r requirements.txt
cp .env.example .env
# Fill in ANTHROPIC_API_KEY in .env
streamlit run app.py
```

For development without API credits:
```bash
# In .env, set:
DRY_RUN=true
```

## Rubric Reference Table

| Dimension              | Weight | 0–3           | 4–6            | 7–8             | 9–10            |
|------------------------|--------|---------------|----------------|-----------------|-----------------|
| Skills Match           | 30%    | <30% match    | 50–70% match   | 70–85% match    | >85% match      |
| Experience Relevance   | 25%    | Unrelated     | Adjacent domain| Same domain     | Exact match     |
| Education & Certs      | 15%    | Below minimum | Meets minimum  | Exceeds minimum | Exceeds + certs |
| Project Portfolio      | 20%    | No evidence   | 1–2 generic    | Relevant        | Strong domain   |
| Communication Quality  | 10%    | Poor structure| Adequate       | Clear           | Crisp, error-free|

## Override Log Format

Each override is recorded as a JSONL entry in `outputs/audit.jsonl`:

```json
{
  "timestamp": "2026-05-13T14:30:00Z",
  "event": "score_overridden",
  "candidate_hash": "a1b2c3d4e5f6g7h8",
  "dimension": "skills_match",
  "old_score": 6.0,
  "new_score": 8.0,
  "reason": "Candidate demonstrated skills in live interview",
  "reviewer": "HR_Reviewer"
}
```

## LangSmith Observability (Bonus)

To enable LangSmith tracing, add to `.env`:
```env
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=your_langsmith_key
LANGCHAIN_PROJECT=hr-shortlist-agent
```
This provides a visual trace of every LLM call, token usage, and latency in the LangSmith dashboard.
