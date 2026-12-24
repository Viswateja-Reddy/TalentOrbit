"""Phase 11 Career Twin extension models: materialized skills, snapshots, events, insights, sync state.

Reuses existing ``career_twins``, ``user_skills``, and ``skill_evidence`` as the
authoritative source records — never duplicates raw evidence.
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
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from models.base import Base, CreatedAtMixin, TimestampMixin, UUIDPrimaryKeyMixin, utc_now


class CareerTwinSkill(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Materialized per-user-skill Career Twin estimate (0–100 scale)."""

    __tablename__ = "career_twin_skills"
    __table_args__ = (
        UniqueConstraint("user_id", "skill_id", name="uq_twin_skill_user_skill"),
        CheckConstraint(
            "self_reported_score IS NULL OR (self_reported_score >= 0.0 AND self_reported_score <= 100.0)",
            name="twin_self_score_range",
        ),
        CheckConstraint(
            "demonstrated_score IS NULL OR (demonstrated_score >= 0.0 AND demonstrated_score <= 100.0)",
            name="twin_demo_score_range",
        ),
        CheckConstraint(
            "estimated_score IS NULL OR (estimated_score >= 0.0 AND estimated_score <= 100.0)",
            name="twin_est_score_range",
        ),
        CheckConstraint(
            "confidence_score >= 0.0 AND confidence_score <= 100.0",
            name="twin_conf_score_range",
        ),
    )

    career_twin_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("career_twins.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_skill_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("user_skills.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    skill_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("skills.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    canonical_name: Mapped[str] = mapped_column(String(150), nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False, default="General")
    origin_source: Mapped[str] = mapped_column(String(50), nullable=False, default="manual")
    is_ambiguous_combined: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    self_reported_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    demonstrated_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    estimated_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    confidence_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    confidence_band: Mapped[str] = mapped_column(String(40), nullable=False, default="very_low")
    evidence_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    independent_evidence_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    freshness_status: Mapped[str] = mapped_column(String(40), nullable=False, default="never_demonstrated")
    days_since_demonstrated: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    last_practiced_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    last_demonstrated_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    trend_direction: Mapped[str] = mapped_column(String(40), nullable=False, default="insufficient_history")
    velocity_per_week: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    priority_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    priority_band: Mapped[str] = mapped_column(String(40), nullable=False, default="low")
    recommended_action: Mapped[str] = mapped_column(String(400), nullable=False, default="Complete a practice assessment to verify this skill.")

    source_breakdown: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    explanation: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    scoring_version: Mapped[str] = mapped_column(String(40), nullable=False, default="twin_scoring_v1")


class CareerTwinSnapshot(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Immutable historical snapshot of a user's Career Twin state."""

    __tablename__ = "career_twin_snapshots"

    career_twin_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("career_twins.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    target_role_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("career_roles.id", ondelete="SET NULL"),
        nullable=True,
    )
    trigger_reason: Mapped[str] = mapped_column(String(80), nullable=False, default="manual")
    scoring_version: Mapped[str] = mapped_column(String(40), nullable=False, default="twin_scoring_v1")
    total_skills: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    demonstrated_skills: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    avg_demonstrated_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    avg_estimated_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    avg_confidence_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    evidence_coverage_pct: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    skills_snapshot: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    activity_snapshot: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    snapshot_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)


class CareerTwinEvent(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Idempotent learning timeline and synchronization event record."""

    __tablename__ = "career_twin_events"

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    event_type: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    idempotency_key: Mapped[str] = mapped_column(String(180), nullable=False, unique=True)
    source_module: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    source_id: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    skill_name: Mapped[Optional[str]] = mapped_column(String(150), nullable=True, index=True)
    summary: Mapped[str] = mapped_column(String(500), nullable=False)
    delta_info: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="processed")
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False, index=True
    )


class CareerTwinInsight(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Cached deterministic or AI-generated Career Twin insights."""

    __tablename__ = "career_twin_insights"

    career_twin_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("career_twins.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    source: Mapped[str] = mapped_column(String(40), nullable=False, default="deterministic")
    context_fingerprint: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    model_used: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    insight_payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )


class CareerTwinSyncState(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Lightweight per-user synchronization metadata and recovery state."""

    __tablename__ = "career_twin_sync_states"

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    last_synced_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    last_event_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    last_status: Mapped[str] = mapped_column(String(30), nullable=False, default="idle")
    last_error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    scoring_version: Mapped[str] = mapped_column(String(40), nullable=False, default="twin_scoring_v1")
    total_syncs: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
