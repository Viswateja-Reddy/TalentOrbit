"""Practice test and MCQ question models (extended for Phase 9)."""

from datetime import datetime
from typing import TYPE_CHECKING, Any, Optional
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

from models.base import Base, CreatedAtMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from models.career_role import CareerRole
    from models.company import Company
    from models.roadmap import Roadmap, RoadmapTopic
    from models.skill import Skill
    from models.skill_gap import SkillGapAnalysis
    from models.user import User


class PracticeTest(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Assessment session, immutable configuration snapshot, and deterministic result."""

    __tablename__ = "practice_tests"
    __table_args__ = (
        CheckConstraint("total_questions > 0", name="total_questions_positive"),
        CheckConstraint(
            "correct_answers IS NULL OR (correct_answers >= 0 AND correct_answers <= total_questions)",
            name="correct_answers_range",
        ),
        CheckConstraint(
            "score IS NULL OR (score >= 0.0 AND score <= 100.0)",
            name="score_range",
        ),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    roadmap_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("roadmaps.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    roadmap_topic_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("roadmap_topics.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    skill_gap_analysis_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("skill_gap_analyses.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    target_role_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("career_roles.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    target_company_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("companies.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    skill_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("skills.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    source_assessment_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("practice_tests.id", ondelete="SET NULL"),
        nullable=True,
    )

    title: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    assessment_mode: Mapped[str] = mapped_column(
        String(40), nullable=False, default="skill", index=True
    )
    topic: Mapped[str] = mapped_column(String(255), nullable=False)
    difficulty: Mapped[str] = mapped_column(String(50), nullable=False, default="medium")
    selected_skills: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)
    selected_topics: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)
    requested_question_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    total_questions: Mapped[int] = mapped_column(Integer, nullable=False)

    generation_source: Mapped[str] = mapped_column(
        String(40), nullable=False, default="curated"
    )
    scoring_policy: Mapped[str] = mapped_column(
        String(40), nullable=False, default="standard_v1"
    )
    negative_marking_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    negative_mark_penalty: Mapped[float] = mapped_column(
        Float, nullable=False, default=0.0
    )
    shuffle_questions: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    shuffle_options: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    random_seed: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    counts_for_evidence: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    is_timed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    time_limit_seconds: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    started_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    expires_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True, index=True
    )
    submitted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    time_spent_seconds: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    status: Mapped[str] = mapped_column(
        String(40), nullable=False, default="ready", index=True
    )
    attempted_questions: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    correct_answers: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    incorrect_answers: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    unanswered_questions: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    earned_marks: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    max_marks: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    attempt_accuracy: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    per_skill_performance: Mapped[Optional[list[dict[str, Any]]]] = mapped_column(
        JSON, nullable=True
    )
    per_topic_performance: Mapped[Optional[list[dict[str, Any]]]] = mapped_column(
        JSON, nullable=True
    )
    difficulty_performance: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSON, nullable=True
    )
    config_snapshot: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)

    user: Mapped["User"] = relationship(back_populates="practice_tests")
    roadmap: Mapped[Optional["Roadmap"]] = relationship()
    roadmap_topic: Mapped[Optional["RoadmapTopic"]] = relationship()
    skill_gap_analysis: Mapped[Optional["SkillGapAnalysis"]] = relationship()
    target_role: Mapped[Optional["CareerRole"]] = relationship()
    target_company: Mapped[Optional["Company"]] = relationship()
    skill: Mapped[Optional["Skill"]] = relationship()
    questions: Mapped[list["PracticeTestQuestion"]] = relationship(
        back_populates="practice_test",
        cascade="all, delete-orphan",
        order_by="PracticeTestQuestion.question_number",
    )


class PracticeTestQuestion(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Immutable snapshot of an individual MCQ item inside an assessment attempt."""

    __tablename__ = "practice_test_questions"
    __table_args__ = (
        UniqueConstraint(
            "practice_test_id", "question_number", name="test_question_number"
        ),
        CheckConstraint("question_number > 0", name="question_number_positive"),
    )

    practice_test_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("practice_tests.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    question_number: Mapped[int] = mapped_column(Integer, nullable=False)
    question_bank_id: Mapped[Optional[str]] = mapped_column(
        String(140), nullable=True, index=True
    )
    question_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    skill_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("skills.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    skill_name: Mapped[Optional[str]] = mapped_column(String(150), nullable=True, index=True)
    topic: Mapped[Optional[str]] = mapped_column(String(180), nullable=True)
    difficulty: Mapped[str] = mapped_column(String(30), nullable=False, default="medium")
    category: Mapped[Optional[str]] = mapped_column(String(60), nullable=True)

    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    options: Mapped[list[Any]] = mapped_column(JSON, nullable=False)
    correct_answer: Mapped[str] = mapped_column(String(255), nullable=False)
    correct_option_id: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)

    selected_answer: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    selected_option_id: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    answer_status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="unanswered"
    )
    marked_for_review: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    last_saved_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    explanation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    distractor_explanations: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSON, nullable=True
    )
    is_correct: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    source_type: Mapped[str] = mapped_column(
        String(40), nullable=False, default="talentorbit_curated"
    )
    source_references: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)
    estimated_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=60)

    practice_test: Mapped["PracticeTest"] = relationship(back_populates="questions")
    skill: Mapped[Optional["Skill"]] = relationship()
