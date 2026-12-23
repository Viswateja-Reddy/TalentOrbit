"""Review-first, transactional profile synchronization from analyzed resume data."""

from datetime import datetime, timezone
import uuid

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from core.security import normalize_skill_name
from models.resume import Resume
from models.skill import Skill, UserSkill
from models.user import User
from schemas.resume import (
    ResumeSyncPreviewResponse,
    ResumeSyncRequest,
    ResumeSyncResponse,
    SyncFieldProposal,
    SyncSkillProposal,
)
from utils.education_matcher import compare_education_field

SYNCABLE_FIELDS = ("college", "degree", "branch", "cgpa", "graduation_year")
FIELD_LABELS = {
    "college": "College / University",
    "degree": "Degree",
    "branch": "Branch / Major",
    "cgpa": "CGPA (0–10)",
    "graduation_year": "Graduation year",
}


def _extract_primary_education(analysis_result: dict | None) -> dict:
    edu_list = (analysis_result or {}).get("education") or []
    return edu_list[0] if edu_list and isinstance(edu_list[0], dict) else {}


def _build_field_proposals(user: User, analysis_result: dict | None) -> list[SyncFieldProposal]:
    edu = _extract_primary_education(analysis_result)
    if not edu:
        return []

    evidence_text = edu.get("evidence_text")
    candidates: dict[str, object] = {
        "college": edu.get("institution"),
        "degree": edu.get("degree"),
        "branch": edu.get("branch"),
        "graduation_year": edu.get("end_year"),
    }
    # Only propose CGPA when the resume explicitly reported CGPA on a 0–10 scale (never from %)
    if edu.get("grade_type") == "cgpa" and isinstance(edu.get("grade_value"), (int, float)):
        val = float(edu["grade_value"])
        if 0.0 <= val <= 10.0:
            candidates["cgpa"] = val

    proposals: list[SyncFieldProposal] = []
    for field in SYNCABLE_FIELDS:
        resume_val = candidates.get(field)
        if resume_val is None or resume_val == "":
            continue
        current_val = getattr(user, field)
        cmp_status = compare_education_field(field, current_val, resume_val)
        proposals.append(
            SyncFieldProposal(
                field=field,
                label=FIELD_LABELS[field],
                current_value=current_val,
                resume_value=resume_val,
                status=cmp_status,
                has_conflict=(cmp_status == "different"),
                default_selected=(cmp_status == "new"),
                evidence_text=evidence_text,
            )
        )
    return proposals


async def build_sync_preview(
    db: AsyncSession,
    *,
    resume: Resume,
    user: User,
) -> ResumeSyncPreviewResponse:
    if not resume.analysis_result or "technical_skills" not in resume.analysis_result:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Analyze this resume before previewing profile updates.",
        )

    existing_rows = (
        await db.execute(
            select(UserSkill)
            .where(UserSkill.user_id == user.id)
            .options(selectinload(UserSkill.skill))
        )
    ).scalars().all()
    existing_by_norm = {row.skill.normalized_name: row for row in existing_rows}

    skill_proposals: list[SyncSkillProposal] = []
    for raw_skill in resume.analysis_result.get("technical_skills", []):
        name = raw_skill.get("name", "")
        norm = raw_skill.get("normalized_name") or normalize_skill_name(name)
        verified = raw_skill.get("evidence_verified", True)
        existing = existing_by_norm.get(norm)
        if existing is not None:
            status_label = "existing"
        elif not verified:
            status_label = "needs_review"
        else:
            status_label = "new"

        skill_proposals.append(
            SyncSkillProposal(
                name=name,
                normalized_name=norm,
                category=raw_skill.get("category", "Other Technical"),
                status=status_label,
                existing_proficiency=existing.proficiency_level if existing else None,
                existing_source=existing.source if existing else None,
                evidence_type=raw_skill.get("evidence_type", "explicit"),
                evidence_text=raw_skill.get("evidence_text"),
            )
        )

    return ResumeSyncPreviewResponse(
        resume_id=resume.id,
        profile_updated_at=user.updated_at.isoformat(),
        field_proposals=_build_field_proposals(user, resume.analysis_result),
        skill_proposals=skill_proposals,
    )


async def _get_or_create_skill(db: AsyncSession, *, name: str, category: str) -> Skill:
    norm = normalize_skill_name(name)
    skill = (
        await db.execute(select(Skill).where(Skill.normalized_name == norm))
    ).scalar_one_or_none()
    if skill is not None:
        return skill
    skill = Skill(name=name, normalized_name=norm, category=category)
    try:
        async with db.begin_nested():
            db.add(skill)
            await db.flush()
        return skill
    except IntegrityError:
        return (
            await db.execute(select(Skill).where(Skill.normalized_name == norm))
        ).scalar_one()


async def apply_sync_selection(
    db: AsyncSession,
    *,
    resume: Resume,
    user: User,
    payload: ResumeSyncRequest,
) -> ResumeSyncResponse:
    if not resume.analysis_result or "technical_skills" not in resume.analysis_result:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Analyze this resume before synchronizing profile updates.",
        )

    if payload.expected_profile_updated_at:
        if payload.expected_profile_updated_at != user.updated_at.isoformat():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Your profile changed since the preview was generated. Refresh the preview and try again.",
            )

    proposals_by_field = {
        p.field: p for p in _build_field_proposals(user, resume.analysis_result)
    }
    applied_fields: list[str] = []
    for field in payload.approved_fields:
        if field not in SYNCABLE_FIELDS or field not in proposals_by_field:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"Field '{field}' is not eligible for synchronization.",
            )
        setattr(user, field, proposals_by_field[field].resume_value)
        applied_fields.append(field)

    # Allow importing only skills actually present and verified in this resume's analysis
    allowed_skills = {
        (s.get("normalized_name") or normalize_skill_name(s.get("name", ""))): s
        for s in resume.analysis_result.get("technical_skills", [])
        if s.get("evidence_verified", True)
    }

    existing_rows = (
        await db.execute(
            select(UserSkill)
            .where(UserSkill.user_id == user.id)
            .options(selectinload(UserSkill.skill))
        )
    ).scalars().all()
    existing_norms = {row.skill.normalized_name for row in existing_rows}

    imported_skills: list[str] = []
    for sel in payload.skills_to_import:
        norm = normalize_skill_name(sel.name)
        if norm not in allowed_skills:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"Skill '{sel.name}' is not a verified extraction from this resume.",
            )
        if norm in existing_norms:
            # Never silently overwrite or downgrade existing skills
            continue
        meta = allowed_skills[norm]
        skill = await _get_or_create_skill(
            db,
            name=meta.get("name", sel.name),
            category=meta.get("category", "Other Technical"),
        )
        db.add(
            UserSkill(
                user_id=user.id,
                skill_id=skill.id,
                proficiency_level=sel.proficiency_level,
                source="resume",
            )
        )
        existing_norms.add(norm)
        imported_skills.append(skill.name)

    # Record sync metadata without erasing the analysis result
    updated_result = dict(resume.analysis_result)
    meta_envelope = dict(updated_result.get("_meta") or {})
    meta_envelope["sync_status"] = "synchronized"
    meta_envelope["last_synced_at"] = datetime.now(timezone.utc).isoformat()
    updated_result["_meta"] = meta_envelope
    resume.analysis_result = updated_result
    resume.processing_status = "synchronized"

    await db.commit()
    return ResumeSyncResponse(
        resume_id=resume.id,
        applied_fields=applied_fields,
        imported_skills=imported_skills,
        sync_status="synchronized",
        message="Selected profile updates applied successfully.",
    )
