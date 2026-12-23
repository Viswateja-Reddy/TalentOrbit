"""Pydantic v2 schemas for user profile retrieval and updates."""

from datetime import datetime
from typing import Optional
import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator


class UserResponse(BaseModel):
    """Explicit safe allowlist for user profile responses (never exposes passwords or sessions)."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    full_name: str
    email: str
    education: Optional[str] = None
    college: Optional[str] = None
    degree: Optional[str] = None
    branch: Optional[str] = None
    cgpa: Optional[float] = None
    graduation_year: Optional[int] = None
    experience_years: Optional[float] = None
    career_interests: Optional[list[str]] = None
    target_company_id: Optional[uuid.UUID] = None
    target_role_id: Optional[uuid.UUID] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class UserProfileUpdateRequest(BaseModel):
    """Partial update payload for editable profile fields only."""

    model_config = ConfigDict(extra="forbid")

    full_name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    education: Optional[str] = Field(default=None, max_length=200)
    college: Optional[str] = Field(default=None, max_length=255)
    degree: Optional[str] = Field(default=None, max_length=150)
    branch: Optional[str] = Field(default=None, max_length=150)
    cgpa: Optional[float] = Field(default=None, ge=0.0, le=10.0)
    graduation_year: Optional[int] = Field(default=None, ge=1950, le=2100)
    experience_years: Optional[float] = Field(default=None, ge=0.0, le=80.0)
    career_interests: Optional[list[str]] = Field(default=None, max_length=50)
    target_company_id: Optional[uuid.UUID] = None
    target_role_id: Optional[uuid.UUID] = None

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Full name must not be blank.")
        return cleaned

    @field_validator("career_interests")
    @classmethod
    def validate_interests(cls, value: Optional[list[str]]) -> Optional[list[str]]:
        if value is None:
            return None
        cleaned: list[str] = []
        for item in value:
            stripped = item.strip()
            if not stripped:
                raise ValueError("Career interests must not contain blank entries.")
            if len(stripped) > 100:
                raise ValueError("Each career interest must be at most 100 characters.")
            cleaned.append(stripped)
        return cleaned
