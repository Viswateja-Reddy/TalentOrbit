"""Personalized roadmap, weekly topic, and topic progress models."""

from datetime import date, datetime
from typing import TYPE_CHECKING, Any, Optional
import uuid

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from models.career_role import CareerRole
    from models.company import Company
    from models.skill import Skill
    from models.user import User


class Roadmap(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Personalized career preparation roadmap owned by a user."""

    __tablename__ = "roadmaps"
    __table_args__ = (
        CheckConstraint("total_weeks > 0", name="total_weeks_positive"),
        CheckConstraint(
            "current_week >= 1 AND current_week <= total_weeks",
            name="current_week_valid",
        ),
        CheckConstraint(
            "start_date IS NULL OR target_end_date IS NULL OR target_end_date >= start_date",
            name="target_end_date_after_start",
        ),
        CheckConstraint(
            "status IN ('active', 'completed', 'paused', 'archived')",
            name="status_valid",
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
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    total_weeks: Mapped[int] = mapped_column(Integer, nullable=False)
    current_week: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    start_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    target_end_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="active", index=True
    )
    generation_metadata: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSON, nullable=True
    )

    user: Mapped["User"] = relationship(back_populates="roadmaps")
    company: Mapped[Optional["Company"]] = relationship()
    role: Mapped[Optional["CareerRole"]] = relationship()
    topics: Mapped[list["RoadmapTopic"]] = relationship(
        back_populates="roadmap",
        cascade="all, delete-orphan",
        order_by="RoadmapTopic.week_number, RoadmapTopic.display_order",
    )


class RoadmapTopic(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Individual learning topic or milestone inside a roadmap week."""

    __tablename__ = "roadmap_topics"
    __table_args__ = (
        CheckConstraint("week_number > 0", name="week_number_positive"),
        CheckConstraint(
            "estimated_hours IS NULL OR estimated_hours >= 0.0",
            name="estimated_hours_non_negative",
        ),
        CheckConstraint("display_order >= 0", name="display_order_non_negative"),
    )

    roadmap_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("roadmaps.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    skill_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("skills.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    week_number: Mapped[int] = mapped_column(Integer, nullable=False)
    topic_title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    learning_resources: Mapped[Optional[list[dict[str, Any]]]] = mapped_column(
        JSON, nullable=True
    )
    estimated_hours: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    display_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    roadmap: Mapped["Roadmap"] = relationship(back_populates="topics")
    skill: Mapped[Optional["Skill"]] = relationship()
    progress: Mapped[Optional["RoadmapProgress"]] = relationship(
        back_populates="roadmap_topic",
        uselist=False,
        cascade="all, delete-orphan",
    )


class RoadmapProgress(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Current completion state for a single roadmap topic (one-to-zero-or-one)."""

    __tablename__ = "roadmap_progress"
    __table_args__ = (
        CheckConstraint(
            "(completed = true AND completed_at IS NOT NULL) OR (completed = false AND completed_at IS NULL)",
            name="completed_timestamp_consistency",
        ),
    )

    roadmap_topic_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("roadmap_topics.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    completed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    roadmap_topic: Mapped["RoadmapTopic"] = relationship(back_populates="progress")
