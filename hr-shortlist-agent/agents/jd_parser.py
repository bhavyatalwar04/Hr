"""JD Parser agent — extracts structured fields from a raw job description."""

import json
import os
from pathlib import Path

from groq import Groq
from dotenv import load_dotenv

from models.schemas import ParsedJD
from utils.security import sanitise_input
from utils.logger import log_jd_parsed

load_dotenv()

_SYSTEM_PROMPT = (Path(__file__).parent.parent / "prompts" / "jd_system.txt").read_text()
_CLIENT: Groq | None = None

# Groq model — fast, free-tier friendly
GROQ_MODEL = "llama-3.3-70b-versatile"


def _get_client() -> Groq:
    global _CLIENT
    if _CLIENT is None:
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise ValueError("GROQ_API_KEY not set. Copy .env.example → .env and fill in your key.")
        _CLIENT = Groq(api_key=api_key)
    return _CLIENT


def parse_jd(jd_text: str) -> ParsedJD:
    """
    Parse a raw Job Description string into a structured ParsedJD object.

    Args:
        jd_text: Raw job description text (pasted or extracted from file).

    Returns:
        ParsedJD: Validated Pydantic model with all extracted fields.

    Raises:
        ValueError: On prompt injection or schema validation failure.
    """
    # Sanitise input first
    clean_text = sanitise_input(jd_text, max_length=12000)

    dry_run = os.getenv("DRY_RUN", "false").lower() == "true"
    if dry_run:
        parsed = ParsedJD(
            role_title="Senior Python Backend Engineer (DRY RUN)",
            required_skills=["Python", "FastAPI", "PostgreSQL", "Docker", "AWS"],
            preferred_skills=["Kubernetes", "Redis"],
            min_experience_years=5,
            education_requirement="BSc Computer Science or equivalent",
            responsibilities=["Build REST APIs", "Design database schemas"],
            nice_to_have=["Open-source contributions"],
        )
    else:
        client = _get_client()
        response = client.chat.completions.create(
            model=GROQ_MODEL,
            max_tokens=1024,
            temperature=0.1,
            messages=[
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": clean_text},
            ],
        )
        raw_json = response.choices[0].message.content.strip()
        # Strip markdown fences if model adds them despite instructions
        if raw_json.startswith("```"):
            lines = raw_json.split("\n")
            # Remove first and last fence lines
            lines = [l for l in lines if not l.strip().startswith("```")]
            raw_json = "\n".join(lines)
        data = json.loads(raw_json)
        parsed = ParsedJD(**data)

    # Audit log — only counts, never the content itself
    log_jd_parsed(
        role_title=parsed.role_title,
        skill_count=len(parsed.required_skills),
        resp_count=len(parsed.responsibilities),
    )
    return parsed
