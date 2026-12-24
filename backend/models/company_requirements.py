"""Cached external company requirement lookup model (separate from shared Qdrant KB)."""

from datetime import datetime
from typing import Any, Optional
import uuid

from sqlalchemy import DateTime, ForeignKey, JSON, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin, utc_now


class CompanyRequirementCache(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Stores cached source-backed public company requirement extractions with freshness."""

    __tablename__ = "company_requirement_cache"

    cache_key: Mapped[str] = mapped_column(String(250), nullable=False, unique=True, index=True)
    company_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("companies.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    role_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("career_roles.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    source_url: Mapped[str] = mapped_column(String(700), nullable=False)
    source_type: Mapped[str] = mapped_column(String(60), nullable=False, default="official_careers")
    verification_status: Mapped[str] = mapped_column(
        String(60), nullable=False, default="unavailable", index=True
    )
    content_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    extracted_payload: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    retrieved_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
