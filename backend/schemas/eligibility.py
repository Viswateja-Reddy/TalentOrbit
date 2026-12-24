"""Typed schemas for evidence-backed company eligibility evaluation."""

from typing import Literal, Optional

from pydantic import BaseModel, Field

CriterionStatus = Literal[
    "MET",
    "NOT_MET",
    "UNKNOWN",
    "NOT_APPLICABLE",
    "NEEDS_REVIEW",
]

OverallEligibilityStatus = Literal[
    "MEETS_PUBLISHED_CRITERIA",
    "DOES_NOT_MEET_PUBLISHED_CRITERIA",
    "INSUFFICIENT_INFORMATION",
    "NEEDS_REVIEW",
    "NOT_APPLICABLE",
]


class EligibilityCriterionResult(BaseModel):
    criterion_name: str
    user_value: Optional[str] = None
    published_requirement: Optional[str] = None
    status: CriterionStatus
    explanation: str
    source_url: Optional[str] = None
    last_verified_at: Optional[str] = None
    scope: Optional[str] = None


class EligibilityEvaluation(BaseModel):
    status: OverallEligibilityStatus
    company_name: Optional[str] = None
    role_title: Optional[str] = None
    disclaimer: str = (
        "Eligibility is based on available published requirements and does not guarantee "
        "an interview or job offer."
    )
    criteria: list[EligibilityCriterionResult] = Field(default_factory=list)
