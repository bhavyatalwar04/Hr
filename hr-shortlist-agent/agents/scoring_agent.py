"""Scoring agent — evaluates candidates against JD using a 5-dimension rubric."""

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from groq import Groq
from dotenv import load_dotenv

from models.schemas import (
    ParsedJD,
    ParsedCandidate,
    CandidateScorecard,
    DimensionScore,
    RecommendationEnum,
)
from models.rubric import DEFAULT_WEIGHTS, HIRE_THRESHOLD, HOLD_THRESHOLD
from utils.security import clamp_score
from utils.logger import log_candidate_scored, log_score_overridden

load_dotenv()

_SYSTEM_PROMPT = (Path(__file__).parent.parent / "prompts" / "scoring_system.txt").read_text()
_CLIENT: Optional[Groq] = None

GROQ_MODEL = "llama-3.3-70b-versatile"

VALID_DIMENSIONS = {
    "skills_match",
    "experience_relevance",
    "education_certs",
    "project_portfolio",
    "communication_quality",
}


def _get_client() -> Groq:
    global _CLIENT
    if _CLIENT is None:
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise ValueError("GROQ_API_KEY not set.")
        _CLIENT = Groq(api_key=api_key)
    return _CLIENT


def _build_context(jd: ParsedJD, candidate: ParsedCandidate) -> str:
    """Build a compact, PII-safe context block for the scoring prompt."""
    return f"""JOB DESCRIPTION:
Role: {jd.role_title}
Required Skills: {', '.join(jd.required_skills)}
Preferred Skills: {', '.join(jd.preferred_skills)}
Min Experience: {jd.min_experience_years} years
Education Required: {jd.education_requirement}
Responsibilities: {'; '.join(jd.responsibilities[:5])}

CANDIDATE PROFILE:
Years of Experience: {candidate.years_experience}
Current Role: {candidate.current_role or 'Not specified'}
Education: {candidate.education}
Skills: {', '.join(candidate.skills)}
Portfolio Links: {', '.join(candidate.portfolio_links) if candidate.portfolio_links else 'None'}
"""


def _compute_weighted_total(scorecard_data: dict, weights: dict) -> float:
    return round(
        scorecard_data["skills_match"].score * weights["skills_match"]
        + scorecard_data["experience_relevance"].score * weights["experience_relevance"]
        + scorecard_data["education_certs"].score * weights["education_certs"]
        + scorecard_data["project_portfolio"].score * weights["project_portfolio"]
        + scorecard_data["communication_quality"].score * weights["communication_quality"],
        3,
    )


def _recommend(total: float) -> RecommendationEnum:
    if total >= HIRE_THRESHOLD:
        return RecommendationEnum.HIRE
    elif total >= HOLD_THRESHOLD:
        return RecommendationEnum.HOLD
    return RecommendationEnum.REJECT


def score_candidate(
    jd: ParsedJD,
    candidate: ParsedCandidate,
    weights: Optional[dict] = None,
) -> CandidateScorecard:
    """
    Score a candidate against a JD across 5 weighted dimensions.

    Args:
        jd: Parsed job description.
        candidate: Parsed candidate profile.
        weights: Optional custom weights dict (must sum to ~1.0).

    Returns:
        CandidateScorecard with all dimension scores and recommendation.
    """
    if weights is None:
        weights = DEFAULT_WEIGHTS

    context = _build_context(jd, candidate)

    dry_run = os.getenv("DRY_RUN", "false").lower() == "true"

    if dry_run:
        overlap = len(set(candidate.skills) & set(jd.required_skills))
        ratio = min(overlap / max(len(jd.required_skills), 1), 1.0)
        sm = round(ratio * 9 + 1, 1)
        er = min(round(candidate.years_experience / max(jd.min_experience_years, 1) * 7, 1), 10.0)
        ec = 6.0 if "BSc" in candidate.education or "MSc" in candidate.education else 4.0
        pp = 7.0 if candidate.portfolio_links else 3.0
        cq = 7.5

        scores_raw = {
            "skills_match": {"score": sm, "justification": f"{overlap} of {len(jd.required_skills)} required skills matched."},
            "experience_relevance": {"score": er, "justification": f"{candidate.years_experience} years experience vs {jd.min_experience_years} required."},
            "education_certs": {"score": ec, "justification": f"Education: {candidate.education}."},
            "project_portfolio": {"score": pp, "justification": f"Portfolio links: {len(candidate.portfolio_links)}."},
            "communication_quality": {"score": cq, "justification": "Resume is clearly structured."},
        }
    else:
        client = _get_client()
        response = client.chat.completions.create(
            model=GROQ_MODEL,
            max_tokens=1024,
            temperature=0.1,
            messages=[
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": context},
            ],
        )
        raw_json = response.choices[0].message.content.strip()
        if raw_json.startswith("```"):
            lines = raw_json.split("\n")
            lines = [l for l in lines if not l.strip().startswith("```")]
            raw_json = "\n".join(lines)
        scores_raw = json.loads(raw_json)

    # Build DimensionScore objects with clamped scores
    dimension_scores = {}
    for dim in VALID_DIMENSIONS:
        dim_data = scores_raw.get(dim, {"score": 0.0, "justification": "Not evaluated."})
        dimension_scores[dim] = DimensionScore(
            score=clamp_score(dim_data.get("score", 0.0)),
            justification=str(dim_data.get("justification", ""))[:300],
        )

    weighted_total = _compute_weighted_total(dimension_scores, weights)
    recommendation = _recommend(weighted_total)

    scorecard = CandidateScorecard(
        candidate=candidate,
        weighted_total=weighted_total,
        recommendation=recommendation,
        **dimension_scores,
    )

    log_candidate_scored(
        candidate_hash=candidate.raw_text_hash,
        total_score=weighted_total,
        recommendation=recommendation.value,
    )

    return scorecard


def score_all(
    jd: ParsedJD,
    candidates: list[ParsedCandidate],
    weights: Optional[dict] = None,
) -> list[CandidateScorecard]:
    """
    Score all candidates, sort by weighted_total descending, and assign ranks.
    """
    scorecards = []
    for candidate in candidates:
        try:
            sc = score_candidate(jd, candidate, weights)
            scorecards.append(sc)
        except Exception as e:
            print(f"[Warning] Scoring failed for {candidate.raw_text_hash}: {e}")

    scorecards.sort(key=lambda x: x.weighted_total, reverse=True)

    for i, sc in enumerate(scorecards):
        sc.rank = i + 1

    shortlisted = sum(1 for sc in scorecards if sc.recommendation == RecommendationEnum.HIRE)
    print(f"[Scoring] Scored {len(scorecards)} candidates. Shortlisted: {shortlisted}.")

    return scorecards


def apply_override(
    scorecard: CandidateScorecard,
    dimension: str,
    new_score: float,
    reason: str,
    reviewer_id: str,
) -> CandidateScorecard:
    """
    Allow HR to override a dimension score. Logs the change with timestamp.
    """
    if dimension not in VALID_DIMENSIONS:
        raise ValueError(f"Invalid dimension '{dimension}'. Must be one of: {VALID_DIMENSIONS}")

    clamped = clamp_score(new_score)
    dim_score: DimensionScore = getattr(scorecard, dimension)
    old_score = dim_score.score

    updated_dim = DimensionScore(
        score=clamped,
        justification=dim_score.justification,
        overridden=True,
        override_reason=reason,
        override_by=reviewer_id,
        override_at=datetime.now(timezone.utc),
    )
    setattr(scorecard, dimension, updated_dim)

    dimension_scores = {d: getattr(scorecard, d) for d in VALID_DIMENSIONS}
    new_total = _compute_weighted_total(dimension_scores, DEFAULT_WEIGHTS)
    scorecard.weighted_total = new_total
    scorecard.recommendation = _recommend(new_total)

    log_score_overridden(
        candidate_hash=scorecard.candidate.raw_text_hash,
        dimension=dimension,
        old_score=old_score,
        new_score=clamped,
        reason=reason,
        reviewer=reviewer_id,
    )

    return scorecard
