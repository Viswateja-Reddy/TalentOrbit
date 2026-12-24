"""Generate Phase 8 backend roadmap models and Alembic migration."""

from datetime import date, datetime
from typing import Any, Optional
import uuid

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from models.base import Base, CreatedAtMixin, TimestampMixin, UUIDPrimaryKeyMixin


class RoadmapTask(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Daily scheduled actionable learning task tied to a roadmap and topic."""

    __tablename__ = "roadmap_tasks"
    __table_args__ = (
        UniqueConstraint("roadmap_id", "stable_key", name="roadmap_task_stable_key"),
        CheckConstraint("duration_minutes > 0", name="task_duration_positive"),
        CheckConstraint(
            "status IN ('pending', 'in_progress', 'completed', 'skipped')",
            name="task_status_valid",
        ),
        CheckConstraint(
            "actual_minutes_spent IS NULL OR actual_minutes_spent >= 0",
            name="actual_minutes_non_negative",
        ),
    )

    roadmap_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("roadmaps.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    roadmap_topic_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("roadmap_topics.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    skill_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("skills.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    stable_key: Mapped[str] = mapped_column(String(200), nullable=False)
    week_number: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    scheduled_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    learning_objective: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    task_type: Mapped[str] = mapped_column(String(50), nullable=False, default="learn")
    difficulty: Mapped[str] = mapped_column(String(40), nullable=False, default="intermediate")
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    priority: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    is_required: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    completion_criteria: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    resources_json: Mapped[Optional[list[dict[str, Any]]]] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="pending", index=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    actual_minutes_spent: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    skip_reason: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)


class RoadmapMilestone(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Meaningful learning checkpoint tied to related roadmap tasks."""

    __tablename__ = "roadmap_milestones"
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'in_progress', 'completed')",
            name="milestone_status_valid",
        ),
    )

    roadmap_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("roadmaps.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    milestone_key: Mapped[str] = mapped_column(String(160), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    milestone_type: Mapped[str] = mapped_column(String(60), nullable=False, default="checkpoint")
    week_number: Mapped[int] = mapped_column(Integer, nullable=False)
    target_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    related_skills: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    required_task_keys: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    completion_criteria: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="pending", index=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class RoadmapVersion(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Immutable version snapshot recording each generation or adaptation event."""

    __tablename__ = "roadmap_versions"
    __table_args__ = (
        UniqueConstraint("roadmap_id", "version_number", name="roadmap_version_unique"),
        CheckConstraint("version_number >= 1", name="version_number_positive"),
    )

    roadmap_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("roadmaps.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    source_analysis_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("skill_gap_analyses.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    generation_reason: Mapped[str] = mapped_column(String(120), nullable=False, default="initial_generation")
    schedule_settings: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    summary_snapshot: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    algorithm_version: Mapped[str] = mapped_column(String(40), nullable=False, default="1.0")
