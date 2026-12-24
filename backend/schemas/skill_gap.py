"""Pydantic schemas for Skill Gap Analysis APIs, snapshots, recommendations, and profiles."""

from datetime import datetime
from typing import Any, Literal, Optional
import uuid

from pydantic import BaseModel, Field

from schemas.agent import AgentExecutionSummary
from schemas.company_requirements import CompanyRequirementSnapshot
from schemas.eligibility import EligibilityEvaluation

SkillStatus = Literal[
    "sufficient",
    "needs_improvement",
    "missing",
    "recorded_zero",
    "unrated",
    "needs_review",
    "additional",
]

PriorityGroup = Literal[
    "High Priority",
    "Medium Priority",
    "Low Priority",
    "Already Satisfied",
    "Needs Review",
]


class SkillRecordInput(BaseModel):
    """Analysis-ready representation of a user's recorded skill."""

    user_skill_id: Optional[str] = None
    skill_id: Optional[str] = None
    name: str
    normalized_name: str
    category: Optional[str] = None
    proficiency_level: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    source: str = "manual"
    has_verified_evidence: bool = False
    is_ambiguous_combined: bool = False


class ProfileSnapshot(BaseModel):
    """Constructed by Profile Agent (no secrets, no password hashes)."""

    user_id: str
    degree: Optional[str] = None
    branch: Optional[str] = None
    cgpa: Optional[float] = None
    graduation_year: Optional[int] = None
    experience_years: Optional[float] = None
    career_interests: list[str] = Field(default_factory=list)
    target_company_id: Optional[str] = None
    target_role_id: Optional[str] = None
    skills: list[SkillRecordInput] = Field(default_factory=list)
    unsynchronized_resume_skills: list[str] = Field(default_factory=list)
    ambiguous_skill_entries: list[str] = Field(default_factory=list)
    missing_profile_fields: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    completeness_percent: float = 0.0


class SkillEvaluationItem(BaseModel):
    skill_id: Optional[str] = None
    name: str
    category: Optional[str] = None
    requirement_type: Literal["required", "recommended", "company_unscored", "additional"] = "required"
    match_method: Optional[str] = None
    user_proficiency: Optional[float] = None
    target_proficiency: Optional[float] = None
    absolute_gap: Optional[float] = None
    relative_gap: Optional[float] = None
    fulfillment: Optional[float] = None
    importance_weight: Optional[float] = None
    priority_score: float = 0.0
    priority_group: PriorityGroup = "Needs Review"
    status: SkillStatus
    source: Optional[str] = None
    reason: str = ""
    supporting_resource: Optional[dict[str, Any]] = None


class SkillRecommendationItem(BaseModel):
    skill_id: Optional[str] = None
    skill_name: str
    recommendation_type: Literal[
        "strength",
        "missing_skill",
        "improvement",
        "project_idea",
        "company_prep",
        "next_action",
    ]
    explanation: str
    suggested_action: str
    source_ids: list[str] = Field(default_factory=list)


class RecommendationLLMOutput(BaseModel):
    """Strict structured output expected from the Groq LLM for Recommendation Agent."""

    summary: str = Field(..., min_length=10)
    strengths_summary: str = ""
    recommendations: list[SkillRecommendationItem] = Field(default_factory=list)
    project_suggestions: list[str] = Field(default_factory=list)
    next_action: str = ""


class SkillGapSummaryCounts(BaseModel):
    total_scorable_skills: int = 0
    total_required_skills: int = 0
    total_recommended_skills: int = 0
    sufficient_skills: int = 0
    underdeveloped_skills: int = 0
    missing_skills: int = 0
    recorded_zero_skills: int = 0
    unrated_skills: int = 0
    needs_review_skills: int = 0
    additional_skills: int = 0


class SkillGapAnalyzeRequest(BaseModel):
    role_id: uuid.UUID
    company_id: Optional[uuid.UUID] = None
    include_live_requirements: bool = False
    include_ai_recommendations: bool = False


class SkillGapAnalysisResponse(BaseModel):
    analysis_id: str
    status: Literal["completed", "partial"]
    created_at: datetime
    target_role_id: str
    target_role: str
    target_company_id: Optional[str] = None
    target_company: Optional[str] = None
    skill_alignment: Optional[float] = None
    evidence_coverage: Optional[float] = None
    required_skill_alignment: Optional[float] = None
    recommended_skill_alignment: Optional[float] = None
    summary: SkillGapSummaryCounts
    skills: list[SkillEvaluationItem]
    priority_skills: list[SkillEvaluationItem]
    category_radar: list[dict[str, Any]] = Field(default_factory=list)
    eligibility: EligibilityEvaluation
    company_requirements: Optional[CompanyRequirementSnapshot] = None
    recommendation_status: Literal["completed", "rule_based_fallback", "skipped", "failed"] = "skipped"
    recommendation_summary: str = ""
    recommendations: list[SkillRecommendationItem] = Field(default_factory=list)
    project_suggestions: list[str] = Field(default_factory=list)
    sources: list[dict[str, Any]] = Field(default_factory=list)
    agent_summaries: list[AgentExecutionSummary] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    algorithm_version: str = "1.0"
    is_outdated: bool = False


class SkillGapHistoryItem(BaseModel):
    analysis_id: str
    created_at: datetime
    target_role_id: str
    target_role: str
    target_company_id: Optional[str] = None
    target_company: Optional[str] = None
    skill_alignment: Optional[float] = None
    missing_skills_count: int = 0
    priority_skills_count: int = 0
    status: str = "completed"
    recommendation_status: str = "skipped"


class SkillGapOptionsResponse(BaseModel):
    roles: list[dict[str, Any]]
    companies: list[dict[str, Any]]
    company_role_links: list[dict[str, Any]]
    web_agent_enabled: bool
    ai_recommendations_enabled: bool
    tavily_configured: bool
