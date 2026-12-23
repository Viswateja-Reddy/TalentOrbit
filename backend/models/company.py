"""Company and company-role eligibility models."""

from datetime import datetime
from typing import TYPE_CHECKING, Any, Optional
import uuid

from sqlalchemy import (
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
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from models.career_role import CareerRole
    from models.user import User


class Company(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Catalog of target companies."""

    __tablename__ = "companies"

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    normalized_name: Mapped[str] = mapped_column(
        String(200), nullable=False, unique=True
    )
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    industry: Mapped[Optional[str]] = mapped_column(String(120), nullable=True, index=True)
    website: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    company_roles: Mapped[list["CompanyRole"]] = relationship(
        back_populates="company",
        cascade="all, delete-orphan",
    )
    targeted_by_users: Mapped[list["User"]] = relationship(
        back_populates="target_company",
        foreign_keys="User.target_company_id",
    )


class CompanyRole(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Association between a company and a career role with eligibility rules."""

    __tablename__ = "company_roles"
    __table_args__ = (
        UniqueConstraint("company_id", "role_id", name="company_role_pair"),
        CheckConstraint(
            "minimum_cgpa IS NULL OR (minimum_cgpa >= 0.0 AND minimum_cgpa <= 10.0)",
            name="minimum_cgpa_range",
        ),
        CheckConstraint(
            "minimum_experience IS NULL OR minimum_experience >= 0.0",
            name="minimum_experience_non_negative",
        ),
    )

    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("companies.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    role_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("career_roles.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    minimum_cgpa: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    minimum_experience: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    eligible_branches: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)
    eligibility_details: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    source_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    last_verified_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    company: Mapped["Company"] = relationship(back_populates="company_roles")
    role: Mapped["CareerRole"] = relationship(back_populates="company_roles")
