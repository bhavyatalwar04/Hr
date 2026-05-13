"""Pydantic models for all data flowing through TalentIQ."""

from pydantic import BaseModel, Field, field_validator
from typing import Optional
from datetime import datetime
from enum import Enum


class RecommendationEnum(str, Enum):
    HIRE = "HIRE"
    HOLD = "HOLD"
    REJECT = "REJECT"


class ParsedJD(BaseModel):
    role_title: str
    required_skills: list[str]
    preferred_skills: list[str]
    min_experience_years: int
    education_requirement: str
    responsibilities: list[str]
    nice_to_have: list[str]


class ParsedCandidate(BaseModel):
    name: str
    email: Optional[str] = None
    years_experience: float
    current_role: Optional[str] = None
    education: str
    skills: list[str]
    portfolio_links: list[str]
    raw_text_hash: str  # SHA-256 of original for audit — never store PII in logs


class DimensionScore(BaseModel):
    score: float = Field(ge=0, le=10)
    justification: str = Field(max_length=300)
    overridden: bool = False
    override_reason: Optional[str] = None
    override_by: Optional[str] = None
    override_at: Optional[datetime] = None


class CandidateScorecard(BaseModel):
    candidate: ParsedCandidate
    skills_match: DimensionScore
    experience_relevance: DimensionScore
    education_certs: DimensionScore
    project_portfolio: DimensionScore
    communication_quality: DimensionScore
    weighted_total: float
    recommendation: RecommendationEnum
    rank: Optional[int] = None

    @property
    def weighted_total_computed(self) -> float:
        return round(
            self.skills_match.score * 0.30
            + self.experience_relevance.score * 0.25
            + self.education_certs.score * 0.15
            + self.project_portfolio.score * 0.20
            + self.communication_quality.score * 0.10,
            2,
        )


class ShortlistReport(BaseModel):
    job_title: str
    generated_at: datetime
    total_candidates: int
    shortlisted: int
    scorecards: list[CandidateScorecard]
    override_log: list[dict] = []
