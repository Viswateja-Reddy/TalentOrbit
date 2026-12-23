"""Authenticated Resume Intelligence API router."""

from datetime import datetime
import uuid

from fastapi import APIRouter, Depends, File, Query, Response, UploadFile, status
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from ai.llm_engine import LLMError

from core.config import settings
from core.database import get_db
from core.dependencies import get_current_active_user
from core.rate_limit import enforce_auth_rate_limit
from models.resume import Resume
from models.user import User
from schemas.resume import (
    ResumeAnalyzeRequest,
    ResumeDetailResponse,
    ResumeListResponse,
    ResumeStatusResponse,
    ResumeSummaryItem,
    ResumeSyncPreviewResponse,
    ResumeSyncRequest,
    ResumeSyncResponse,
    ResumeTextResponse,
    ResumeUploadResponse,
)
from services.resume_service import (
    analyze_owned_resume,
    delete_owned_resume,
    get_owned_resume,
    get_redacted_text_preview,
    list_user_resumes,
    upload_and_parse_resume,
)
from services.resume_sync_service import apply_sync_selection, build_sync_preview

router = APIRouter(prefix="/resume", tags=["Resume Intelligence"])


def _extract_meta(resume: Resume) -> dict:
    if isinstance(resume.analysis_result, dict):
        return resume.analysis_result.get("_meta") or {}
    return {}


def _to_detail_response(resume: Resume) -> ResumeDetailResponse:
    meta = _extract_meta(resume)
    clean_result = None
    if isinstance(resume.analysis_result, dict) and "technical_skills" in resume.analysis_result:
        clean_result = {k: v for k, v in resume.analysis_result.items() if k != "_meta"}
    return ResumeDetailResponse(
        id=resume.id,
        original_filename=resume.original_filename,
        file_type=resume.file_type,
        file_size=resume.file_size,
        processing_status=resume.processing_status,
        sync_status=meta.get("sync_status", "not_synced"),
        extracted_skills=resume.extracted_skills,
        analysis_result=clean_result,
        analysis_metadata=meta or None,
        uploaded_at=resume.uploaded_at,
        updated_at=resume.updated_at,
    )


def _to_summary_item(resume: Resume) -> ResumeSummaryItem:
    meta = _extract_meta(resume)
    analyzed_at = None
    if meta.get("analyzed_at"):
        try:
            analyzed_at = datetime.fromisoformat(meta["analyzed_at"])
        except ValueError:
            analyzed_at = None
    return ResumeSummaryItem(
        id=resume.id,
        original_filename=resume.original_filename,
        file_type=resume.file_type,
        file_size=resume.file_size,
        processing_status=resume.processing_status,
        sync_status=meta.get("sync_status", "not_synced"),
        extracted_skill_count=len(resume.extracted_skills or []),
        uploaded_at=resume.uploaded_at,
        updated_at=resume.updated_at,
        analyzed_at=analyzed_at,
    )


@router.get(
    "/status",
    response_model=ResumeStatusResponse,
    summary="Check resume upload and AI configuration status",
)
async def get_resume_status(
    current_user: User = Depends(get_current_active_user),
) -> ResumeStatusResponse:
    return ResumeStatusResponse(
        upload_available=True,
        analysis_configured=settings.has_groq_api_key,
        supported_formats=sorted(settings.allowed_resume_extensions),
        max_file_size_mb=settings.RESUME_MAX_FILE_SIZE_MB,
        primary_model=settings.GROQ_MODEL,
    )


@router.post(
    "/upload",
    response_model=ResumeUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload and locally extract text from a PDF or DOCX resume",
    dependencies=[Depends(enforce_auth_rate_limit("resume_upload"))],
)
async def upload_resume(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> ResumeUploadResponse:
    resume, warnings = await upload_and_parse_resume(db, user=current_user, upload_file=file)
    return ResumeUploadResponse(
        id=resume.id,
        original_filename=resume.original_filename,
        file_type=resume.file_type,
        file_size=resume.file_size,
        processing_status=resume.processing_status,
        uploaded_at=resume.uploaded_at,
        extraction_warnings=warnings,
    )


@router.post(
    "/analyze",
    response_model=ResumeDetailResponse,
    summary="Analyze an uploaded resume using Groq after explicit consent",
    dependencies=[Depends(enforce_auth_rate_limit("resume_analyze"))],
)
async def analyze_resume(
    payload: ResumeAnalyzeRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        resume = await analyze_owned_resume(
            db,
            resume_id=payload.resume_id,
            user=current_user,
            consent=payload.consent,
        )
    except LLMError as exc:
        headers = {"Retry-After": str(exc.retry_after)} if exc.retry_after is not None else None
        return JSONResponse(
            status_code=exc.status_code,
            content=exc.to_payload(),
            headers=headers,
        )
    return _to_detail_response(resume)


@router.get(
    "",
    response_model=ResumeListResponse,
    summary="List authenticated user's resume history",
)
async def list_resumes(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> ResumeListResponse:
    rows, total = await list_user_resumes(db, user=current_user, limit=limit, offset=offset)
    return ResumeListResponse(
        items=[_to_summary_item(r) for r in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/{resume_id}",
    response_model=ResumeDetailResponse,
    summary="Retrieve a specific resume's metadata and analysis results",
)
async def get_resume_detail(
    resume_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> ResumeDetailResponse:
    resume = await get_owned_resume(db, resume_id=resume_id, user=current_user)
    return _to_detail_response(resume)


@router.get(
    "/{resume_id}/text",
    response_model=ResumeTextResponse,
    summary="Review extracted and PII-redacted text before external AI analysis",
)
async def get_resume_text(
    resume_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> ResumeTextResponse:
    resume = await get_owned_resume(db, resume_id=resume_id, user=current_user)
    extracted, redacted, notes = await get_redacted_text_preview(resume)
    return ResumeTextResponse(
        id=resume.id,
        original_filename=resume.original_filename,
        extracted_text=extracted,
        redacted_text=redacted,
        redaction_notes=notes,
        character_count=len(extracted),
    )


@router.get(
    "/{resume_id}/sync-preview",
    response_model=ResumeSyncPreviewResponse,
    summary="Preview proposed profile updates from an analyzed resume",
)
async def preview_resume_sync(
    resume_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> ResumeSyncPreviewResponse:
    resume = await get_owned_resume(db, resume_id=resume_id, user=current_user)
    return await build_sync_preview(db, resume=resume, user=current_user)


@router.post(
    "/{resume_id}/sync",
    response_model=ResumeSyncResponse,
    summary="Apply explicitly approved resume updates to the user's profile",
)
async def sync_resume_to_profile(
    resume_id: uuid.UUID,
    payload: ResumeSyncRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> ResumeSyncResponse:
    resume = await get_owned_resume(db, resume_id=resume_id, user=current_user)
    return await apply_sync_selection(db, resume=resume, user=current_user, payload=payload)


@router.delete(
    "/{resume_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a resume file and its associated analysis",
)
async def delete_resume(
    resume_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> Response:
    await delete_owned_resume(db, resume_id=resume_id, user=current_user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
