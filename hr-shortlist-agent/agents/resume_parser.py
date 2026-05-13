"""Resume Parser agent — ingests PDF, DOCX, and LinkedIn JSON exports."""

import asyncio
import json
import os
from pathlib import Path
from typing import Optional

from groq import Groq
from dotenv import load_dotenv

from models.schemas import ParsedCandidate
from utils.security import sanitise_input, candidate_hash, mask_pii_for_log
from utils.logger import log_resume_parsed

load_dotenv()

_SYSTEM_PROMPT = (Path(__file__).parent.parent / "prompts" / "resume_system.txt").read_text()
_CLIENT: Optional[Groq] = None
_SEMAPHORE: Optional[asyncio.Semaphore] = None

GROQ_MODEL = "llama-3.3-70b-versatile"


def _get_client() -> Groq:
    global _CLIENT
    if _CLIENT is None:
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise ValueError("GROQ_API_KEY not set.")
        _CLIENT = Groq(api_key=api_key)
    return _CLIENT


def _extract_text_from_file(file_path: str) -> str:
    """Extract raw text from PDF, DOCX, or JSON (LinkedIn export)."""
    path = Path(file_path)
    ext = path.suffix.lower()

    if ext == ".pdf":
        import pdfplumber
        text_parts = []
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    text_parts.append(text)
        return "\n".join(text_parts)

    elif ext == ".docx":
        from docx import Document
        doc = Document(file_path)
        return "\n".join(para.text for para in doc.paragraphs if para.text.strip())

    elif ext == ".json":
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            parts = []
            for key, val in data.items():
                parts.append(f"{key}: {json.dumps(val)}")
            return "\n".join(parts)
        return json.dumps(data, indent=2)

    elif ext == ".txt":
        return path.read_text(encoding="utf-8", errors="ignore")

    else:
        raise ValueError(f"Unsupported file type: {ext}. Allowed: .pdf, .docx, .json, .txt")


def parse_resume(file_path: str) -> ParsedCandidate:
    """
    Parse a single resume file into a ParsedCandidate object.

    Args:
        file_path: Path to .pdf, .docx, .json, or .txt file.

    Returns:
        ParsedCandidate: Validated Pydantic model.
    """
    raw_text = _extract_text_from_file(file_path)
    chash = candidate_hash(raw_text)
    clean_text = sanitise_input(raw_text, max_length=12000)

    dry_run = os.getenv("DRY_RUN", "false").lower() == "true"
    if dry_run:
        name = Path(file_path).stem.replace("_", " ").title()
        candidate = ParsedCandidate(
            name=name,
            email=None,
            years_experience=3.0,
            current_role="Software Engineer",
            education="BSc Computer Science",
            skills=["Python", "FastAPI", "SQL"],
            portfolio_links=["https://github.com/example"],
            raw_text_hash=chash,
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
        if raw_json.startswith("```"):
            lines = raw_json.split("\n")
            lines = [l for l in lines if not l.strip().startswith("```")]
            raw_json = "\n".join(lines)
        data = json.loads(raw_json)
        data["raw_text_hash"] = chash
        candidate = ParsedCandidate(**data)

    # Log with PII masked
    masked_name = mask_pii_for_log(candidate.name)
    log_resume_parsed(candidate_hash=chash, skill_count=len(candidate.skills))
    return candidate


async def _parse_resume_async(file_path: str, semaphore: asyncio.Semaphore) -> ParsedCandidate:
    """Async wrapper for parse_resume with rate-limit semaphore."""
    async with semaphore:
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, parse_resume, file_path)


def parse_resumes_batch(file_paths: list[str]) -> list[ParsedCandidate]:
    """
    Process a batch of resume files concurrently (max 5 in parallel).

    Args:
        file_paths: List of paths to resume files.

    Returns:
        List of ParsedCandidate objects (same order as input).
    """
    semaphore = asyncio.Semaphore(5)

    async def _run_all():
        tasks = [_parse_resume_async(fp, semaphore) for fp in file_paths]
        return await asyncio.gather(*tasks, return_exceptions=True)

    try:
        loop = asyncio.get_running_loop()
        import nest_asyncio
        nest_asyncio.apply()
        results = loop.run_until_complete(_run_all())
    except RuntimeError:
        results = asyncio.run(_run_all())

    candidates = []
    for i, result in enumerate(results):
        if isinstance(result, Exception):
            print(f"[Warning] Failed to parse {file_paths[i]}: {result}")
        else:
            candidates.append(result)
    return candidates
