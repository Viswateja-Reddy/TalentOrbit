"""Phase 13 ORM models for Personal Goals, Action Center state, and Analytics Insights.

Reuses all existing Phase 1–12 tables (assessments, interviews, roadmaps,
Career Twin, readiness history, scenarios) instead of duplicating records.
Compatible with both SQLite and PostgreSQL.
"""

from datetime import datetime
from typing import Any, Optional
import uuid

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    JSON,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from models.base import Base, CreatedAtMixin, TimestampMixin, UUIDPrimaryKeyMixin


class UserGoal(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Personalized learner goal with automatic or manual progress tracking."""

    __tablename__ = "user_goals"
    __table_args__ = (
        CheckConstraint("priority IN ('low', 'medium', 'high', 'critical')", name="user_goals_priority_valid"),
        CheckConstraint(
            "status IN ('upcoming', 'on_track', 'at_risk', 'overdue', 'completed', 'paused', 'archived')",
            name="user_goals_status_valid",
        ),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    role_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("career_roles.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    skill_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("skills.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    goal_type: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    starting_value: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    target_value: Mapped[float] = mapped_column(Float, nullable=False)
    current_value: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    unit: Mapped[str] = mapped_column(String(30), nullable=False, default="percent")
    lower_is_better: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_auto_tracked: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    priority: Mapped[str] = mapped_column(String(20), nullable=False, default="medium")
    status: Mapped[str] = mapped_column(String(25), nullable=False, default="on_track", index=True)
    start_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    deadline: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    metadata_json: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)


class UserGoalProgress(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Historical progress point for a user goal."""

    __tablename__ = "user_goal_progress"

    goal_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("user_goals.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    recorded_value: Mapped[float] = mapped_column(Float, nullable=False)
    progress_pct: Mapped[float] = mapped_column(Float, nullable=False)
    source: Mapped[str] = mapped_column(String(40), nullable=False, default="sync")
    note: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)


class RecommendationActionState(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Per-user lifecycle state for Action Center recommendations (no duplication of tasks)."""

    __tablename__ = "recommendation_actions"
    __table_args__ = (
        UniqueConstraint("user_id", "action_key", name="uq_recommendation_actions_user_key"),
        CheckConstraint(
            "state IN ('active', 'completed', 'snoozed', 'dismissed')",
            name="recommendation_actions_state_valid",
        ),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    action_key: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    source_module: Mapped[str] = mapped_column(String(50), nullable=False)
    state: Mapped[str] = mapped_column(String(20), nullable=False, default="active", index=True)
    snoozed_until: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    metadata_json: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)


class AnalyticsInsight(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Cached, evidence-fingerprinted AI or deterministic analytics insight bundle."""

    __tablename__ = "analytics_insights"
    __table_args__ = (
        CheckConstraint(
            "generation_mode IN ('ai_groq', 'deterministic_fallback')",
            name="analytics_insights_mode_valid",
        ),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    role_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("career_roles.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    evidence_fingerprint: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    scope: Mapped[str] = mapped_column(String(40), nullable=False, default="overview")
    generation_mode: Mapped[str] = mapped_column(String(30), nullable=False, default="deterministic_fallback")
    model_used: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
