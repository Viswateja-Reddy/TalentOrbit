"""Persistent server-side authentication session model."""

from datetime import datetime
from typing import TYPE_CHECKING, Optional
import uuid

from sqlalchemy import DateTime, ForeignKey, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from models.user import User


class AuthSession(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Tracks an active or revoked login session and its active refresh JTI digest.

    Raw access and refresh tokens are never stored. Only the SHA-256 hex digest
    of the current refresh token's ``jti`` claim is persisted for rotation and
    reuse detection.
    """

    __tablename__ = "auth_sessions"

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    current_refresh_jti_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        index=True,
    )
    last_used_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
    )
    revoked_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    revocation_reason: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )

    user: Mapped["User"] = relationship(back_populates="auth_sessions")
