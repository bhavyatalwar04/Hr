"""Structured audit logger for TalentIQ. Never logs PII."""

import json
import logging
from datetime import datetime, timezone
from pathlib import Path

LOG_PATH = Path("outputs/audit.jsonl")

# Standard Python logger for console output
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S",
)
logger = logging.getLogger("talentiq")


def _ensure_log_dir() -> None:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)


def log_event(event_type: str, details: dict) -> None:
    """Append a structured audit event to the JSONL audit log. Never log PII."""
    _ensure_log_dir()
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event": event_type,
        **details,
    }
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")
    logger.info("[AUDIT] %s — %s", event_type, details)


# Convenience wrappers
def log_jd_parsed(role_title: str, skill_count: int, resp_count: int) -> None:
    log_event(
        "jd_parsed",
        {
            "role_title": role_title,
            "required_skill_count": skill_count,
            "responsibility_count": resp_count,
        },
    )


def log_resume_parsed(candidate_hash: str, skill_count: int) -> None:
    log_event(
        "resume_parsed",
        {
            "candidate_hash": candidate_hash,
            "skill_count": skill_count,
        },
    )


def log_candidate_scored(
    candidate_hash: str, total_score: float, recommendation: str
) -> None:
    log_event(
        "candidate_scored",
        {
            "candidate_hash": candidate_hash,
            "total_score": round(total_score, 3),
            "recommendation": recommendation,
        },
    )


def log_score_overridden(
    candidate_hash: str,
    dimension: str,
    old_score: float,
    new_score: float,
    reason: str,
    reviewer: str,
) -> None:
    log_event(
        "score_overridden",
        {
            "candidate_hash": candidate_hash,
            "dimension": dimension,
            "old_score": old_score,
            "new_score": new_score,
            "reason": reason,
            "reviewer": reviewer,
        },
    )


def log_report_generated(path: str, total: int, shortlisted: int) -> None:
    log_event(
        "report_generated",
        {
            "path": path,
            "total_candidates": total,
            "shortlisted": shortlisted,
        },
    )
