"""Phase 10.3 interview extension models: simulations, revisions, bookmarks, communication, plans."""

from datetime import datetime
from typing import Any, Optional
import uuid

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base, CreatedAtMixin, UUIDPrimaryKeyMixin, utc_now


class InterviewSimulation(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Parent record for a multi-round Full Recruitment Simulation."""

    __tablename__ = "interview_simulations"
    __table_args__ = (
        CheckConstraint(
            "overall_score IS NULL OR (overall_score >= 0.0 AND overall_score <= 10.0)",
            name="sim_overall_score_range",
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
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(String(40), nullable=False, default="ready", index=True)
    difficulty: Mapped[str] = mapped_column(String(30), nullable=False, default="mixed")
    feedback_mode: Mapped[str] = mapped_column(String(30), nullable=False, default="simulation")
    ai_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    ai_consent: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    overall_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    readiness_band: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    readiness_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    config_snapshot: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    rounds: Mapped[list["InterviewRound"]] = relationship(
        back_populates="simulation",
        cascade="all, delete-orphan",
        order_by="InterviewRound.round_order",
    )


class InterviewRound(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Ordered round inside a multi-round InterviewSimulation."""

    __tablename__ = "interview_rounds"
    __table_args__ = (
        UniqueConstraint("simulation_id", "round_order", name="uq_simulation_round_order"),
        CheckConstraint("round_order > 0", name="round_order_positive"),
        CheckConstraint(
            "round_score IS NULL OR (round_score >= 0.0 AND round_score <= 10.0)",
            name="round_score_range",
        ),
    )

    simulation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("interview_simulations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    interview_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("interviews.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    round_order: Mapped[int] = mapped_column(Integer, nullable=False)
    round_type: Mapped[str] = mapped_column(String(50), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(String(40), nullable=False, default="pending")
    difficulty: Mapped[str] = mapped_column(String(30), nullable=False, default="medium")
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=15)
    question_count: Mapped[int] = mapped_column(Integer, nullable=False, default=4)
    round_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    simulation: Mapped["InterviewSimulation"] = relationship(back_populates="rounds")


class InterviewAnswerRevision(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Separate answer improvement attempts for 'Improve My Answer' (preserves original score)."""

    __tablename__ = "interview_answer_revisions"
    __table_args__ = (
        UniqueConstraint("response_id", "revision_number", name="uq_response_revision_number"),
        CheckConstraint("revision_number > 0", name="revision_number_positive"),
        CheckConstraint(
            "answer_score IS NULL OR (answer_score >= 0.0 AND answer_score <= 10.0)",
            name="rev_answer_score_range",
        ),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    interview_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("interviews.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    response_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("interview_responses.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    revision_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    revised_answer: Mapped[str] = mapped_column(Text, nullable=False)
    evaluation_status: Mapped[str] = mapped_column(String(40), nullable=False, default="self_review")
    answer_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    delta_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    dimension_scores: Mapped[Optional[dict[str, float]]] = mapped_column(JSON, nullable=True)
    evaluation: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    newly_covered_concepts: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)
    remaining_weaknesses: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)


class InterviewBookmark(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Saved interview question snapshot with notes, difficulty flag, and revision tracking."""

    __tablename__ = "interview_bookmarks"

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    response_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("interview_responses.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    question_bank_id: Mapped[Optional[str]] = mapped_column(String(120), nullable=True, index=True)
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    question_category: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    rubric_type: Mapped[str] = mapped_column(String(40), nullable=False, default="technical")
    skill_names: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)
    difficulty: Mapped[str] = mapped_column(String(30), nullable=False, default="medium")
    is_difficult: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    saved_improved_answer: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    revision_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    mastery_status: Mapped[str] = mapped_column(String(30), nullable=False, default="needs_review")
    last_practiced_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )


class InterviewCollection(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """User-created revision collection for bookmarked interview questions."""

    __tablename__ = "interview_collections"
    __table_args__ = (
        UniqueConstraint("user_id", "name", name="uq_user_collection_name"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    items: Mapped[list["InterviewCollectionItem"]] = relationship(
        back_populates="collection",
        cascade="all, delete-orphan",
    )


class InterviewCollectionItem(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Join table linking a bookmark into a custom revision collection."""

    __tablename__ = "interview_collection_items"
    __table_args__ = (
        UniqueConstraint("collection_id", "bookmark_id", name="uq_collection_bookmark"),
    )

    collection_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("interview_collections.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    bookmark_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("interview_bookmarks.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    collection: Mapped["InterviewCollection"] = relationship(back_populates="items")


class InterviewCommunicationMetric(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Objective transcript/typed communication metrics (never infers emotion or personality)."""

    __tablename__ = "interview_communication_metrics"
    __table_args__ = (
        UniqueConstraint("response_id", name="uq_comm_metric_response"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    response_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("interview_responses.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    metric_source: Mapped[str] = mapped_column(String(30), nullable=False, default="typed")
    word_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    duration_seconds: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    words_per_minute: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    filler_word_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    filler_words_found: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)
    repeated_phrases: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)
    long_pause_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    conciseness_note: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    limitations: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)


class InterviewImprovementPlan(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Persisted post-interview personalized improvement plan (3/7/14/30 days)."""

    __tablename__ = "interview_improvement_plans"

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    interview_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("interviews.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    roadmap_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("roadmaps.id", ondelete="SET NULL"),
        nullable=True,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    duration_days: Mapped[int] = mapped_column(Integer, nullable=False, default=7)
    daily_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=60)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="active")
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    prioritized_skills: Mapped[Optional[list[dict[str, Any]]]] = mapped_column(JSON, nullable=True)
    config_snapshot: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)

    activities: Mapped[list["InterviewImprovementActivity"]] = relationship(
        back_populates="plan",
        cascade="all, delete-orphan",
        order_by="(InterviewImprovementActivity.day_number, InterviewImprovementActivity.created_at)",
    )


class InterviewImprovementActivity(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Daily actionable item within an InterviewImprovementPlan."""

    __tablename__ = "interview_improvement_activities"
    __table_args__ = (
        CheckConstraint("day_number > 0", name="imp_day_positive"),
        CheckConstraint("estimated_minutes > 0", name="imp_minutes_positive"),
    )

    plan_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("interview_improvement_plans.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    day_number: Mapped[int] = mapped_column(Integer, nullable=False)
    skill_name: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    topic: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    activity_type: Mapped[str] = mapped_column(String(40), nullable=False, default="study")
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    estimated_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=30)
    resource_title: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    resource_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    is_completed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    plan: Mapped["InterviewImprovementPlan"] = relationship(back_populates="activities")
