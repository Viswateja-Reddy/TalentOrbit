"""Authenticated FastAPI router for Phase 12.1 Career Readiness, Transitions & Reports."""

from datetime import datetime
from typing import Optional
import uuid

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from core.dependencies import get_current_active_user
from models.career_role import CareerRole
from models.company import Company
from models.user import User
from services.readiness_insight_service import build_personalized_insights
from services.readiness_report_service import (
    generate_readiness_csv,
    generate_readiness_json,
    generate_readiness_pdf,
)
from services.readiness_service import (
    analyze_career_transition,
    compare_readiness_snapshots,
    compute_user_readiness,
    explore_career_paths,
    generate_transition_advisor,
    get_readiness_history_detail,
    list_readiness_history,
)
from utils.readiness_scoring import READINESS_COMPONENT_WEIGHTS, READINESS_VERSION

router = APIRouter(prefix="/readiness", tags=["Career Readiness"])


class TransitionRequest(BaseModel):
    current_role_id: uuid.UUID
    target_role_id: uuid.UUID
    weekly_hours: float = Field(default=10.0, ge=1.0, le=60.0)


class TransitionAdvisorRequest(TransitionRequest):
    ai_consent: bool = False


class SnapshotCompareRequest(BaseModel):
    snapshot_a_id: uuid.UUID
    snapshot_b_id: uuid.UUID


class InsightsGenerateRequest(BaseModel):
    role_id: Optional[uuid.UUID] = None
    company_id: Optional[uuid.UUID] = None
    ai_consent: bool = False


@router.get("/options", summary="Roles, companies, and configured readiness weights")
async def readiness_options(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    roles = (await db.execute(select(CareerRole).order_by(CareerRole.title))).scalars().all()
    comps = (await db.execute(select(Company).order_by(Company.name))).scalars().all()
    return {
        "roles": [{"id": str(r.id), "title": r.title} for r in roles],
        "companies": [{"id": str(c.id), "name": c.name} for c in comps],
        "weights": READINESS_COMPONENT_WEIGHTS,
        "calculation_version": READINESS_VERSION,
        "default_role_id": str(current_user.target_role_id) if current_user.target_role_id else None,
    }


@router.get("/overview", summary="Current Career Readiness overview")
@router.get("/current", summary="Current Career Readiness")
async def readiness_overview(
    role_id: Optional[uuid.UUID] = Query(default=None),
    company_id: Optional[uuid.UUID] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await compute_user_readiness(db, user=current_user, role_id=role_id, company_id=company_id, persist_history=False)


@router.post("/calculate", summary="Calculate and persist a readiness snapshot if changed")
async def readiness_calculate(
    role_id: Optional[uuid.UUID] = Query(default=None),
    company_id: Optional[uuid.UUID] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await compute_user_readiness(db, user=current_user, role_id=role_id, company_id=company_id, persist_history=True)


@router.get("/history", summary="Immutable historical readiness snapshots with flexible filters")
async def readiness_history(
    role_id: Optional[uuid.UUID] = Query(default=None),
    company_id: Optional[uuid.UUID] = Query(default=None),
    company_scope: Optional[str] = Query(default=None, pattern="^(all|general|specific)$"),
    date_from: Optional[datetime] = Query(default=None),
    date_to: Optional[datetime] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    items = await list_readiness_history(
        db,
        user_id=current_user.id,
        role_id=role_id,
        company_id=company_id,
        company_scope=company_scope,
        date_from=date_from,
        date_to=date_to,
        limit=limit,
    )
    return {"history": items, "total": len(items)}


@router.get("/history/{snapshot_id}", summary="Get a single readiness snapshot detail")
async def readiness_history_detail(
    snapshot_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await get_readiness_history_detail(db, user_id=current_user.id, snapshot_id=snapshot_id)


@router.post("/history/compare", summary="Compare two historical readiness snapshots")
async def readiness_history_compare(
    payload: SnapshotCompareRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await compare_readiness_snapshots(
        db,
        user_id=current_user.id,
        snapshot_a_id=payload.snapshot_a_id,
        snapshot_b_id=payload.snapshot_b_id,
    )


@router.get("/career-paths", summary="Comparable readiness summaries for all 15 career roles")
async def readiness_career_paths(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    paths = await explore_career_paths(db, user=current_user)
    return {"career_paths": paths, "total": len(paths)}


@router.post("/career-paths/transition", summary="Rich skill overlap, complexity, effort & learning sequence between two roles")
async def readiness_transition(
    payload: TransitionRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await analyze_career_transition(
        db,
        user=current_user,
        current_role_id=payload.current_role_id,
        target_role_id=payload.target_role_id,
        weekly_hours=payload.weekly_hours,
    )


@router.post("/career-paths/transition/advisor", summary="Consent-gated AI Transition Advisor with deterministic fallback")
async def readiness_transition_advisor(
    payload: TransitionAdvisorRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await generate_transition_advisor(
        db,
        user=current_user,
        current_role_id=payload.current_role_id,
        target_role_id=payload.target_role_id,
        weekly_hours=payload.weekly_hours,
        ai_consent=payload.ai_consent,
    )


@router.get("/insights", summary="Personalized readiness insights, weaknesses, action plans & recommendations")
async def readiness_insights(
    role_id: Optional[uuid.UUID] = Query(default=None),
    company_id: Optional[uuid.UUID] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await build_personalized_insights(db, user=current_user, role_id=role_id, company_id=company_id, ai_consent=False)


@router.post("/insights/generate", summary="Generate consent-gated AI executive summary & insights")
async def readiness_insights_generate(
    payload: InsightsGenerateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await build_personalized_insights(
        db,
        user=current_user,
        role_id=payload.role_id,
        company_id=payload.company_id,
        ai_consent=payload.ai_consent,
    )


@router.get("/report/data", summary="Structured JSON readiness report payload")
async def readiness_report_data(
    role_id: Optional[uuid.UUID] = Query(default=None),
    company_id: Optional[uuid.UUID] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await build_personalized_insights(db, user=current_user, role_id=role_id, company_id=company_id, ai_consent=False)


@router.get("/report/export", summary="Download personalized career readiness report as PDF, CSV, or JSON")
async def readiness_report_export(
    fmt: str = Query(default="pdf", alias="format", pattern="^(pdf|csv|json)$"),
    role_id: Optional[uuid.UUID] = Query(default=None),
    company_id: Optional[uuid.UUID] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> Response:
    report = await build_personalized_insights(db, user=current_user, role_id=role_id, company_id=company_id, ai_consent=False)
    safe_role = "".join(c if c.isalnum() or c in "-_" else "_" for c in (report.get("role_title") or "role")).strip("_") or "role"
    if fmt == "pdf":
        pdf_bytes = generate_readiness_pdf(report)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="TalentOrbit_Readiness_{safe_role}.pdf"'},
        )
    if fmt == "csv":
        content = generate_readiness_csv(report)
        return Response(
            content=content,
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="TalentOrbit_Readiness_{safe_role}.csv"'},
        )
    content = generate_readiness_json(report)
    return Response(
        content=content,
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="TalentOrbit_Readiness_{safe_role}.json"'},
    )
