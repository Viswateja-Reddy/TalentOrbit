"""Schemas for Web Agent company requirement extraction and freshness labeling."""

from typing import Literal, Optional

from pydantic import BaseModel, Field

SourceFreshnessLabel = Literal[
    "verified_current_source",
    "cached_verified_source",
    "stale_source",
    "catalog_guidance",
    "unverified",
    "unavailable",
]


class CompanyRequirementSnapshot(BaseModel):
    company_name: str
    role_title: Optional[str] = None
    job_title: Optional[str] = None
    location: Optional[str] = None
    employment_type: Optional[str] = None
    experience_requirement: Optional[str] = None
    required_technical_skills: list[str] = Field(default_factory=list)
    preferred_technical_skills: list[str] = Field(default_factory=list)
    eligible_branches: list[str] = Field(default_factory=list)
    minimum_cgpa: Optional[float] = None
    minimum_percentage: Optional[float] = None
    graduation_year_conditions: Optional[str] = None
    backlog_policy: Optional[str] = None
    source_url: Optional[str] = None
    source_type: str = "catalog_guidance"
    freshness: SourceFreshnessLabel = "unavailable"
    retrieved_at: Optional[str] = None
    notes: list[str] = Field(default_factory=list)
