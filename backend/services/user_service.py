"""User profile and manual skill management business logic."""

import uuid

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from core.security import normalize_skill_name
from models.career_role import CareerRole
from models.company import Company, CompanyRole
from models.skill import Skill, UserSkill
from models.user import User
from schemas.skill import UserSkillRequest
from schemas.user import UserProfileUpdateRequest


async def update_user_profile(
    db: AsyncSession,
    *,
    user: User,
    payload: UserProfileUpdateRequest,
) -> User:
    """Apply explicit partial updates to editable profile fields only."""
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        return user

    target_company_id = updates.get("target_company_id", user.target_company_id)
    target_role_id = updates.get("target_role_id", user.target_role_id)

    if "target_company_id" in updates and updates["target_company_id"] is not None:
        company = await db.get(Company, updates["target_company_id"])
        if company is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Referenced target company does not exist.",
            )

    if "target_role_id" in updates and updates["target_role_id"] is not None:
        role = await db.get(CareerRole, updates["target_role_id"])
        if role is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Referenced target career role does not exist.",
            )

    if (
        ("target_company_id" in updates or "target_role_id" in updates)
        and target_company_id is not None
        and target_role_id is not None
    ):
        pair_exists = (
            await db.execute(
                select(CompanyRole.id).where(
                    CompanyRole.company_id == target_company_id,
                    CompanyRole.role_id == target_role_id,
                )
            )
        ).scalar_one_or_none()
        if pair_exists is None:
            # Allow only if the role is associated with the company when mappings exist
            company_has_mappings = (
                await db.execute(
                    select(CompanyRole.id)
                    .where(CompanyRole.company_id == target_company_id)
                    .limit(1)
                )
            ).scalar_one_or_none()
            if company_has_mappings is not None:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    detail="Selected career role is not mapped to the selected company.",
                )

    for field_name, value in updates.items():
        setattr(user, field_name, value)

    await db.commit()
    await db.refresh(user)
    return user


async def get_user_skills(db: AsyncSession, *, user: User) -> list[UserSkill]:
    """Return all skills associated with ``user``, eagerly loading catalog rows."""
    stmt = (
        select(UserSkill)
        .where(UserSkill.user_id == user.id)
        .options(selectinload(UserSkill.skill))
        .order_by(UserSkill.created_at.asc())
    )
    return list((await db.execute(stmt)).scalars().all())


async def _get_or_create_skill(db: AsyncSession, *, name: str) -> Skill:
    normalized = normalize_skill_name(name)
    skill = (
        await db.execute(select(Skill).where(Skill.normalized_name == normalized))
    ).scalar_one_or_none()
    if skill is not None:
        return skill

    skill = Skill(name=name, normalized_name=normalized)
    try:
        async with db.begin_nested():
            db.add(skill)
            await db.flush()
        return skill
    except IntegrityError:
        existing = (
            await db.execute(select(Skill).where(Skill.normalized_name == normalized))
        ).scalar_one()
        return existing


async def replace_manual_user_skills(
    db: AsyncSession,
    *,
    user: User,
    submitted_skills: list[UserSkillRequest],
) -> list[UserSkill]:
    """Replace the user's manually entered skills while preserving non-manual evidence.

    - Normalizes skill names to prevent duplicate catalog entries.
    - Deduplicates repeated names within the same request (last entry wins).
    - Always assigns ``source='manual'`` for newly added skills.
    - Preserves existing non-manual skills (assessment/resume/interview/milestone)
      and any ``user_skills`` rows that have linked ``skill_evidence`` records.
    - Never deletes shared ``skills`` catalog records.
    """
    deduped: dict[str, UserSkillRequest] = {}
    for item in submitted_skills:
        deduped[normalize_skill_name(item.name)] = item

    existing_rows = (
        await db.execute(
            select(UserSkill)
            .where(UserSkill.user_id == user.id)
            .options(
                selectinload(UserSkill.skill),
                selectinload(UserSkill.evidence_records),
            )
        )
    ).scalars().all()
    existing_by_norm = {row.skill.normalized_name: row for row in existing_rows}

    submitted_norms = set(deduped.keys())

    # Remove omitted manual skills ONLY if they have no historical evidence attached
    for norm, row in existing_by_norm.items():
        if norm not in submitted_norms and row.source == "manual" and not row.evidence_records:
            await db.delete(row)

    # Upsert submitted skills
    for norm, item in deduped.items():
        existing = existing_by_norm.get(norm)
        if existing is not None:
            # Preserve assessed/evidence-backed proficiency; only update manual entries
            if existing.source == "manual" and not existing.evidence_records:
                existing.proficiency_level = item.proficiency_level
        else:
            skill = await _get_or_create_skill(db, name=item.name)
            db.add(
                UserSkill(
                    user_id=user.id,
                    skill_id=skill.id,
                    proficiency_level=item.proficiency_level,
                    source="manual",
                )
            )

    await db.commit()
    return await get_user_skills(db, user=user)


async def update_self_rated_skill_proficiency(
    db: AsyncSession,
    *,
    user: User,
    user_skill_id: uuid.UUID,
    proficiency_level: float,
) -> UserSkill:
    """Update self-assessed proficiency for an owned ``manual`` or ``resume`` skill.

    Preserves the original ``source`` and rejects edits to protected
    ``assessment``/``interview``/``milestone`` or evidence-backed skills.
    """
    stmt = (
        select(UserSkill)
        .where(UserSkill.id == user_skill_id, UserSkill.user_id == user.id)
        .options(
            selectinload(UserSkill.skill),
            selectinload(UserSkill.evidence_records),
        )
    )
    row = (await db.execute(stmt)).scalar_one_or_none()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Skill record not found.",
        )

    has_protected_evidence = any(
        getattr(ev, "evidence_type", None) not in {"assessment", "practice_test", "interview"}
        for ev in (row.evidence_records or [])
    )
    if row.source not in {"manual", "resume"} or has_protected_evidence:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Evidence-backed or assessed skill proficiency cannot be edited manually.",
        )

    row.proficiency_level = proficiency_level
    await db.commit()
    await db.refresh(row, attribute_names=["proficiency_level", "updated_at"])
    return row
