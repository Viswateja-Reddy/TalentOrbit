"""Skill catalog and user skill proficiency models."""

from datetime import datetime
from typing import TYPE_CHECKING, Optional
import uuid

from sqlalchemy import (
    CheckConstraint,
    DateTime,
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
    from models.career_role import RoleSkillRequirement
    from models.career_twin import SkillEvidence
    from models.user import User


class Skill(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Reusable catalog of technical and professional skills."""

    __tablename__ = "skills"

    name: Mapped[str] = mapped_column(String(150), nullable=False)
    normalized_name: Mapped[str] = mapped_column(
        String(150), nullable=False, unique=True
    )
    category: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    user_skills: Mapped[list["UserSkill"]] = relationship(
        back_populates="skill",
    )
    role_requirements: Mapped[list["RoleSkillRequirement"]] = relationship(
        back_populates="skill",
    )


class UserSkill(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Association storing a user's current proficiency in a skill."""

    __tablename__ = "user_skills"
    __table_args__ = (
        UniqueConstraint("user_id", "skill_id", name="user_skill_pair"),
        CheckConstraint(
            "proficiency_level >= 0.0 AND proficiency_level <= 1.0",
            name="proficiency_level_range",
        ),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    skill_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("skills.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    proficiency_level: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    source: Mapped[str] = mapped_column(String(50), nullable=False, default="manual")
    last_assessed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    user: Mapped["User"] = relationship(back_populates="skills")
    skill: Mapped["Skill"] = relationship(back_populates="user_skills")
    evidence_records: Mapped[list["SkillEvidence"]] = relationship(
        back_populates="user_skill",
        cascade="all, delete-orphan",
    )
