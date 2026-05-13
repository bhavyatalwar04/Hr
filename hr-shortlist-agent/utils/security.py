"""Security utilities for TalentIQ — mandatory mitigations."""

import bleach
import hashlib
import re
from typing import Any

# ── Prompt Injection Guard ────────────────────────────────────────────────────
INJECTION_PATTERNS = [
    r"ignore previous instructions",
    r"system prompt",
    r"you are now",
    r"disregard",
    r"forget everything",
    r"new persona",
    r"act as",
    r"jailbreak",
    r"ignore all instructions",
    r"override instructions",
    r"pretend you are",
    r"roleplay as",
]


def sanitise_input(text: str, max_length: int = 15000) -> str:
    """Strip HTML tags, truncate, and check for prompt injection attempts."""
    if not isinstance(text, str):
        text = str(text)
    text = bleach.clean(text, tags=[], strip=True)
    text = text[:max_length]
    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            raise ValueError(
                f"Potential prompt injection detected: '{pattern}' found in input."
            )
    return text


# ── PII Masking ───────────────────────────────────────────────────────────────
EMAIL_RE = re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+")
PHONE_RE = re.compile(r"(\+?\d[\d\s\-().]{7,}\d)")


def mask_pii_for_log(text: str) -> str:
    """Replace emails and phone numbers before writing to any log or external call."""
    if not isinstance(text, str):
        text = str(text)
    text = EMAIL_RE.sub("[EMAIL_REDACTED]", text)
    text = PHONE_RE.sub("[PHONE_REDACTED]", text)
    return text


# ── Stable Candidate ID ───────────────────────────────────────────────────────
def candidate_hash(raw_text: str) -> str:
    """Generate a stable, non-reversible ID for a candidate's raw resume text."""
    return hashlib.sha256(raw_text.encode()).hexdigest()[:16]


# ── Output Validation ─────────────────────────────────────────────────────────
def clamp_score(score: Any) -> float:
    """Ensure LLM-returned scores are within valid range even if model hallucinates."""
    try:
        s = float(score)
        return max(0.0, min(10.0, s))
    except (TypeError, ValueError):
        return 0.0


# ── File Type Validation ──────────────────────────────────────────────────────
ALLOWED_RESUME_EXTENSIONS = {".pdf", ".docx", ".json"}
ALLOWED_JD_EXTENSIONS = {".txt", ".pdf"}


def validate_file_extension(filename: str, allowed: set) -> bool:
    """Check that uploaded file has a permitted extension."""
    import os
    ext = os.path.splitext(filename)[1].lower()
    return ext in allowed


# ── API Key Guard ─────────────────────────────────────────────────────────────
def ensure_no_hardcoded_keys(text: str) -> None:
    """Raise if text looks like a raw API key (heuristic check)."""
    # Claude API keys start with sk-ant-
    if re.search(r"sk-ant-[a-zA-Z0-9\-_]{20,}", text):
        raise ValueError("Potential hardcoded Anthropic API key detected in input.")
    # OpenAI keys
    if re.search(r"sk-[a-zA-Z0-9]{48}", text):
        raise ValueError("Potential hardcoded OpenAI API key detected in input.")
