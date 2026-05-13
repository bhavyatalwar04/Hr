"""Scoring rubric constants for TalentIQ."""

# Default weights for each scoring dimension (must sum to 1.0)
DEFAULT_WEIGHTS = {
    "skills_match": 0.30,
    "experience_relevance": 0.25,
    "education_certs": 0.15,
    "project_portfolio": 0.20,
    "communication_quality": 0.10,
}

# Human-readable labels
DIMENSION_LABELS = {
    "skills_match": "Skills Match",
    "experience_relevance": "Experience Relevance",
    "education_certs": "Education & Certifications",
    "project_portfolio": "Project Portfolio",
    "communication_quality": "Communication Quality",
}

# Recommendation thresholds (out of 10)
HIRE_THRESHOLD = 7.0
HOLD_THRESHOLD = 4.0

# Score ranges for display
SCORE_MAX = 10.0
SCORE_MIN = 0.0
