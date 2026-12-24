"""Phase 9 assessment extension models: question bank & user issue reports."""

from typing import Any, Optional
import uuid

from sqlalchemy import (
    Boolean,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from models.base import Base, CreatedAtMixin, TimestampMixin, UUIDPrimaryKeyMixin


class AssessmentQuestionReport(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """User-submitted quality report for an assessment question snapshot."""

    __tablename__ = "assessment_question_reports"

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    practice_test_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("practice_tests.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    question_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("practice_test_questions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    question_bank_id: Mapped[Optional[str]] = mapped_column(String(140), nullable=True)
    reason: Mapped[str] = mapped_column(String(60), nullable=False)
    details: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="open")


class AssessmentBankQuestion(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Optional DB-backed curated question record for private deployments."""

    __tablename__ = "assessment_question_bank"

    question_key: Mapped[str] = mapped_column(String(140), nullable=False, unique=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    options: Mapped[list[Any]] = mapped_column(JSON, nullable=False)
    correct_option_id: Mapped[str] = mapped_column(String(10), nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    distractor_explanations: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSON, nullable=True
    )
    primary_skill: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    primary_skill_normalized: Mapped[str] = mapped_column(
        String(150), nullable=False, index=True
    )
    secondary_skills: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)
    topic: Mapped[str] = mapped_column(String(180), nullable=False, index=True)
    difficulty: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(60), nullable=False, default="conceptual")
    career_roles: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)
    company_tags: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)
    estimated_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=60)
    source_type: Mapped[str] = mapped_column(
        String(40), nullable=False, default="talentorbit_curated"
    )
    source_references: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)
    verification_status: Mapped[str] = mapped_column(
        String(40), nullable=False, default="curated_draft"
    )
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, index=True)
