"""Career scenario simulation model."""

from typing import TYPE_CHECKING, Any, Optional
import uuid

from sqlalchemy import CheckConstraint, Float, ForeignKey, Integer, JSON, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base, CreatedAtMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from models.career_role import CareerRole
    from models.company import Company
    from models.user import User


class CareerScenario(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Alternative career preparation strategy and simulated readiness result.

    Simulated skill projections are stored in ``projected_skill_levels`` and
    kept separate from actual user proficiency in ``user_skills``.
    """

    __tablename__ = "career_scenarios"
    __table_args__ = (
        CheckConstraint(
            "baseline_readiness >= 0.0 AND baseline_readiness <= 1.0",
            name="baseline_readiness_range",
        ),
        CheckConstraint(
            "predicted_readiness >= 0.0 AND predicted_readiness <= 1.0",
            name="predicted_readiness_range",
        ),
        CheckConstraint(
            "estimated_duration_weeks IS NULL OR estimated_duration_weeks > 0",
            name="estimated_duration_weeks_positive",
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
    company_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("companies.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    scenario_name: Mapped[str] = mapped_column(String(200), nullable=False)
    strategy_description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    baseline_readiness: Mapped[float] = mapped_column(Float, nullable=False)
    predicted_readiness: Mapped[float] = mapped_column(Float, nullable=False)
    projected_skill_levels: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSON, nullable=True
    )
    assumptions: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    estimated_duration_weeks: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True
    )

    user: Mapped["User"] = relationship(back_populates="career_scenarios")
    role: Mapped[Optional["CareerRole"]] = relationship()
    company: Mapped[Optional["Company"]] = relationship()
