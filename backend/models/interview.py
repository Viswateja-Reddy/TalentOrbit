"""Mock interview session and response models (extended for Phase 10)."""

from datetime import datetime
from typing import TYPE_CHECKING, Any, Optional
import uuid

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    ForeignKeyConstraint,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base, CreatedAtMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from models.career_role import CareerRole
    from models.company import Company
    from models.practice_test import PracticeTest
    from models.resume import Resume
    from models.roadmap import Roadmap
    from models.skill_gap import SkillGapAnalysis
    from models.user import User


class Interview(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """AI mock interview session, lifecycle metadata, and rubric scores (0 to 10 scale)."""

    __tablename__ = "interviews"
    __table_args__ = (
        CheckConstraint(
            "technical_score IS NULL OR (technical_score >= 0.0 AND technical_score <= 10.0)",
            name="technical_score_range",
        ),
        CheckConstraint(
            "communication_score IS NULL OR (communication_score >= 0.0 AND communication_score <= 10.0)",
            name="communication_score_range",
        ),
        CheckConstraint(
            "problem_solving_score IS NULL OR (problem_solving_score >= 0.0 AND problem_solving_score <= 10.0)",
            name="problem_solving_score_range",
        ),
        CheckConstraint(
            "cultural_fit_score IS NULL OR (cultural_fit_score >= 0.0 AND cultural_fit_score <= 10.0)",
            name="cultural_fit_score_range",
        ),
        CheckConstraint(
            "overall_score IS NULL OR (overall_score >= 0.0 AND overall_score <= 10.0)",
            name="overall_score_range",
        ),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    company_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("companies.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    role_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("career_roles.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    resume_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("resumes.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    skill_gap_analysis_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("skill_gap_analyses.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    roadmap_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("roadmaps.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    source_assessment_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("practice_tests.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    title: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    interview_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    difficulty: Mapped[str] = mapped_column(String(50), nullable=False, default="medium")
    experience_level: Mapped[str] = mapped_column(String(40), nullable=False, default="fresher")
    interaction_mode: Mapped[str] = mapped_column(String(30), nullable=False, default="text")
    interviewer_style: Mapped[str] = mapped_column(String(30), nullable=False, default="professional")
    feedback_mode: Mapped[str] = mapped_column(String(30), nullable=False, default="practice")
    target_skills: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)
    selected_topics: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)

    requested_question_count: Mapped[int] = mapped_column(Integer, nullable=False, default=5)
    actual_question_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    follow_up_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    max_follow_ups_per_question: Mapped[int] = mapped_column(Integer, nullable=False, default=2)
    max_total_follow_ups: Mapped[int] = mapped_column(Integer, nullable=False, default=4)

    is_timed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    duration_seconds: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    deadline_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True, index=True
    )
    paused_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    total_paused_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    time_spent_seconds: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    generation_mode: Mapped[str] = mapped_column(String(40), nullable=False, default="curated")
    ai_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    ai_consent: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    rubric_version: Mapped[str] = mapped_column(
        String(40), nullable=False, default="interview_rubric_v1"
    )

    status: Mapped[str] = mapped_column(
        String(40), nullable=False, default="ready", index=True
    )
    technical_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    communication_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    problem_solving_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    cultural_fit_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    overall_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    dimension_scores: Mapped[Optional[dict[str, float]]] = mapped_column(JSON, nullable=True)
    skill_scores: Mapped[Optional[list[dict[str, Any]]]] = mapped_column(JSON, nullable=True)
    evaluation_coverage_pct: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    evaluated_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    unevaluated_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    feedback: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    config_snapshot: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    session_revision: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    started_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    user: Mapped["User"] = relationship(back_populates="interviews")
    company: Mapped[Optional["Company"]] = relationship()
    role: Mapped[Optional["CareerRole"]] = relationship()
    resume: Mapped[Optional["Resume"]] = relationship()
    skill_gap_analysis: Mapped[Optional["SkillGapAnalysis"]] = relationship()
    roadmap: Mapped[Optional["Roadmap"]] = relationship()
    source_assessment: Mapped[Optional["PracticeTest"]] = relationship()
    responses: Mapped[list["InterviewResponse"]] = relationship(
        back_populates="interview",
        cascade="all, delete-orphan",
        order_by="InterviewResponse.question_number",
    )


class InterviewResponse(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Individual question turn, draft/submitted answer, evaluation, and follow-up link."""

    __tablename__ = "interview_responses"
    __table_args__ = (
        UniqueConstraint("interview_id", "question_number", name="interview_question_number"),
        UniqueConstraint("id", "interview_id", name="response_id_interview_pair"),
        ForeignKeyConstraint(
            ["parent_response_id", "interview_id"],
            ["interview_responses.id", "interview_responses.interview_id"],
            ondelete="SET NULL",
            name="fk_interview_responses_parent_same_interview",
        ),
        CheckConstraint("question_number > 0", name="question_number_positive"),
        CheckConstraint(
            "answer_score IS NULL OR (answer_score >= 0.0 AND answer_score <= 10.0)",
            name="answer_score_range",
        ),
    )

    interview_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("interviews.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    question_number: Mapped[int] = mapped_column(Integer, nullable=False)
    question_bank_id: Mapped[Optional[str]] = mapped_column(String(120), nullable=True, index=True)
    question_category: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    rubric_type: Mapped[str] = mapped_column(String(40), nullable=False, default="technical")
    skill_names: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)
    difficulty: Mapped[str] = mapped_column(String(30), nullable=False, default="medium")
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    generation_source: Mapped[str] = mapped_column(String(40), nullable=False, default="curated")

    draft_answer: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    user_answer: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    input_mode: Mapped[str] = mapped_column(String(30), nullable=False, default="text")
    is_skipped: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_assisted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    evaluation_status: Mapped[str] = mapped_column(String(40), nullable=False, default="pending")
    evaluation: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    answer_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # Private reference snapshot — NEVER returned in active simulation session payloads
    reference_snapshot: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    displayed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    submitted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    revision_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    is_follow_up: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    parent_response_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), nullable=True, index=True
    )

    interview: Mapped["Interview"] = relationship(
        back_populates="responses",
        foreign_keys=[interview_id],
    )
    parent_response: Mapped[Optional["InterviewResponse"]] = relationship(
        remote_side="InterviewResponse.id",
        back_populates="follow_up_responses",
        foreign_keys=[parent_response_id, interview_id],
        overlaps="interview,responses",
    )
    follow_up_responses: Mapped[list["InterviewResponse"]] = relationship(
        back_populates="parent_response",
        foreign_keys=[parent_response_id, interview_id],
        overlaps="interview,responses",
    )
