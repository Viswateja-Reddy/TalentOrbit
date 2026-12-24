"""Authenticated FastAPI router for Personalized & Adaptive Learning Roadmaps."""

import uuid

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from core.dependencies import get_current_active_user
from models.user import User
from schemas.roadmap import (
    RoadmapAdaptPreviewResponse,
    RoadmapAdaptRequest,
    RoadmapDetailResponse,
    RoadmapListItem,
    RoadmapOptionsResponse,
    RoadmapPreviewResponse,
    RoadmapScheduleConfig,
    RoadmapTaskUpdateRequest,
)
from services.roadmap_service import (
    apply_adaptation,
    build_roadmap_detail,
    delete_roadmap,
    generate_roadmap,
    get_active_roadmap,
    get_roadmap_options,
    list_roadmaps,
    list_versions,
    preview_adaptation,
    preview_roadmap,
    retry_enrichment,
    set_roadmap_status,
    update_task,
)

router = APIRouter(prefix="/roadmaps", tags=["Learning Roadmaps"])


@router.get("/options", response_model=RoadmapOptionsResponse, summary="Roadmap setup options")
async def roadmap_options(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> RoadmapOptionsResponse:
    return await get_roadmap_options(db, current_user)


@router.post("/preview", response_model=RoadmapPreviewResponse, summary="Preview workload & feasibility")
async def roadmap_preview(
    payload: RoadmapScheduleConfig,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> RoadmapPreviewResponse:
    return await preview_roadmap(db, current_user, payload)


@router.post(
    "/generate",
    response_model=RoadmapDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Generate and persist a personalized roadmap",
)
async def roadmap_generate(
    payload: RoadmapScheduleConfig,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> RoadmapDetailResponse:
    return await generate_roadmap(db, current_user, payload)


@router.get("/active", response_model=RoadmapDetailResponse | None, summary="Get active roadmap")
async def roadmap_active(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> RoadmapDetailResponse | None:
    return await get_active_roadmap(db, current_user)


@router.get("", response_model=list[RoadmapListItem], summary="List owned roadmaps")
async def roadmap_list(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> list[RoadmapListItem]:
    return await list_roadmaps(db, current_user, limit=limit, offset=offset)


@router.get("/{roadmap_id}", response_model=RoadmapDetailResponse, summary="Get roadmap detail")
async def roadmap_detail(
    roadmap_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> RoadmapDetailResponse:
    return await build_roadmap_detail(db, current_user, roadmap_id)


@router.patch(
    "/{roadmap_id}/tasks/{task_id}",
    response_model=RoadmapDetailResponse,
    summary="Update task completion, notes, or logged time",
)
async def roadmap_update_task(
    roadmap_id: uuid.UUID,
    task_id: uuid.UUID,
    payload: RoadmapTaskUpdateRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> RoadmapDetailResponse:
    return await update_task(db, current_user, roadmap_id, task_id, payload)


@router.post(
    "/{roadmap_id}/adapt-preview",
    response_model=RoadmapAdaptPreviewResponse,
    summary="Preview adaptive schedule changes",
)
async def roadmap_adapt_preview(
    roadmap_id: uuid.UUID,
    payload: RoadmapAdaptRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> RoadmapAdaptPreviewResponse:
    return await preview_adaptation(db, current_user, roadmap_id, payload)


@router.post(
    "/{roadmap_id}/adapt",
    response_model=RoadmapDetailResponse,
    summary="Apply accepted adaptive schedule changes preserving completed work",
)
async def roadmap_adapt(
    roadmap_id: uuid.UUID,
    payload: RoadmapAdaptRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> RoadmapDetailResponse:
    return await apply_adaptation(db, current_user, roadmap_id, payload)


@router.post("/{roadmap_id}/pause", response_model=RoadmapDetailResponse, summary="Pause roadmap")
async def roadmap_pause(
    roadmap_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> RoadmapDetailResponse:
    return await set_roadmap_status(db, current_user, roadmap_id, "paused")


@router.post("/{roadmap_id}/resume", response_model=RoadmapDetailResponse, summary="Resume roadmap")
async def roadmap_resume(
    roadmap_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> RoadmapDetailResponse:
    return await set_roadmap_status(db, current_user, roadmap_id, "active")


@router.post("/{roadmap_id}/archive", response_model=RoadmapDetailResponse, summary="Archive roadmap")
async def roadmap_archive(
    roadmap_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> RoadmapDetailResponse:
    return await set_roadmap_status(db, current_user, roadmap_id, "archived")


@router.get("/{roadmap_id}/versions", summary="List roadmap version history")
async def roadmap_versions(
    roadmap_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> list[dict]:
    return await list_versions(db, current_user, roadmap_id)


@router.post(
    "/{roadmap_id}/enrich",
    response_model=RoadmapDetailResponse,
    summary="Retry optional AI enrichment without regenerating roadmap",
)
async def roadmap_enrich(
    roadmap_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> RoadmapDetailResponse:
    return await retry_enrichment(db, current_user, roadmap_id)


@router.delete(
    "/{roadmap_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete an owned roadmap",
)
async def roadmap_delete(
    roadmap_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> Response:
    await delete_roadmap(db, current_user, roadmap_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
