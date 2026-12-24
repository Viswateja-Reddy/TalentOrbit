"""Typed Pydantic schemas for Phase 10 AI Mock Interview System.

CRITICAL SECURITY SEPARATION:
- Active simulation turn payloads (``InterviewTurnPublic``) NEVER expose
  ``reference_snapshot``, ``reference_answer``, ``expected_key_points``, or
  ``common_misconceptions``.
"""

from datetime import datetime
from typing import Any, Literal, Optional
import uuid

from pydantic import BaseModel, ConfigDict, Field

InterviewType = Literal[
    "technical",
    "behavioral",
    "role",
    "resume",
    "project",
    "company",
    "skill_gap",
    "roadmap",
    "assessment",
    "mixed",
]
InterviewDifficulty = Literal["easy", "medium", "hard", "mixed", "adaptive"]
ExperienceLevel = Literal["student", "fresher", "junior", "intermediate"]
InteractionMode = Literal["text", "voice", "hybrid"]
InterviewerStyle = Literal["supportive", "professional", "challenging"]
FeedbackMode = Literal["practice", "simulation"]
InputMode = Literal["text", "voice"]


class InterviewConfigRequest(BaseModel):
    interview_type: InterviewType = "technical"
    title: Optional[str] = Field(default=None, max_length=255)
    role_id: Optional[uuid.UUID] = None
    company_id: Optional[uuid.UUID] = None
    resume_id: Optional[uuid.UUID] = None
    skill_gap_analysis_id: Optional[uuid.UUID] = None
    roadmap_id: Optional[uuid.UUID] = None
    source_assessment_id: Optional[uuid.UUID] = None
    skills: list[str] = Field(default_factory=list, max_length=25)
    topics: list[str] = Field(default_factory=list, max_length=25)
    project_description: Optional[str] = Field(default=None, max_length=2000)
    difficulty: InterviewDifficulty = "mixed"
    experience_level: ExperienceLevel = "fresher"
    interaction_mode: InteractionMode = "text"
    interviewer_style: InterviewerStyle = "professional"
    feedback_mode: FeedbackMode = "practice"
    question_count: int = Field(default=5, ge=1, le=20)
    max_follow_ups_per_question: int = Field(default=2, ge=0, le=2)
    is_timed: bool = False
    duration_minutes: Optional[int] = Field(default=None, ge=5, le=120)
    ai_enabled: bool = False
    ai_consent: bool = False
    follow_ups_enabled: bool = True
    allow_partial_count: bool = False


class InterviewPreviewResponse(BaseModel):
    title: str
    interview_type: InterviewType
    target_role: Optional[str] = None
    target_company: Optional[str] = None
    selected_skills: list[str] = Field(default_factory=list)
    difficulty: InterviewDifficulty
    experience_level: ExperienceLevel
    interaction_mode: InteractionMode
    feedback_mode: FeedbackMode
    requested_question_count: int
    available_question_count: int
    planned_question_count: int
    max_total_follow_ups: int
    is_timed: bool
    duration_minutes: Optional[int] = None
    ai_enabled: bool
    can_start: bool
    insufficient_inventory: bool = False
    warnings: list[str] = Field(default_factory=list)
    context_summary: list[str] = Field(default_factory=list)
    instructions: list[str] = Field(default_factory=list)


class InterviewTurnPublic(BaseModel):
    """Safe active-interview turn payload — excludes private reference answers & rubrics."""

    model_config = ConfigDict(extra="forbid")

    id: uuid.UUID
    question_number: int
    question_category: Optional[str] = None
    rubric_type: str = "technical"
    skill_names: list[str] = Field(default_factory=list)
    difficulty: str = "medium"
    question_text: str
    generation_source: str = "curated"
    is_follow_up: bool = False
    parent_response_id: Optional[uuid.UUID] = None
    draft_answer: Optional[str] = None
    user_answer: Optional[str] = None
    input_mode: str = "text"
    is_skipped: bool = False
    evaluation_status: str = "pending"
    displayed_at: Optional[datetime] = None
    submitted_at: Optional[datetime] = None


class InterviewSessionResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: uuid.UUID
    title: str
    interview_type: str
    status: str
    difficulty: str
    experience_level: str
    interaction_mode: str
    interviewer_style: str
    feedback_mode: str
    target_skills: list[str] = Field(default_factory=list)
    primary_question_count: int
    primary_completed_count: int
    follow_up_count: int
    max_total_follow_ups: int
    is_timed: bool
    duration_seconds: Optional[int] = None
    started_at: Optional[datetime] = None
    deadline_at: Optional[datetime] = None
    remaining_seconds: Optional[int] = None
    server_time_utc: datetime
    generation_mode: str
    ai_enabled: bool
    turns: list[InterviewTurnPublic]


class SaveDraftRequest(BaseModel):
    draft_answer: str = Field(max_length=8000)
    input_mode: InputMode = "text"


class SubmitAnswerRequest(BaseModel):
    answer_text: str = Field(min_length=1, max_length=8000)
    input_mode: InputMode = "text"


class SubmitAnswerResponse(BaseModel):
    turn: InterviewTurnPublic
    evaluation_status: str
    answer_score: Optional[float] = None
    follow_up_created: bool = False
    follow_up_turn: Optional[InterviewTurnPublic] = None
    practice_feedback: Optional[dict[str, Any]] = None
    session_status: str


class InterviewSummaryItem(BaseModel):
    id: uuid.UUID
    title: str
    interview_type: str
    status: str
    difficulty: str
    experience_level: str
    interaction_mode: str
    feedback_mode: str
    target_role: Optional[str] = None
    target_company: Optional[str] = None
    actual_question_count: int
    follow_up_count: int
    overall_score: Optional[float] = None
    evaluation_coverage_pct: Optional[float] = None
    time_spent_seconds: Optional[int] = None
    generation_mode: str
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: datetime


class InterviewTurnReview(BaseModel):
    id: uuid.UUID
    question_number: int
    question_category: Optional[str] = None
    rubric_type: str
    skill_names: list[str] = Field(default_factory=list)
    difficulty: str
    question_text: str
    user_answer: Optional[str] = None
    is_skipped: bool
    is_follow_up: bool
    parent_response_id: Optional[uuid.UUID] = None
    evaluation_status: str
    answer_score: Optional[float] = None
    evaluation: Optional[dict[str, Any]] = None
    reference_answer: Optional[str] = None
    expected_key_points: list[str] = Field(default_factory=list)


class InterviewReportResponse(InterviewSummaryItem):
    technical_score: Optional[float] = None
    communication_score: Optional[float] = None
    problem_solving_score: Optional[float] = None
    cultural_fit_score: Optional[float] = None
    dimension_scores: dict[str, float] = Field(default_factory=dict)
    skill_scores: list[dict[str, Any]] = Field(default_factory=list)
    evaluated_count: int
    unevaluated_count: int
    is_partial_report: bool
    rubric_version: str
    feedback: dict[str, Any] = Field(default_factory=dict)
    turns: list[InterviewTurnReview] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    evidence_summary: list[dict[str, Any]] = Field(default_factory=list)


class InterviewHistoryResponse(BaseModel):
    items: list[InterviewSummaryItem]
    total: int
    page: int
    page_size: int
    has_more: bool


class CompareInterviewsRequest(BaseModel):
    interview_id_a: uuid.UUID
    interview_id_b: uuid.UUID


class EvaluatedDimensionOutput(BaseModel):
    name: str
    score: Optional[float] = Field(default=None, ge=0.0, le=10.0)
    justification: str = Field(min_length=5, max_length=600)
    evidence: Optional[str] = Field(default=None, max_length=400)


class AIEvaluationOutput(BaseModel):
    evaluation_status: Literal["evaluated", "insufficient_evidence"] = "evaluated"
    dimensions: list[EvaluatedDimensionOutput] = Field(min_length=1, max_length=10)
    correct_concepts: list[str] = Field(default_factory=list, max_length=12)
    incorrect_concepts: list[str] = Field(default_factory=list, max_length=10)
    missing_concepts: list[str] = Field(default_factory=list, max_length=12)
    misconceptions: list[str] = Field(default_factory=list, max_length=8)
    strengths: list[str] = Field(default_factory=list, max_length=8)
    weaknesses: list[str] = Field(default_factory=list, max_length=8)
    improvements: list[str] = Field(default_factory=list, max_length=8)
    sentences_to_improve: list[str] = Field(default_factory=list, max_length=6)
    corrected_explanation: Optional[str] = Field(default=None, max_length=1800)
    suggested_improved_answer: Optional[str] = Field(default=None, max_length=2000)
    practical_example: Optional[str] = Field(default=None, max_length=1200)
    recommended_topics: list[str] = Field(default_factory=list, max_length=8)
    evaluation_limitations: list[str] = Field(default_factory=list, max_length=6)
    follow_up_recommended: bool = False
    follow_up_reason: Optional[str] = Field(default=None, max_length=300)
    suggested_follow_up: Optional[str] = Field(default=None, max_length=400)
    confidence: Literal["low", "moderate", "high"] = "moderate"
