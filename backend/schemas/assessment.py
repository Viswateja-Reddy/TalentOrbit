"""Typed Pydantic schemas for Phase 9 Practice Tests & Assessment Engine.

CRITICAL SECURITY SEPARATION:
- ``QuestionDeliveryResponse`` NEVER exposes ``correct_option_id``, ``correct_answer``,
  ``explanation``, ``distractor_explanations``, or ``is_correct``.
- ``QuestionReviewResponse`` is returned strictly after an attempt is finalized
  (``submitted`` or ``expired``).
"""

from datetime import datetime
from typing import Any, Literal, Optional
import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator

AssessmentMode = Literal[
    "skill",
    "topic",
    "role",
    "skill_gap",
    "roadmap",
    "company",
    "mixed",
    "retry_incorrect",
]
DifficultyMode = Literal["easy", "medium", "hard", "mixed", "adaptive"]
AssessmentStatus = Literal[
    "draft",
    "ready",
    "in_progress",
    "submitted",
    "expired",
    "abandoned",
]
ReportReason = Literal[
    "incorrect_answer_key",
    "ambiguous_wording",
    "incorrect_explanation",
    "technical_issue",
]


class AssessmentOptionPublic(BaseModel):
    id: str
    text: str


class AssessmentConfigRequest(BaseModel):
    assessment_mode: AssessmentMode = "skill"
    title: Optional[str] = Field(default=None, max_length=255)
    role_id: Optional[uuid.UUID] = None
    company_id: Optional[uuid.UUID] = None
    skill_gap_analysis_id: Optional[uuid.UUID] = None
    roadmap_id: Optional[uuid.UUID] = None
    roadmap_topic_id: Optional[uuid.UUID] = None
    roadmap_week_number: Optional[int] = Field(default=None, ge=1, le=52)
    skills: list[str] = Field(default_factory=list, max_length=30)
    topics: list[str] = Field(default_factory=list, max_length=30)
    question_count: int = Field(default=10, ge=1, le=50)
    difficulty: DifficultyMode = "mixed"
    is_timed: bool = False
    time_limit_minutes: Optional[int] = Field(default=None, ge=1, le=180)
    shuffle_questions: bool = True
    shuffle_options: bool = True
    negative_marking_enabled: bool = False
    negative_mark_penalty: float = Field(default=0.25, ge=0.0, le=1.0)
    ai_generation_enabled: bool = False
    ai_consent: bool = False
    ai_explanations_enabled: bool = False
    allow_partial_count: bool = False

    @field_validator("time_limit_minutes")
    @classmethod
    def _validate_time(cls, v: Optional[int], info) -> Optional[int]:
        if info.data.get("is_timed") and v is None:
            return 15
        return v


class AssessmentPreviewResponse(BaseModel):
    title: str
    assessment_mode: AssessmentMode
    target_role: Optional[str] = None
    target_company: Optional[str] = None
    selected_skills: list[str] = Field(default_factory=list)
    selected_topics: list[str] = Field(default_factory=list)
    requested_question_count: int
    available_question_count: int
    planned_question_count: int
    difficulty_mode: DifficultyMode
    difficulty_distribution: dict[str, int] = Field(default_factory=dict)
    is_timed: bool
    time_limit_minutes: Optional[int] = None
    max_marks: float
    negative_marking_enabled: bool
    negative_mark_penalty: float
    generation_source: str
    can_start: bool
    insufficient_inventory: bool = False
    warnings: list[str] = Field(default_factory=list)
    alternatives: list[str] = Field(default_factory=list)
    instructions: list[str] = Field(default_factory=list)


class QuestionDeliveryResponse(BaseModel):
    """Safe active-exam question payload — NEVER contains answer keys or explanations."""

    model_config = ConfigDict(extra="forbid")

    id: uuid.UUID
    question_number: int
    skill_name: Optional[str] = None
    topic: Optional[str] = None
    difficulty: str
    category: Optional[str] = None
    question_text: str
    options: list[AssessmentOptionPublic]
    selected_option_id: Optional[str] = None
    answer_status: str = "unanswered"
    marked_for_review: bool = False
    last_saved_at: Optional[datetime] = None
    source_type: str = "talentorbit_curated"


class AssessmentSessionResponse(BaseModel):
    """Active test delivery response strictly excluding all answer keys."""

    model_config = ConfigDict(extra="forbid")

    id: uuid.UUID
    title: str
    assessment_mode: str
    status: str
    difficulty: str
    is_timed: bool
    time_limit_seconds: Optional[int] = None
    started_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    remaining_seconds: Optional[int] = None
    server_time_utc: datetime
    total_questions: int
    answered_count: int
    marked_count: int
    unanswered_count: int
    negative_marking_enabled: bool
    negative_mark_penalty: float
    generation_source: str
    questions: list[QuestionDeliveryResponse]


class SaveResponseRequest(BaseModel):
    selected_option_id: Optional[str] = Field(default=None, max_length=10)
    clear: bool = False


class SaveResponseResult(BaseModel):
    question_id: uuid.UUID
    selected_option_id: Optional[str] = None
    answer_status: str
    marked_for_review: bool
    last_saved_at: datetime
    answered_count: int
    unanswered_count: int


class ToggleReviewRequest(BaseModel):
    marked_for_review: bool


class QuestionReviewResponse(BaseModel):
    """Post-submission review payload containing answer key & explanation."""

    id: uuid.UUID
    question_number: int
    skill_name: Optional[str] = None
    topic: Optional[str] = None
    difficulty: str
    category: Optional[str] = None
    question_text: str
    options: list[AssessmentOptionPublic]
    selected_option_id: Optional[str] = None
    correct_option_id: str
    is_correct: Optional[bool] = None
    answer_status: str
    marked_for_review: bool
    explanation: Optional[str] = None
    source_type: str
    source_references: list[str] = Field(default_factory=list)


class SkillPerformanceItem(BaseModel):
    skill_name: str
    skill_id: Optional[str] = None
    assigned: int
    attempted: int
    correct: int
    incorrect: int
    unanswered: int
    score_percentage: float
    attempted_accuracy: Optional[float] = None
    performance_band: str
    evidence_note: str
    difficulty_distribution: dict[str, int] = Field(default_factory=dict)


class TopicPerformanceItem(BaseModel):
    topic: str
    skill_name: Optional[str] = None
    assigned: int
    attempted: int
    correct: int
    score_percentage: float


class AssessmentSummaryItem(BaseModel):
    id: uuid.UUID
    title: str
    assessment_mode: str
    status: str
    difficulty: str
    target_role: Optional[str] = None
    target_company: Optional[str] = None
    selected_skills: list[str] = Field(default_factory=list)
    total_questions: int
    attempted_questions: Optional[int] = None
    correct_answers: Optional[int] = None
    incorrect_answers: Optional[int] = None
    unanswered_questions: Optional[int] = None
    score: Optional[float] = None
    attempt_accuracy: Optional[float] = None
    earned_marks: Optional[float] = None
    max_marks: Optional[float] = None
    is_timed: bool
    time_limit_seconds: Optional[int] = None
    time_spent_seconds: Optional[int] = None
    generation_source: str
    counts_for_evidence: bool
    started_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    submitted_at: Optional[datetime] = None
    created_at: datetime


class AssessmentResultResponse(AssessmentSummaryItem):
    negative_marking_enabled: bool
    negative_mark_penalty: float
    scoring_policy: str
    attempt_rate: float
    per_skill_performance: list[SkillPerformanceItem] = Field(default_factory=list)
    per_topic_performance: list[TopicPerformanceItem] = Field(default_factory=list)
    difficulty_performance: dict[str, dict[str, Any]] = Field(default_factory=dict)
    strongest_skills: list[str] = Field(default_factory=list)
    weakest_skills: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    skill_gap_analysis_id: Optional[uuid.UUID] = None
    roadmap_id: Optional[uuid.UUID] = None
    evidence_summary: list[dict[str, Any]] = Field(default_factory=list)


class AssessmentReviewPayload(BaseModel):
    assessment_id: uuid.UUID
    title: str
    status: str
    score: Optional[float] = None
    questions: list[QuestionReviewResponse]


class AssessmentHistoryResponse(BaseModel):
    items: list[AssessmentSummaryItem]
    total: int
    page: int
    page_size: int
    has_more: bool


class AssessmentReportQuestionRequest(BaseModel):
    reason: ReportReason
    details: Optional[str] = Field(default=None, max_length=1000)


class AIGeneratedMCQ(BaseModel):
    question: str = Field(min_length=15, max_length=1000)
    options: list[AssessmentOptionPublic] = Field(min_length=4, max_length=4)
    correct_option_id: Literal["a", "b", "c", "d"]
    explanation: str = Field(min_length=10, max_length=1200)
    skill: str = Field(min_length=1, max_length=150)
    topic: str = Field(min_length=1, max_length=180)
    difficulty: Literal["easy", "medium", "hard"]
    source_references: list[str] = Field(default_factory=list, max_length=5)


class AIGeneratedBatch(BaseModel):
    questions: list[AIGeneratedMCQ] = Field(min_length=1, max_length=10)
