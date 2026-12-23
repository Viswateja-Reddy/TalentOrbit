"""Authenticated user profile and manual skill management router."""

import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from core.dependencies import get_current_active_user
from models.skill import UserSkill
from models.user import User
from schemas.skill import (
    UserSkillProficiencyUpdateRequest,
    UserSkillResponse,
    UserSkillsUpdateRequest,
)
from schemas.user import UserProfileUpdateRequest, UserResponse
from services.user_service import (
    get_user_skills,
    replace_manual_user_skills,
    update_self_rated_skill_proficiency,
    update_user_profile,
)

router = APIRouter(prefix="/users", tags=["Users"])


def _to_skill_response(user_skill: UserSkill) -> UserSkillResponse:
    return UserSkillResponse(
        id=user_skill.id,
        skill_id=user_skill.skill_id,
        name=user_skill.skill.name,
        normalized_name=user_skill.skill.normalized_name,
        category=user_skill.skill.category,
        proficiency_level=user_skill.proficiency_level,
        source=user_skill.source,
        last_assessed_at=user_skill.last_assessed_at,
        created_at=user_skill.created_at,
        updated_at=user_skill.updated_at,
    )


@router.get(
    "/me",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve current user's profile",
)
async def get_my_profile(
    current_user: User = Depends(get_current_active_user),
) -> UserResponse:
    """Return the authenticated user's profile."""
    return UserResponse.model_validate(current_user)


@router.put(
    "/me",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Partially update current user's profile",
)
async def update_my_profile(
    payload: UserProfileUpdateRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    """Update only explicitly supplied editable profile fields."""
    updated_user = await update_user_profile(db, user=current_user, payload=payload)
    return UserResponse.model_validate(updated_user)


@router.get(
    "/me/skills",
    response_model=list[UserSkillResponse],
    status_code=status.HTTP_200_OK,
    summary="Retrieve current user's skills",
)
async def list_my_skills(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> list[UserSkillResponse]:
    """Return all skills associated with the authenticated user."""
    rows = await get_user_skills(db, user=current_user)
    return [_to_skill_response(row) for row in rows]


@router.put(
    "/me/skills",
    response_model=list[UserSkillResponse],
    status_code=status.HTTP_200_OK,
    summary="Replace current user's manually entered skills",
)
async def update_my_skills(
    payload: UserSkillsUpdateRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> list[UserSkillResponse]:
    """Replace manually entered skills while preserving non-manual evidence."""
    rows = await replace_manual_user_skills(
        db,
        user=current_user,
        submitted_skills=payload.skills,
    )
    return [_to_skill_response(row) for row in rows]


@router.patch(
    "/me/skills/{user_skill_id}",
    response_model=UserSkillResponse,
    status_code=status.HTTP_200_OK,
    summary="Update self-assessed proficiency for a manual or resume-imported skill",
)
async def update_my_skill_proficiency(
    user_skill_id: uuid.UUID,
    payload: UserSkillProficiencyUpdateRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> UserSkillResponse:
    """Update proficiency while preserving the original skill source."""
    row = await update_self_rated_skill_proficiency(
        db,
        user=current_user,
        user_skill_id=user_skill_id,
        proficiency_level=payload.proficiency_level,
    )
    return _to_skill_response(row)
