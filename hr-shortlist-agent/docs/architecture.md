# TalentIQ — Architecture

## System Components

### 1. Agents Layer (`agents/`)
- **JD Parser** — Extracts structured job requirements from raw text via Claude
- **Resume Parser** — Ingests PDF/DOCX/JSON/TXT and extracts candidate profiles
- **Scoring Agent** — Evaluates candidates on 5 dimensions with configurable weights
- **Report Generator** — Produces professional PDF (ReportLab) and JSON outputs

### 2. Models Layer (`models/`)
- **schemas.py** — Pydantic models enforcing type safety across all data flows
- **rubric.py** — Scoring constants, weights, and threshold values

### 3. Utils Layer (`utils/`)
- **security.py** — Input sanitisation, PII masking, prompt injection detection
- **cache.py** — LangChain SQLite cache to avoid redundant LLM calls
- **logger.py** — Structured JSONL audit logger (never logs PII)

### 4. UI Layer (`app.py` + `ui/`)
- Streamlit multi-page app with 4 views
- Stitch-generated HTML screens serve as design reference
- Custom CSS theme applying Stitch design tokens

## Data Flow

```
JD Text ──→ sanitise ──→ Claude ──→ ParsedJD
                                       │
Resumes ──→ extract ──→ sanitise ──→ Claude ──→ ParsedCandidate[]
                                                      │
                              ┌────────────────────────┘
                              ▼
                    score_candidate() ──→ CandidateScorecard[]
                              │
                              ▼
                         sort & rank ──→ ShortlistReport
                              │
                    ┌─────────┴─────────┐
                    ▼                   ▼
              PDF Report          JSON Report
```
