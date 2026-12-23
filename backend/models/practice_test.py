"""Practice test and MCQ question models."""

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
    from models.roadmap import Roadmap
    from models.skill import Skill
    from models.user import User


class PracticeTest(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """AI-generated practice assessment session and result."""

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
    skill_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("skills.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    topic: Mapped[str] = mapped_column(String(255), nullable=False)
    difficulty: Mapped[str] = mapped_column(String(50), nullable=False, default="medium")
    total_questions: Mapped[int] = mapped_column(Integer, nullable=False)
    correct_answers: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    status: Mapped[str] = mapped_column(
        String(40), nullable=False, default="in_progress", index=True
    )
    started_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    submitted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    user: Mapped["User"] = relationship(back_populates="practice_tests")
    roadmap: Mapped[Optional["Roadmap"]] = relationship()
    skill: Mapped[Optional["Skill"]] = relationship()
    questions: Mapped[list["PracticeTestQuestion"]] = relationship(
        back_populates="practice_test",
        cascade="all, delete-orphan",
        order_by="PracticeTestQuestion.question_number",
    )


class PracticeTestQuestion(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Individual MCQ item inside a practice test."""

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
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    options: Mapped[list[Any]] = mapped_column(JSON, nullable=False)
    correct_answer: Mapped[str] = mapped_column(String(255), nullable=False)
    selected_answer: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    explanation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_correct: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)

    practice_test: Mapped["PracticeTest"] = relationship(back_populates="questions")
