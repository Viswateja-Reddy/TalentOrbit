"""Authenticated FastAPI router for Phase 12.1 Career Scenario Simulation."""

from typing import Optional
import uuid

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from core.dependencies import get_current_active_user
from models.user import User
from services.scenario_service import (
    compare_all_strategies,
    compare_saved_scenarios,
    create_saved_scenario,
    delete_saved_scenario,
    duplicate_saved_scenario,
    export_scenario,
    get_projection_vs_actual,
    get_saved_scenario,
    get_scenario_roadmap_preview,
    list_saved_scenarios,
    preview_what_if_scenario,
    rebase_scenario_confirm,
    rebase_scenario_preview,
    update_saved_scenario,
)
from utils.scenario_projection import LEARNING_STRATEGIES

router = APIRouter(prefix="/scenarios", tags=["Scenario Simulation"])


class ScenarioPreviewRequest(BaseModel):
    role_id: uuid.UUID
    skill_overrides: dict[str, float] = Field(default_factory=dict)
    duration_weeks: int = Field(default=12, ge=1, le=52)
    study_days_per_week: int = Field(default=5, ge=1, le=7)
    daily_minutes: int = Field(default=90, ge=15, le=480)
    strategy_id: str = Field(default="balanced", max_length=40)
    custom_allocation: Optional[dict[str, float]] = None


class CreateScenarioRequest(ScenarioPreviewRequest):
    scenario_name: str = Field(min_length=1, max_length=200)
    company_id: Optional[uuid.UUID] = None
    strategy_description: Optional[str] = Field(default=None, max_length=1000)


class UpdateScenarioRequest(BaseModel):
    scenario_name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    strategy_description: Optional[str] = Field(default=None, max_length=1000)
    skill_overrides: Optional[dict[str, float]] = None
    duration_weeks: Optional[int] = Field(default=None, ge=1, le=52)
    study_days_per_week: Optional[int] = Field(default=None, ge=1, le=7)
    daily_minutes: Optional[int] = Field(default=None, ge=15, le=480)
    strategy_id: Optional[str] = Field(default=None, max_length=40)


class CompareStrategiesRequest(BaseModel):
    role_id: uuid.UUID
    duration_weeks: int = Field(default=12, ge=1, le=52)
    study_days_per_week: int = Field(default=5, ge=1, le=7)
    daily_minutes: int = Field(default=90, ge=15, le=480)
    custom_allocation: Optional[dict[str, float]] = None


class CompareSavedScenariosRequest(BaseModel):
    scenario_ids: list[uuid.UUID] = Field(min_length=2, max_length=4)


@router.get("/options", summary="Available built-in learning strategies")
async def scenario_options(current_user: User = Depends(get_current_active_user)) -> dict:
    return {
        "strategies": [{"id": k, **v} for k, v in LEARNING_STRATEGIES.items()],
    }


@router.get("", summary="List user's saved hypothetical scenarios")
async def get_scenarios(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    items = await list_saved_scenarios(db, user_id=current_user.id)
    return {"scenarios": items, "total": len(items)}


@router.post("/preview", summary="Stateless isolated what-if scenario preview")
async def post_scenario_preview(
    payload: ScenarioPreviewRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await preview_what_if_scenario(
        db,
        user=current_user,
        role_id=payload.role_id,
        skill_overrides=payload.skill_overrides,
        duration_weeks=payload.duration_weeks,
        study_days_per_week=payload.study_days_per_week,
        daily_minutes=payload.daily_minutes,
        strategy_id=payload.strategy_id,
        custom_allocation=payload.custom_allocation,
    )


@router.post("/strategies/compare", summary="Compare all 6 built-in learning strategies (+ optional custom)")
async def post_compare_strategies(
    payload: CompareStrategiesRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await compare_all_strategies(
        db,
        user=current_user,
        role_id=payload.role_id,
        duration_weeks=payload.duration_weeks,
        study_days_per_week=payload.study_days_per_week,
        daily_minutes=payload.daily_minutes,
        custom_allocation=payload.custom_allocation,
    )


@router.post("/compare", summary="Compare 2 to 4 saved scenarios side by side")
async def post_compare_saved_scenarios(
    payload: CompareSavedScenariosRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await compare_saved_scenarios(db, user_id=current_user.id, scenario_ids=payload.scenario_ids)


@router.post("", status_code=status.HTTP_201_CREATED, summary="Save an isolated hypothetical scenario")
async def post_save_scenario(
    payload: CreateScenarioRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await create_saved_scenario(
        db,
        user=current_user,
        scenario_name=payload.scenario_name,
        role_id=payload.role_id,
        company_id=payload.company_id,
        skill_overrides=payload.skill_overrides,
        duration_weeks=payload.duration_weeks,
        study_days_per_week=payload.study_days_per_week,
        daily_minutes=payload.daily_minutes,
        strategy_id=payload.strategy_id,
        strategy_description=payload.strategy_description,
    )


@router.get("/{scenario_id}", summary="Get full details of a saved scenario")
async def get_scenario_detail(
    scenario_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await get_saved_scenario(db, user_id=current_user.id, scenario_id=scenario_id)


@router.patch("/{scenario_id}", summary="Update or rename a saved scenario (records version history)")
async def patch_scenario(
    scenario_id: uuid.UUID,
    payload: UpdateScenarioRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await update_saved_scenario(
        db,
        user=current_user,
        scenario_id=scenario_id,
        scenario_name=payload.scenario_name,
        strategy_description=payload.strategy_description,
        skill_overrides=payload.skill_overrides,
        duration_weeks=payload.duration_weeks,
        study_days_per_week=payload.study_days_per_week,
        daily_minutes=payload.daily_minutes,
        strategy_id=payload.strategy_id,
    )


@router.post("/{scenario_id}/duplicate", status_code=status.HTTP_201_CREATED, summary="Duplicate a saved scenario with smart numbering")
async def post_duplicate_scenario(
    scenario_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await duplicate_saved_scenario(db, user_id=current_user.id, scenario_id=scenario_id)


@router.post("/{scenario_id}/rebase-preview", summary="Preview rebasing a scenario onto current Career Twin baseline")
async def post_rebase_preview(
    scenario_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await rebase_scenario_preview(db, user=current_user, scenario_id=scenario_id)


@router.post("/{scenario_id}/rebase", summary="Confirm rebasing a scenario onto current Career Twin baseline")
async def post_rebase_confirm(
    scenario_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await rebase_scenario_confirm(db, user=current_user, scenario_id=scenario_id)


@router.get("/{scenario_id}/projection-vs-actual", summary="Compare a saved scenario projection against actual readiness history")
async def get_scenario_projection_vs_actual(
    scenario_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await get_projection_vs_actual(db, user_id=current_user.id, scenario_id=scenario_id)


@router.post("/{scenario_id}/roadmap-preview", summary="Preview converting a saved scenario into a learning roadmap")
async def post_scenario_roadmap_preview(
    scenario_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await get_scenario_roadmap_preview(db, user_id=current_user.id, scenario_id=scenario_id)


@router.get("/{scenario_id}/export", summary="Export a saved scenario as JSON or CSV")
async def get_scenario_export(
    scenario_id: uuid.UUID,
    fmt: str = Query(default="json", alias="format", pattern="^(json|csv)$"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> Response:
    content, media_type, filename = await export_scenario(db, user_id=current_user.id, scenario_id=scenario_id, fmt=fmt)
    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.delete("/{scenario_id}", summary="Delete a saved scenario")
async def remove_scenario(
    scenario_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await delete_saved_scenario(db, user_id=current_user.id, scenario_id=scenario_id)
