# TalentIQ — Security Documentation

## Threat Model

| Threat                  | Vector                              | Mitigation                                    | Code Location          |
|------------------------|--------------------------------------|-----------------------------------------------|------------------------|
| Prompt Injection       | Malicious text in JD or resume       | `sanitise_input()` — 12 pattern regex scan    | `utils/security.py`    |
| PII Leakage (Logs)     | Emails/phones in audit logs          | `mask_pii_for_log()` — regex redaction        | `utils/security.py`    |
| PII Leakage (LLM)      | Resume text sent to Claude           | Only sanitised, truncated text sent           | `agents/*.py`          |
| API Key Exposure       | Keys in source code                  | `.env` + `.gitignore` + `ensure_no_hardcoded_keys()` | `utils/security.py` |
| Score Hallucination    | LLM returns out-of-range scores      | `clamp_score()` + Pydantic `ge=0, le=10`      | `utils/security.py`    |
| Schema Violation       | LLM returns invalid JSON             | Pydantic model validation on all outputs       | `models/schemas.py`    |
| HTML Injection         | User-supplied text with HTML/scripts | `bleach.clean()` strips all tags               | `utils/security.py`    |
| File Type Attack       | Uploading executable files           | `validate_file_extension()` whitelist          | `utils/security.py`    |
| Rate Limit Abuse       | Excessive concurrent API calls       | `asyncio.Semaphore(5)` in batch processing     | `agents/resume_parser.py` |
| Audit Tampering        | Modifying override logs              | Append-only JSONL with UTC timestamps          | `utils/logger.py`      |

## Data Flow Diagram

```
User Input → sanitise_input() → Claude API → Pydantic Validation → Application Logic
                 ↓                                    ↓
          mask_pii_for_log()                   clamp_score()
                 ↓                                    ↓
          Audit Logger (JSONL)              Report Generator (PDF/JSON)
```

## Compliance Notes

- No PII is stored in logs — only hashed identifiers and aggregate counts
- All override actions are recorded with reviewer ID and timestamp
- Resume text is never persisted beyond the current session
- API keys are environment-variable-only; never committed to version control
