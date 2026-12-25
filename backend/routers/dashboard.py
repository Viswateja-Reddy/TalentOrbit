"""Authenticated FastAPI router for the redesigned Phase 13 Main Dashboard."""

from typing import Optional
import uuid

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from core.dependencies import get_current_active_user
from models.user import User
from services.action_center_service import (
    get_dashboard_preferences,
    get_ranked_actions,
    save_dashboard_preferences,
)
from services.analytics_service import get_unified_timeline
from services.coordination_service import coordination_bus
from services.dashboard_service import get_dashboard_overview, get_today_schedule

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


class DashboardPrefsRequest(BaseModel):
    density: str = "comfortable"
    widgets: list[dict] = []


@router.get("/preferences", summary="Get per-user dashboard personalization preferences")
async def dashboard_get_prefs(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await get_dashboard_preferences(db, user_id=current_user.id)


@router.patch("/preferences", summary="Save per-user dashboard personalization preferences")
async def dashboard_save_prefs(
    payload: DashboardPrefsRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await save_dashboard_preferences(db, user_id=current_user.id, prefs=payload.model_dump())


@router.get("/coordination-status", summary="Recent idempotent multi-agent coordination events")
async def dashboard_coordination_status(
    current_user: User = Depends(get_current_active_user),
) -> dict:
    events = coordination_bus.recent_events(user_id=str(current_user.id), limit=15)
    return {"events": events, "total": len(events)}


@router.get("/overview", summary="Unified personalized Bento Dashboard overview")
async def dashboard_overview(
    role_id: Optional[uuid.UUID] = Query(default=None),
    company_id: Optional[uuid.UUID] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await get_dashboard_overview(db, user=current_user, role_id=role_id, company_id=company_id)


@router.get("/today", summary="Today's scheduled roadmap tasks")
async def dashboard_today(
    limit: int = Query(default=8, ge=1, le=30),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await get_today_schedule(db, user=current_user, limit=limit)


@router.get("/actions", summary="Top ranked personalized focus actions")
async def dashboard_actions(
    limit: int = Query(default=8, ge=1, le=30),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    items = await get_ranked_actions(db, user=current_user, limit=limit)
    return {"actions": items, "total": len(items)}


@router.get("/activity", summary="Recent unified learning activity feed")
async def dashboard_activity(
    limit: int = Query(default=12, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    items = await get_unified_timeline(db, user=current_user, limit=limit)
    return {"activity": items, "total": len(items)}
