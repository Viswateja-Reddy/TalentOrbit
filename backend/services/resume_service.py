"""Core resume lifecycle service: upload, list, detail, redacted text, analyze, delete."""

from datetime import datetime, timezone
import uuid

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ai.llm_engine import LLMError
from core.config import settings
from models.resume import Resume
from models.user import User
from services.file_storage_service import (
    delete_private_resume_file,
    save_private_resume_file,
)
from services.resume_analysis_service import run_resume_llm_analysis
from services.resume_parser import ResumeParseError, extract_resume_text
from utils.file_validation import FileValidationError, validate_resume_upload
from utils.pii_redaction import redact_pii_for_llm


async def _read_upload_bounded(upload_file: UploadFile, max_bytes: int) -> bytes:
    """Read an uploaded file in bounded chunks to prevent memory exhaustion."""
    chunks: list[bytes] = []
    total = 0
    chunk_size = 64 * 1024
    while True:
        chunk = await upload_file.read(chunk_size)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            limit_mb = max_bytes // (1024 * 1024)
            raise FileValidationError(
                f"File exceeds the maximum allowed size of {limit_mb} MB.",
                status_code=413,
            )
        chunks.append(chunk)
    return b"".join(chunks)


async def upload_and_parse_resume(
    db: AsyncSession,
    *,
    user: User,
    upload_file: UploadFile,
) -> tuple[Resume, list[str]]:
    """Validate, locally store, and extract text from a PDF/DOCX without calling Groq."""
    try:
        data = await _read_upload_bounded(upload_file, settings.resume_max_file_bytes)
        display_name, file_type = validate_resume_upload(
            filename=upload_file.filename,
            content_type=upload_file.content_type,
            data=data,
            max_bytes=settings.resume_max_file_bytes,
            allowed_extensions=settings.allowed_resume_extensions,
        )
    except FileValidationError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    try:
        extracted_text, warnings = await extract_resume_text(data, file_type)
    except ResumeParseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    storage_name = await save_private_resume_file(data, file_type)
    resume = Resume(
        user_id=user.id,
        original_filename=display_name,
        stored_file_path=storage_name,
        file_type=file_type,
        file_size=len(data),
        extracted_text=extracted_text,
        processing_status="text_extracted",
        analysis_result={"_meta": {"sync_status": "not_synced", "upload_warnings": warnings}},
    )
    db.add(resume)
    try:
        await db.commit()
        await db.refresh(resume)
    except Exception:
        await db.rollback()
        delete_private_resume_file(storage_name)
        raise

    return resume, warnings


async def get_owned_resume(
    db: AsyncSession,
    *,
    resume_id: uuid.UUID,
    user: User,
) -> Resume:
    resume = (
        await db.execute(
            select(Resume).where(Resume.id == resume_id, Resume.user_id == user.id)
        )
    ).scalar_one_or_none()
    if resume is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found.",
        )
    return resume


async def list_user_resumes(
    db: AsyncSession,
    *,
    user: User,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[Resume], int]:
    total = (
        await db.execute(
            select(func.count(Resume.id)).where(Resume.user_id == user.id)
        )
    ).scalar_one()
    rows = (
        await db.execute(
            select(Resume)
            .where(Resume.user_id == user.id)
            .order_by(Resume.uploaded_at.desc())
            .limit(limit)
            .offset(offset)
        )
    ).scalars().all()
    return list(rows), int(total)


async def get_redacted_text_preview(resume: Resume) -> tuple[str, str, list[str]]:
    extracted = resume.extracted_text or ""
    redacted, notes = redact_pii_for_llm(extracted)
    return extracted, redacted, notes


async def analyze_owned_resume(
    db: AsyncSession,
    *,
    resume_id: uuid.UUID,
    user: User,
    consent: bool,
) -> Resume:
    """Analyze a resume with explicit consent without holding a DB transaction open during LLM call."""
    if not consent:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Explicit consent is required before sending extracted resume text to Groq.",
        )

    resume = await get_owned_resume(db, resume_id=resume_id, user=user)
    if resume.processing_status == "analyzing":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This resume is currently being analyzed. Please wait.",
        )

    extracted_text = resume.extracted_text or ""
    if not extracted_text.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No extracted text is available for this resume.",
        )

    previous_status = resume.processing_status
    previous_result = dict(resume.analysis_result) if resume.analysis_result else {}
    has_prior_analysis = "technical_skills" in previous_result

    resume.processing_status = "analyzing"
    consent_at = datetime.now(timezone.utc).isoformat()
    await db.commit()

    try:
        analysis_dict, clean_tech, metadata = await run_resume_llm_analysis(extracted_text)
    except LLMError as exc:
        # Preserve prior successful analysis if a reanalysis fails
        if has_prior_analysis:
            resume.processing_status = previous_status
        else:
            resume.processing_status = "failed"
            meta = dict(previous_result.get("_meta") or {})
            meta["last_error"] = exc.message
            meta["last_error_code"] = exc.error_code
            meta["last_request_id"] = exc.request_id
            resume.analysis_result = {"_meta": meta}
        await db.commit()
        raise exc

    metadata["consent_at"] = consent_at
    metadata["sync_status"] = "not_synced"
    analysis_dict["_meta"] = metadata

    resume.extracted_skills = clean_tech
    resume.analysis_result = analysis_dict
    resume.processing_status = "analyzed"
    await db.commit()
    await db.refresh(resume)
    return resume


async def delete_owned_resume(
    db: AsyncSession,
    *,
    resume_id: uuid.UUID,
    user: User,
) -> None:
    resume = await get_owned_resume(db, resume_id=resume_id, user=user)
    storage_name = resume.stored_file_path

    if not delete_private_resume_file(storage_name):
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not remove the stored resume file. Please try again.",
        )

    await db.delete(resume)
    await db.commit()
