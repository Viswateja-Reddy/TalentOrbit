"""Historical career readiness scoring model."""

from typing import TYPE_CHECKING, Any, Optional
import uuid

from sqlalchemy import CheckConstraint, Float, ForeignKey, JSON, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base, CreatedAtMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from models.career_role import CareerRole
    from models.company import Company
    from models.user import User


class ReadinessHistory(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Historical readiness snapshot.

    Scoring scales:
    - ``role_readiness_score``: normalized float in ``[0.0, 1.0]``.
    - ``preparation_progress_score``: percentage float in ``[0.0, 100.0]``.
    """

    __tablename__ = "readiness_history"
    __table_args__ = (
        CheckConstraint(
            "role_readiness_score >= 0.0 AND role_readiness_score <= 1.0",
            name="role_readiness_score_range",
        ),
        CheckConstraint(
            "preparation_progress_score >= 0.0 AND preparation_progress_score <= 100.0",
            name="preparation_progress_score_range",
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
    role_readiness_score: Mapped[float] = mapped_column(Float, nullable=False)
    preparation_progress_score: Mapped[float] = mapped_column(Float, nullable=False)
    skill_snapshot: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    calculation_details: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSON, nullable=True
    )
    calculation_version: Mapped[str] = mapped_column(
        String(50), nullable=False, default="v1"
    )

    user: Mapped["User"] = relationship(back_populates="readiness_history")
    company: Mapped[Optional["Company"]] = relationship()
    role: Mapped[Optional["CareerRole"]] = relationship()
