"""Authenticated FastAPI router for Phase 11 Career Twin Engine."""

from typing import Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import JSONResponse, PlainTextResponse
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from core.dependencies import get_current_active_user
from models.user import User
from services.career_twin_service import (
    compare_twin_snapshots,
    export_twin_csv,
    get_or_generate_twin_insights,
    get_twin_analytics,
    get_twin_overview,
    get_twin_skill_detail,
    list_twin_evidence,
    list_twin_skills,
    list_twin_snapshots,
    list_twin_timeline,
    preview_skill_split,
    sync_career_twin,
)

router = APIRouter(prefix="/career-twin", tags=["Career Twin Engine"])


class CompareSnapshotsRequest(BaseModel):
    snapshot_id_a: uuid.UUID
    snapshot_id_b: uuid.UUID


class GenerateInsightsRequest(BaseModel):
    use_ai: bool = False
    ai_consent: bool = False
    force_refresh: bool = True


class SplitPreviewRequest(BaseModel):
    user_skill_id: uuid.UUID


@router.get("", summary="Career Twin overview")
@router.get("/overview", summary="Career Twin overview")
async def career_twin_overview(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await get_twin_overview(db, user=current_user)


@router.get("/status", summary="Career Twin sync status")
async def career_twin_status(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    ov = await get_twin_overview(db, user=current_user)
    return {
        "twin_id": ov["twin_id"],
        "twin_version": ov["twin_version"],
        "scoring_version": ov["scoring_version"],
        "last_synced_at": ov["last_synced_at"],
        "total_skills": ov["metrics"]["total_skills"],
        "demonstrated_skills": ov["metrics"]["demonstrated_skills"],
    }


@router.post("/refresh", summary="Idempotently synchronize Career Twin from authoritative data")
async def career_twin_refresh(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await sync_career_twin(db, user=current_user, trigger_reason="manual_refresh")


@router.get("/skills", summary="List Career Twin skills with filtering and sorting")
async def career_twin_skills(
    category: Optional[str] = Query(default=None, max_length=100),
    search: Optional[str] = Query(default=None, max_length=120),
    filter_mode: Optional[str] = Query(default=None, max_length=40),
    sort_by: str = Query(default="priority", max_length=40),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    items = await list_twin_skills(
        db, user=current_user, category=category, search=search, filter_mode=filter_mode, sort_by=sort_by
    )
    return {"skills": items, "total": len(items)}


@router.get("/skills/{skill_id}", summary="Detailed Career Twin skill view with evidence")
async def career_twin_skill_detail(
    skill_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await get_twin_skill_detail(db, user=current_user, skill_id=skill_id)


@router.get("/skills/{skill_id}/explanation", summary="Explainable formula breakdown for a skill")
async def career_twin_skill_explanation(
    skill_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    detail = await get_twin_skill_detail(db, user=current_user, skill_id=skill_id)
    sk = detail["skill"]
    return {
        "skill_id": sk["skill_id"],
        "canonical_name": sk["canonical_name"],
        "self_reported_score": sk["self_reported_score"],
        "demonstrated_score": sk["demonstrated_score"],
        "estimated_score": sk["estimated_score"],
        "confidence_score": sk["confidence_score"],
        "scoring_version": sk["scoring_version"],
        "explanation": sk["explanation"],
        "evidence_count": len(detail["evidence"]),
    }


@router.get("/evidence", summary="Evidence Center listing all eligible & activity records")
async def career_twin_evidence(
    source: Optional[str] = Query(default=None, max_length=50),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    items = await list_twin_evidence(db, user=current_user, source_filter=source)
    return {"evidence": items, "total": len(items)}


@router.get("/analytics", summary="Career Twin growth, category, and confidence analytics")
@router.get("/growth", summary="Career Twin growth analytics")
async def career_twin_analytics(
    days: Optional[int] = Query(default=None, ge=1, le=3650),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await get_twin_analytics(db, user=current_user, days=days)


@router.get("/timeline", summary="Chronological Career Twin learning timeline")
async def career_twin_timeline(
    source_module: Optional[str] = Query(default=None, max_length=60),
    limit: int = Query(default=50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    items = await list_twin_timeline(db, user=current_user, source_module=source_module, limit=limit)
    return {"events": items, "total": len(items)}


@router.get("/snapshots", summary="List historical Career Twin snapshots")
async def career_twin_snapshots(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    items = await list_twin_snapshots(db, user=current_user)
    return {"snapshots": items, "total": len(items)}


@router.post("/snapshots", summary="Create a manual Career Twin snapshot")
async def career_twin_create_snapshot(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await sync_career_twin(db, user=current_user, trigger_reason="manual", create_snapshot_if_changed=True)


@router.post("/compare", summary="Compare two historical Career Twin snapshots")
async def career_twin_compare(
    payload: CompareSnapshotsRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await compare_twin_snapshots(
        db, user=current_user, snapshot_id_a=payload.snapshot_id_a, snapshot_id_b=payload.snapshot_id_b
    )


@router.get("/recommendations", summary="Prioritized skill improvement recommendations")
async def career_twin_recommendations(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    skills = await list_twin_skills(db, user=current_user, sort_by="priority")
    return {"recommendations": skills[:10]}


@router.get("/insights", summary="Get cached deterministic or AI Career Twin insights")
async def career_twin_get_insights(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await get_or_generate_twin_insights(db, user=current_user, force_refresh=False, use_ai=False)


@router.post("/insights/generate", summary="Generate deterministic or consent-gated AI insights")
async def career_twin_generate_insights(
    payload: GenerateInsightsRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    if payload.use_ai and not payload.ai_consent:
        raise HTTPException(status_code=400, detail="Explicit AI consent is required to generate AI insights.")
    return await get_or_generate_twin_insights(
        db,
        user=current_user,
        force_refresh=payload.force_refresh,
        use_ai=payload.use_ai,
        ai_consent=payload.ai_consent,
    )


@router.post("/skills/split-preview", summary="Preview non-destructive split for combined manual skill entry")
async def career_twin_split_preview(
    payload: SplitPreviewRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await preview_skill_split(db, user=current_user, user_skill_id=payload.user_skill_id)


@router.get("/export/csv", summary="Export Career Twin skill inventory as formula-safe CSV")
async def career_twin_export_csv(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> PlainTextResponse:
    content = await export_twin_csv(db, user=current_user)
    return PlainTextResponse(
        content=content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="talentorbit-career-twin.csv"'},
    )


@router.get("/export/json", summary="Export personal Career Twin summary as JSON")
async def career_twin_export_json(
    include_evidence: bool = Query(default=True),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> JSONResponse:
    ov = await get_twin_overview(db, user=current_user)
    skills = await list_twin_skills(db, user=current_user)
    payload: dict = {"overview": ov, "skills": skills}
    if include_evidence:
        payload["evidence"] = await list_twin_evidence(db, user=current_user)
    return JSONResponse(
        content=payload,
        headers={"Content-Disposition": 'attachment; filename="talentorbit-career-twin.json"'},
    )
