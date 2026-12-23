"""Skill gap analysis snapshot model."""

from typing import TYPE_CHECKING, Any, Optional
import uuid

from sqlalchemy import CheckConstraint, Float, ForeignKey, JSON, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base, CreatedAtMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from models.career_role import CareerRole
    from models.company import Company
    from models.user import User


class SkillGapAnalysis(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Historical snapshot of a user's skill gap against a role (and optional company)."""

    __tablename__ = "skill_gap_analyses"
    __table_args__ = (
        CheckConstraint(
            "match_score >= 0.0 AND match_score <= 100.0",
            name="match_score_range",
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
    role_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("career_roles.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    existing_skills: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON, nullable=False, default=list
    )
    missing_skills: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON, nullable=False, default=list
    )
    recommended_skills: Mapped[Optional[list[dict[str, Any]]]] = mapped_column(
        JSON, nullable=True
    )
    match_score: Mapped[float] = mapped_column(Float, nullable=False)
    analysis_details: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSON, nullable=True
    )

    user: Mapped["User"] = relationship(back_populates="skill_gap_analyses")
    company: Mapped[Optional["Company"]] = relationship()
    role: Mapped["CareerRole"] = relationship()
