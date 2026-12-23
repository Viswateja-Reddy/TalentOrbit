"""User account and profile model."""

from typing import TYPE_CHECKING, Optional
import uuid

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from models.auth_session import AuthSession
    from models.career_role import CareerRole
    from models.career_twin import CareerTwin
    from models.company import Company
    from models.interview import Interview
    from models.practice_test import PracticeTest
    from models.readiness import ReadinessHistory
    from models.resume import Resume
    from models.roadmap import Roadmap
    from models.scenario import CareerScenario
    from models.skill import UserSkill
    from models.skill_gap import SkillGapAnalysis


class User(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """User account and academic/career profile."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(
            "cgpa IS NULL OR (cgpa >= 0.0 AND cgpa <= 10.0)",
            name="cgpa_range",
        ),
        CheckConstraint(
            "experience_years IS NULL OR experience_years >= 0.0",
            name="experience_non_negative",
        ),
        CheckConstraint(
            "graduation_year IS NULL OR (graduation_year >= 1950 AND graduation_year <= 2100)",
            name="graduation_year_range",
        ),
    )

    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)

    education: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    college: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    degree: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    branch: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    cgpa: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    graduation_year: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    experience_years: Mapped[Optional[float]] = mapped_column(
        Float, nullable=True, default=0.0
    )
    career_interests: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)

    target_company_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("companies.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    target_role_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("career_roles.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    target_company: Mapped[Optional["Company"]] = relationship(
        back_populates="targeted_by_users",
        foreign_keys=[target_company_id],
    )
    target_role: Mapped[Optional["CareerRole"]] = relationship(
        back_populates="targeted_by_users",
        foreign_keys=[target_role_id],
    )
    skills: Mapped[list["UserSkill"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    resumes: Mapped[list["Resume"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    skill_gap_analyses: Mapped[list["SkillGapAnalysis"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    roadmaps: Mapped[list["Roadmap"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    practice_tests: Mapped[list["PracticeTest"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    interviews: Mapped[list["Interview"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    career_twin: Mapped[Optional["CareerTwin"]] = relationship(
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )
    readiness_history: Mapped[list["ReadinessHistory"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    career_scenarios: Mapped[list["CareerScenario"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    auth_sessions: Mapped[list["AuthSession"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
