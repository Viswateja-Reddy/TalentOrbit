"""Authenticated FastAPI router for Phase 13 Personal Goals & Milestones."""

from datetime import datetime
from typing import Optional
import uuid

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from core.dependencies import get_current_active_user
from models.user import User
from services.goal_service import (
    create_goal,
    delete_goal,
    get_goal,
    get_goal_history,
    list_goals,
    update_goal,
)

router = APIRouter(prefix="/goals", tags=["Goals"])


class CreateGoalRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=1000)
    goal_type: str = Field(max_length=60)
    role_id: Optional[uuid.UUID] = None
    skill_id: Optional[uuid.UUID] = None
    starting_value: float = 0.0
    target_value: float
    target_mode: str = Field(default="absolute", pattern="^(absolute|additional)$")
    unit: Optional[str] = Field(default=None, max_length=30)
    lower_is_better: bool = False
    is_auto_tracked: Optional[bool] = None
    priority: str = Field(default="medium", pattern="^(low|medium|high|critical)$")
    start_date: Optional[datetime] = None
    deadline: Optional[datetime] = None


class UpdateGoalRequest(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=1000)
    target_value: Optional[float] = None
    current_value: Optional[float] = None
    priority: Optional[str] = Field(default=None, pattern="^(low|medium|high|critical)$")
    status: Optional[str] = Field(default=None, pattern="^(on_track|paused|archived)$")
    deadline: Optional[datetime] = None


@router.get("", summary="List user's goals (auto-syncing evidence-tracked goals)")
async def get_all_goals(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    items = await list_goals(db, user_id=current_user.id)
    return {"goals": items, "total": len(items)}


@router.post("", status_code=status.HTTP_201_CREATED, summary="Create a personal goal")
async def post_create_goal(
    payload: CreateGoalRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await create_goal(db, user=current_user, data=payload.model_dump())


@router.get("/{goal_id}", summary="Get a single goal")
async def get_single_goal(
    goal_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await get_goal(db, user_id=current_user.id, goal_id=goal_id)


@router.patch("/{goal_id}", summary="Update goal target, status, or manual progress")
async def patch_goal(
    goal_id: uuid.UUID,
    payload: UpdateGoalRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await update_goal(db, user_id=current_user.id, goal_id=goal_id, data=payload.model_dump(exclude_unset=True))


@router.delete("/{goal_id}", summary="Delete a goal")
async def remove_goal(
    goal_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await delete_goal(db, user_id=current_user.id, goal_id=goal_id)


@router.get("/{goal_id}/history", summary="Get progress history for a goal")
async def goal_history(
    goal_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    items = await get_goal_history(db, user_id=current_user.id, goal_id=goal_id)
    return {"history": items, "total": len(items)}
