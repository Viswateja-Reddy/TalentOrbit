"""Pydantic v2 API request and response schemas for resume endpoints."""

from datetime import datetime
from typing import Any, Literal, Optional
import uuid

from pydantic import BaseModel, ConfigDict, Field


class ResumeStatusResponse(BaseModel):
    upload_available: bool = True
    analysis_configured: bool
    supported_formats: list[str]
    max_file_size_mb: int
    primary_model: str


class ResumeUploadResponse(BaseModel):
    id: uuid.UUID
    original_filename: str
    file_type: str
    file_size: int
    processing_status: str
    uploaded_at: datetime
    extraction_warnings: list[str] = Field(default_factory=list)


class ResumeAnalyzeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    resume_id: uuid.UUID
    consent: bool


class ResumeSummaryItem(BaseModel):
    id: uuid.UUID
    original_filename: str
    file_type: str
    file_size: int
    processing_status: str
    sync_status: str = "not_synced"
    extracted_skill_count: int = 0
    uploaded_at: datetime
    updated_at: datetime
    analyzed_at: Optional[datetime] = None


class ResumeListResponse(BaseModel):
    items: list[ResumeSummaryItem]
    total: int
    limit: int
    offset: int


class ResumeDetailResponse(BaseModel):
    id: uuid.UUID
    original_filename: str
    file_type: str
    file_size: int
    processing_status: str
    sync_status: str = "not_synced"
    extracted_skills: Optional[list[dict[str, Any]]] = None
    analysis_result: Optional[dict[str, Any]] = None
    analysis_metadata: Optional[dict[str, Any]] = None
    uploaded_at: datetime
    updated_at: datetime


class ResumeTextResponse(BaseModel):
    id: uuid.UUID
    original_filename: str
    extracted_text: str
    redacted_text: str
    redaction_notes: list[str] = Field(default_factory=list)
    character_count: int


class SyncFieldProposal(BaseModel):
    field: str
    label: str
    current_value: Any = None
    resume_value: Any = None
    status: Literal["up_to_date", "equivalent", "new", "different", "needs_review"] = "new"
    has_conflict: bool = False
    default_selected: bool = False
    evidence_text: Optional[str] = None


class SyncSkillProposal(BaseModel):
    name: str
    normalized_name: str
    category: str
    status: Literal["existing", "new", "needs_review"]
    existing_proficiency: Optional[float] = None
    existing_source: Optional[str] = None
    evidence_type: str = "explicit"
    evidence_text: Optional[str] = None


class ResumeSyncPreviewResponse(BaseModel):
    resume_id: uuid.UUID
    profile_updated_at: str
    field_proposals: list[SyncFieldProposal]
    skill_proposals: list[SyncSkillProposal]


class SkillSyncSelection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=1, max_length=150)
    proficiency_level: float = Field(..., ge=0.0, le=1.0)


class ResumeSyncRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expected_profile_updated_at: Optional[str] = None
    approved_fields: list[str] = Field(default_factory=list)
    skills_to_import: list[SkillSyncSelection] = Field(default_factory=list, max_length=100)


class ResumeSyncResponse(BaseModel):
    resume_id: uuid.UUID
    applied_fields: list[str]
    imported_skills: list[str]
    sync_status: str
    message: str
