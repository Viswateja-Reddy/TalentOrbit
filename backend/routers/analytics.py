"""Authenticated FastAPI router for Phase 13 Advanced Analytics Workspace."""

from typing import Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from core.dependencies import get_current_active_user
from models.career_role import CareerRole
from models.company import Company
from models.user import User
from services.action_center_service import get_ranked_actions, update_action_state
from services.analytics_report_service import (
    generate_analytics_csv,
    generate_analytics_json,
    generate_analytics_pdf,
    generate_custom_analytics_pdf,
)
from services.analytics_service import (
    generate_cached_analytics_insights,
    get_activity_heatmap,
    get_analytics_overview,
    get_assessments_analytics,
    get_cross_module_intelligence,
    get_interviews_analytics,
    get_learning_analytics,
    get_skills_analytics,
    get_unified_timeline,
)
from services.readiness_service import compute_user_readiness, explore_career_paths, list_readiness_history
from sqlalchemy import desc
from models.analytics import AnalyticsInsight
from utils.analytics_math import compute_conservative_projection, compute_period_delta

router = APIRouter(prefix="/analytics", tags=["Analytics"])


class InsightGenerateRequest(BaseModel):
    role_id: Optional[uuid.UUID] = None
    ai_consent: bool = False
    force_refresh: bool = False


class ActionStateRequest(BaseModel):
    state: str = Field(pattern="^(active|completed|snoozed|dismissed)$")
    title: Optional[str] = None
    source_module: str = "analytics"
    snooze_days: int = Field(default=3, ge=1, le=30)


class ComparePeriodsRequest(BaseModel):
    previous_value: Optional[float] = None
    current_value: Optional[float] = None


class ReportExportRequest(BaseModel):
    role_id: Optional[uuid.UUID] = None
    range_key: str = "all"
    ai_consent: bool = False


class CustomReportRequest(ReportExportRequest):
    title: Optional[str] = Field(default=None, max_length=120)
    sections: list[str] = Field(
        default_factory=lambda: ["readiness", "skills", "learning", "assessments", "interviews", "insights", "methodology"]
    )


class CompareRangeRequest(BaseModel):
    range_a: str = "30d"
    range_b: str = "90d"
    role_id: Optional[uuid.UUID] = None


@router.get("/options", summary="Available filter options for analytics")
async def analytics_options(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    roles = (await db.execute(select(CareerRole).order_by(CareerRole.title))).scalars().all()
    comps = (await db.execute(select(Company).order_by(Company.name))).scalars().all()
    return {
        "roles": [{"id": str(r.id), "title": r.title} for r in roles],
        "companies": [{"id": str(c.id), "name": c.name} for c in comps],
        "ranges": ["7d", "30d", "90d", "180d", "365d", "all"],
        "default_role_id": str(current_user.target_role_id) if current_user.target_role_id else None,
    }


@router.get("/overview", summary="Unified analytics overview")
async def analytics_overview(
    role_id: Optional[uuid.UUID] = Query(default=None),
    company_id: Optional[uuid.UUID] = Query(default=None),
    range_key: str = Query(default="all", alias="range"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await get_analytics_overview(db, user=current_user, role_id=role_id, company_id=company_id, range_key=range_key)


@router.get("/skills", summary="Advanced skill proficiency analytics")
async def analytics_skills(
    role_id: Optional[uuid.UUID] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await get_skills_analytics(db, user=current_user, role_id=role_id)


@router.get("/learning", summary="Effort-weighted learning & roadmap analytics")
async def analytics_learning(
    range_key: str = Query(default="all", alias="range"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await get_learning_analytics(db, user=current_user, range_key=range_key)


@router.get("/assessments", summary="Practice test performance analytics")
async def analytics_assessments(
    range_key: str = Query(default="all", alias="range"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await get_assessments_analytics(db, user=current_user, range_key=range_key)


@router.get("/interviews", summary="Mock interview performance analytics")
async def analytics_interviews(
    range_key: str = Query(default="all", alias="range"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await get_interviews_analytics(db, user=current_user, range_key=range_key)


@router.get("/readiness", summary="Career readiness history, breakdown & alternative paths")
async def analytics_readiness(
    role_id: Optional[uuid.UUID] = Query(default=None),
    company_id: Optional[uuid.UUID] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    rd = await compute_user_readiness(db, user=current_user, role_id=role_id, company_id=company_id, persist_history=False)
    hist = await list_readiness_history(db, user_id=current_user.id, role_id=uuid.UUID(rd["role_id"]), limit=24)
    paths = await explore_career_paths(db, user=current_user)
    return {"readiness": rd, "history": list(reversed(hist)), "career_paths": paths}


@router.get("/heatmap", summary="GitHub-style learning activity heatmap & streaks")
async def analytics_heatmap(
    days: int = Query(default=180, ge=7, le=365),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await get_activity_heatmap(db, user=current_user, days=days)


@router.get("/projections", summary="Conservative multi-horizon readiness projections with sensitivity")
async def analytics_projections(
    role_id: Optional[uuid.UUID] = Query(default=None),
    horizon_days: int = Query(default=60, ge=7, le=180),
    weekly_hours: float = Query(default=10.0, ge=1.0, le=50.0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    rd = await compute_user_readiness(db, user=current_user, role_id=role_id, persist_history=False)
    hist = await list_readiness_history(db, user_id=current_user.id, role_id=uuid.UUID(rd["role_id"]), limit=12)
    horizon_weeks = max(1, round(horizon_days / 7))
    # Derive conservative pace from actual history or study commitment (clearly labeled)
    if len(hist) >= 2:
        vel = round((hist[0]["readiness_score"] - hist[-1]["readiness_score"]) / max(1, len(hist) - 1), 2)
        obs = len(hist)
    else:
        vel = None
        obs = len(hist)
    proj = compute_conservative_projection(
        rd["readiness_score"],
        vel,
        horizon_weeks=horizon_weeks,
        min_observations=2,
        observation_count=obs,
    )
    return {
        "role_title": rd["role_title"],
        "horizon_days": horizon_days,
        "weekly_hours": weekly_hours,
        "history": list(reversed(hist)),
        "projection": proj,
    }


@router.post("/compare/periods", summary="Compare real analytics metrics across two date ranges")
async def analytics_compare_periods(
    payload: CompareRangeRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    a_ass = await get_assessments_analytics(db, user=current_user, range_key=payload.range_a)
    b_ass = await get_assessments_analytics(db, user=current_user, range_key=payload.range_b)
    a_iv = await get_interviews_analytics(db, user=current_user, range_key=payload.range_a)
    b_iv = await get_interviews_analytics(db, user=current_user, range_key=payload.range_b)
    return {
        "period_a": payload.range_a,
        "period_b": payload.range_b,
        "assessments": {
            "delta": compute_period_delta(b_ass["average_score"], a_ass["average_score"]),
            "sample_a": a_ass["completed_tests"],
            "sample_b": b_ass["completed_tests"],
        },
        "interviews": {
            "delta": compute_period_delta(b_iv["average_score"], a_iv["average_score"]),
            "sample_a": a_iv["evaluated_interviews"],
            "sample_b": b_iv["evaluated_interviews"],
        },
        "comparability_note": "Different time windows may have unequal lengths or sample sizes.",
    }


@router.get("/insights/history", summary="List cached analytics insight records")
async def analytics_insights_history(
    limit: int = Query(default=15, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    rows = (
        await db.execute(
            select(AnalyticsInsight)
            .where(AnalyticsInsight.user_id == current_user.id)
            .order_by(desc(AnalyticsInsight.created_at))
            .limit(limit)
        )
    ).scalars().all()
    return {
        "history": [
            {
                "id": str(r.id),
                "scope": r.scope,
                "generation_mode": r.generation_mode,
                "model_used": r.model_used,
                "weekly_summary": (r.payload or {}).get("weekly_summary"),
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ],
        "total": len(rows),
    }


@router.delete("/insights/{insight_id}", summary="Delete a stored analytics insight")
async def analytics_insights_delete(
    insight_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    row = (
        await db.execute(
            select(AnalyticsInsight).where(
                AnalyticsInsight.id == insight_id,
                AnalyticsInsight.user_id == current_user.id,
            )
        )
    ).scalar_one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="Insight not found.")
    await db.delete(row)
    await db.commit()
    return {"id": str(insight_id), "deleted": True}


@router.post("/reports/custom", summary="Download tailored multi-page PDF report with custom title and sections")
async def analytics_report_custom(
    payload: CustomReportRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> Response:
    ov = await get_analytics_overview(db, user=current_user, role_id=payload.role_id, range_key=payload.range_key)
    ins = await generate_cached_analytics_insights(db, user=current_user, role_id=payload.role_id, ai_consent=payload.ai_consent)
    pdf_bytes = generate_custom_analytics_pdf(ov, ins, title=payload.title, sections=payload.sections)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="TalentOrbit_Custom_Analytics.pdf"'},
    )


@router.get("/timeline", summary="Unified deduplicated learning timeline")
async def analytics_timeline(
    limit: int = Query(default=30, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    items = await get_unified_timeline(db, user=current_user, limit=limit)
    return {"timeline": items, "total": len(items)}


@router.get("/cross-module", summary="Cross-module discrepancy & correlation intelligence")
async def analytics_cross_module(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await get_cross_module_intelligence(db, user=current_user)


@router.get("/insights", summary="Cached or deterministic AnalyticsAgent insights")
async def analytics_insights(
    role_id: Optional[uuid.UUID] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await generate_cached_analytics_insights(db, user=current_user, role_id=role_id, ai_consent=False)


@router.post("/insights/generate", summary="Generate fresh AnalyticsAgent insights (consent-gated AI)")
async def analytics_insights_generate(
    payload: InsightGenerateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await generate_cached_analytics_insights(
        db,
        user=current_user,
        role_id=payload.role_id,
        ai_consent=payload.ai_consent,
        force_refresh=payload.force_refresh,
    )


@router.get("/actions", summary="Ranked Action Center recommendations with state filter")
async def analytics_actions(
    limit: int = Query(default=12, ge=1, le=40),
    state: str = Query(default="active", pattern="^(active|all|high|snoozed|completed|dismissed)$"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    items = await get_ranked_actions(db, user=current_user, limit=limit, state_filter=state)
    return {"actions": items, "total": len(items), "filter": state}


@router.patch("/actions/{action_key:path}", summary="Update action state (complete/snooze/dismiss/restore)")
async def analytics_action_update(
    action_key: str,
    payload: ActionStateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    try:
        return await update_action_state(
            db,
            user_id=current_user.id,
            action_key=action_key,
            new_state=payload.state,
            title=payload.title,
            source_module=payload.source_module,
            snooze_days=payload.snooze_days,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/compare", summary="Compare two period metrics (absolute pp vs relative %)")
async def analytics_compare(
    payload: ComparePeriodsRequest,
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return compute_period_delta(payload.previous_value, payload.current_value)


@router.post("/reports/pdf", summary="Download complete multi-page analytics PDF report")
async def analytics_report_pdf(
    payload: ReportExportRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> Response:
    ov = await get_analytics_overview(db, user=current_user, role_id=payload.role_id, range_key=payload.range_key)
    ins = await generate_cached_analytics_insights(db, user=current_user, role_id=payload.role_id, ai_consent=payload.ai_consent)
    pdf_bytes = generate_analytics_pdf(ov, ins)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="TalentOrbit_Complete_Analytics.pdf"'},
    )


@router.post("/reports/csv", summary="Download formula-safe analytics CSV report")
async def analytics_report_csv(
    payload: ReportExportRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> Response:
    ov = await get_analytics_overview(db, user=current_user, role_id=payload.role_id, range_key=payload.range_key)
    return Response(
        content=generate_analytics_csv(ov),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="TalentOrbit_Analytics.csv"'},
    )


@router.post("/reports/json", summary="Download versioned JSON analytics report")
async def analytics_report_json(
    payload: ReportExportRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> Response:
    ov = await get_analytics_overview(db, user=current_user, role_id=payload.role_id, range_key=payload.range_key)
    ins = await generate_cached_analytics_insights(db, user=current_user, role_id=payload.role_id, ai_consent=payload.ai_consent)
    return Response(
        content=generate_analytics_json(ov, ins),
        media_type="application/json",
        headers={"Content-Disposition": 'attachment; filename="TalentOrbit_Analytics.json"'},
    )
