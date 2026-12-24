"""Career Twin and evidence-based skill proficiency history models."""

from datetime import datetime
from typing import TYPE_CHECKING, Any, Optional
import uuid

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Uuid,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base, CreatedAtMixin, UUIDPrimaryKeyMixin, utc_now

if TYPE_CHECKING:
    from models.interview import Interview
    from models.practice_test import PracticeTest
    from models.resume import Resume
    from models.roadmap import RoadmapTopic
    from models.skill import UserSkill
    from models.user import User


class CareerTwin(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """One-to-one evolving digital learner profile for a user.

    Current skill proficiency lives in ``user_skills`` to prevent conflicting
    duplicate values.
    """

    __tablename__ = "career_twins"
    __table_args__ = (
        CheckConstraint("twin_version > 0", name="twin_version_positive"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    profile_summary: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSON, nullable=True
    )
    learning_preferences: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSON, nullable=True
    )
    career_goals: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSON, nullable=True
    )
    twin_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    last_updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    user: Mapped["User"] = relationship(back_populates="career_twin")


class SkillEvidence(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Historical evidence record supporting a skill proficiency update or estimate."""

    __tablename__ = "skill_evidence"
    __table_args__ = (
        CheckConstraint(
            "previous_proficiency >= 0.0 AND previous_proficiency <= 1.0",
            name="previous_proficiency_range",
        ),
        CheckConstraint(
            "evidence_score >= 0.0 AND evidence_score <= 1.0",
            name="evidence_score_range",
        ),
        CheckConstraint(
            "updated_proficiency >= 0.0 AND updated_proficiency <= 1.0",
            name="updated_proficiency_range",
        ),
        CheckConstraint(
            "evidence_weight >= 0.0 AND evidence_weight <= 1.0",
            name="evidence_weight_range",
        ),
        Index(
            "uq_skill_evidence_user_skill_practice_test",
            "user_skill_id",
            "practice_test_id",
            unique=True,
            sqlite_where=text("practice_test_id IS NOT NULL"),
            postgresql_where=text("practice_test_id IS NOT NULL"),
        ),
        Index(
            "uq_skill_evidence_user_skill_interview",
            "user_skill_id",
            "interview_id",
            unique=True,
            sqlite_where=text("interview_id IS NOT NULL"),
            postgresql_where=text("interview_id IS NOT NULL"),
        ),
    )

    user_skill_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("user_skills.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    evidence_type: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    previous_proficiency: Mapped[float] = mapped_column(Float, nullable=False)
    evidence_score: Mapped[float] = mapped_column(Float, nullable=False)
    updated_proficiency: Mapped[float] = mapped_column(Float, nullable=False)
    evidence_weight: Mapped[float] = mapped_column(Float, nullable=False)

    # Phase 9 assessment evidence metadata (nullable for non-assessment records)
    questions_attempted: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    total_assigned_questions: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    correct_answers: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    difficulty_distribution: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSON, nullable=True
    )
    evidence_confidence: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    evidence_eligible: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    calculation_version: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)

    practice_test_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("practice_tests.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    interview_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("interviews.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    roadmap_topic_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("roadmap_topics.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    resume_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("resumes.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    user_skill: Mapped["UserSkill"] = relationship(back_populates="evidence_records")
    practice_test: Mapped[Optional["PracticeTest"]] = relationship()
    interview: Mapped[Optional["Interview"]] = relationship()
    roadmap_topic: Mapped[Optional["RoadmapTopic"]] = relationship()
    resume: Mapped[Optional["Resume"]] = relationship()
