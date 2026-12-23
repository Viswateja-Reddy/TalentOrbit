"""Career role catalog and role skill requirement models."""

from typing import TYPE_CHECKING, Optional
import uuid

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Float,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from models.company import CompanyRole
    from models.skill import Skill
    from models.user import User


class CareerRole(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Catalog of target career roles."""

    __tablename__ = "career_roles"

    title: Mapped[str] = mapped_column(String(200), nullable=False)
    normalized_title: Mapped[str] = mapped_column(
        String(200), nullable=False, unique=True
    )
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    category: Mapped[Optional[str]] = mapped_column(String(120), nullable=True, index=True)

    company_roles: Mapped[list["CompanyRole"]] = relationship(
        back_populates="role",
        cascade="all, delete-orphan",
    )
    skill_requirements: Mapped[list["RoleSkillRequirement"]] = relationship(
        back_populates="role",
        cascade="all, delete-orphan",
    )
    targeted_by_users: Mapped[list["User"]] = relationship(
        back_populates="target_role",
        foreign_keys="User.target_role_id",
    )


class RoleSkillRequirement(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Skill proficiency and importance weight required for a career role.

    Note: Future company-specific skill overrides can live in a separate
    normalized override table referencing ``company_roles.id`` and ``skills.id``
    so generic role baselines stay consistent without duplicate rows here.
    """

    __tablename__ = "role_skill_requirements"
    __table_args__ = (
        UniqueConstraint("role_id", "skill_id", name="role_skill_pair"),
        CheckConstraint(
            "required_proficiency > 0.0 AND required_proficiency <= 1.0",
            name="required_proficiency_range",
        ),
        CheckConstraint(
            "importance_weight > 0.0",
            name="importance_weight_positive",
        ),
    )

    role_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("career_roles.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    skill_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("skills.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    required_proficiency: Mapped[float] = mapped_column(Float, nullable=False)
    importance_weight: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    is_mandatory: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    role: Mapped["CareerRole"] = relationship(back_populates="skill_requirements")
    skill: Mapped["Skill"] = relationship(back_populates="role_requirements")
