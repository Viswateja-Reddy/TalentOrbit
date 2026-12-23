"""Pydantic v2 structured output schema for AI resume extraction."""

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

RESUME_SCHEMA_VERSION = "v1.0"


class _StrictAIModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ExtractedTechnicalSkill(_StrictAIModel):
    name: str = Field(..., min_length=1, max_length=150)
    category: str = Field(default="Other Technical", max_length=80)
    evidence_type: Literal["explicit", "demonstrated"] = "explicit"
    evidence_text: Optional[str] = Field(default=None, max_length=500)
    source_section: Optional[str] = Field(default=None, max_length=100)


class ExtractedSoftSkill(_StrictAIModel):
    name: str = Field(..., min_length=1, max_length=150)
    evidence_type: Literal["explicit", "demonstrated"] = "explicit"
    evidence_text: Optional[str] = Field(default=None, max_length=500)
    source_section: Optional[str] = Field(default=None, max_length=100)


class ExtractedEducation(_StrictAIModel):
    institution: Optional[str] = Field(default=None, max_length=255)
    degree: Optional[str] = Field(default=None, max_length=150)
    branch: Optional[str] = Field(default=None, max_length=150)
    start_year: Optional[int] = Field(default=None, ge=1950, le=2100)
    end_year: Optional[int] = Field(default=None, ge=1950, le=2100)
    grade_value: Optional[float] = None
    grade_scale: Optional[str] = Field(default=None, max_length=40)
    grade_type: Optional[Literal["cgpa", "gpa", "percentage", "other"]] = None
    evidence_text: Optional[str] = Field(default=None, max_length=500)


class ExtractedExperience(_StrictAIModel):
    organization: Optional[str] = Field(default=None, max_length=200)
    role: Optional[str] = Field(default=None, max_length=200)
    employment_type: Optional[Literal["full_time", "part_time", "internship", "contract", "other"]] = None
    start_date: Optional[str] = Field(default=None, max_length=60)
    end_date: Optional[str] = Field(default=None, max_length=60)
    is_current: bool = False
    responsibilities: list[str] = Field(default_factory=list, max_length=20)
    technologies: list[str] = Field(default_factory=list, max_length=30)
    evidence_text: Optional[str] = Field(default=None, max_length=500)


class ExtractedProject(_StrictAIModel):
    title: Optional[str] = Field(default=None, max_length=200)
    description: Optional[str] = Field(default=None, max_length=1000)
    technologies: list[str] = Field(default_factory=list, max_length=30)
    contributions: list[str] = Field(default_factory=list, max_length=20)
    evidence_text: Optional[str] = Field(default=None, max_length=500)


class ExtractedCertification(_StrictAIModel):
    name: Optional[str] = Field(default=None, max_length=255)
    issuer: Optional[str] = Field(default=None, max_length=200)
    issued_date: Optional[str] = Field(default=None, max_length=60)
    evidence_text: Optional[str] = Field(default=None, max_length=500)


class ImprovementSuggestion(_StrictAIModel):
    section: str = Field(..., max_length=100)
    observation: Optional[str] = Field(default=None, max_length=600)
    recommendation: Optional[str] = Field(default=None, max_length=800)
    evidence_text: Optional[str] = Field(default=None, max_length=500)


class ResumeAnalysisOutput(_StrictAIModel):
    professional_summary: Optional[str] = Field(default=None, max_length=1500)
    technical_skills: list[ExtractedTechnicalSkill] = Field(default_factory=list, max_length=120)
    soft_skills: list[ExtractedSoftSkill] = Field(default_factory=list, max_length=50)
    education: list[ExtractedEducation] = Field(default_factory=list, max_length=15)
    experience: list[ExtractedExperience] = Field(default_factory=list, max_length=25)
    projects: list[ExtractedProject] = Field(default_factory=list, max_length=25)
    certifications: list[ExtractedCertification] = Field(default_factory=list, max_length=30)
    achievements: list[str] = Field(default_factory=list, max_length=30)
    languages: list[str] = Field(default_factory=list, max_length=20)
    resume_strengths: list[str] = Field(default_factory=list, max_length=20)
    improvement_suggestions: list[ImprovementSuggestion] = Field(default_factory=list, max_length=25)
    extraction_warnings: list[str] = Field(default_factory=list, max_length=30)
