"""Pydantic v2 schemas for manual user skill management."""

from datetime import datetime
from typing import Optional
import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator


class UserSkillRequest(BaseModel):
    """Single manual skill entry submitted by an authenticated user."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=1, max_length=150)
    proficiency_level: float = Field(..., ge=0.0, le=1.0)

    @field_validator("name")
    @classmethod
    def validate_skill_name(cls, value: str) -> str:
        cleaned = " ".join(value.strip().split())
        if not cleaned:
            raise ValueError("Skill name must not be blank.")
        return cleaned


class UserSkillsUpdateRequest(BaseModel):
    """Full replacement payload for a user's manually entered skills."""

    model_config = ConfigDict(extra="forbid")

    skills: list[UserSkillRequest] = Field(..., max_length=200)


class UserSkillProficiencyUpdateRequest(BaseModel):
    """Update self-assessed proficiency for an editable manual or resume-imported skill."""

    model_config = ConfigDict(extra="forbid")

    proficiency_level: float = Field(..., ge=0.0, le=1.0)


class UserSkillResponse(BaseModel):
    """Safe user skill response item."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    skill_id: uuid.UUID
    name: str
    normalized_name: str
    category: Optional[str] = None
    proficiency_level: float
    source: str
    last_assessed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
