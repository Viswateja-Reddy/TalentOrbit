"""Authenticated FastAPI router for Phase 9 Practice Tests & Assessment Engine."""

from datetime import datetime
from typing import Optional
import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from core.dependencies import get_current_active_user
from models.user import User
from schemas.assessment import (
    AssessmentConfigRequest,
    AssessmentHistoryResponse,
    AssessmentPreviewResponse,
    AssessmentReportQuestionRequest,
    AssessmentResultResponse,
    AssessmentReviewPayload,
    AssessmentSessionResponse,
    SaveResponseRequest,
    SaveResponseResult,
    ToggleReviewRequest,
)
from services.assessment_analytics_service import (
    get_analytics,
    get_history,
    get_overview,
    get_recommendations,
)
from services.assessment_evidence_service import get_skill_evidence_summary
from services.assessment_inventory_service import compute_inventory_availability
from services.assessment_service import (
    abandon_assessment,
    generate_assessment,
    get_options,
    get_results,
    get_review,
    get_session,
    preview_assessment,
    report_question,
    retry_incorrect,
    save_response,
    start_assessment,
    submit_assessment,
    toggle_review,
)

router = APIRouter(prefix="/assessments", tags=["Practice Tests & Assessments"])


# --- Static routes registered BEFORE dynamic /{assessment_id} routes ---

@router.get("/options", summary="Available assessment modes, skills, topics, roles, and companies")
async def assessment_options(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await get_options(db)


@router.get("/overview", summary="Assessment home summary metrics and active tests")
async def assessment_overview(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await get_overview(db, user_id=current_user.id)


@router.get("/recommendations", summary="Personalized practice recommendations")
async def assessment_recommendations(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return {"recommendations": await get_recommendations(db, user_id=current_user.id)}


@router.post("/preview", response_model=AssessmentPreviewResponse, summary="Preview assessment inventory and policy")
async def assessment_preview(
    payload: AssessmentConfigRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> AssessmentPreviewResponse:
    return await preview_assessment(db, user=current_user, cfg=payload)


@router.post("/availability", summary="Real-time matching question inventory counts")
async def assessment_availability(
    payload: AssessmentConfigRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    from models.practice_test import PracticeTest, PracticeTestQuestion
    from sqlalchemy import select
    from services.assessment_service import _resolve_context

    ctx = await _resolve_context(db, user=current_user, cfg=payload)
    seen_stmt = (
        select(PracticeTestQuestion.question_bank_id)
        .join(PracticeTest, PracticeTestQuestion.practice_test_id == PracticeTest.id)
        .where(
            PracticeTest.user_id == current_user.id,
            PracticeTestQuestion.question_bank_id.is_not(None),
        )
    )
    seen_ids = {r[0] for r in (await db.execute(seen_stmt)).all()}
    return compute_inventory_availability(
        skills=ctx["skills"],
        topics=ctx["topics"],
        role_title=ctx["target_role"],
        difficulty=payload.difficulty,
        requested_count=payload.question_count,
        seen_ids=seen_ids,
    )


@router.post(
    "/generate",
    response_model=AssessmentSessionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Generate a new assessment attempt (no answer keys exposed)",
)
async def assessment_generate(
    payload: AssessmentConfigRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> AssessmentSessionResponse:
    return await generate_assessment(db, user=current_user, cfg=payload)


@router.get("/history", response_model=AssessmentHistoryResponse, summary="Paginated assessment history")
async def assessment_history(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    search: Optional[str] = Query(default=None, max_length=100),
    mode: Optional[str] = Query(default=None, max_length=40),
    difficulty: Optional[str] = Query(default=None, max_length=30),
    status_filter: Optional[str] = Query(default=None, alias="status", max_length=30),
    skill: Optional[str] = Query(default=None, max_length=150),
    date_from: Optional[datetime] = Query(default=None),
    date_to: Optional[datetime] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> AssessmentHistoryResponse:
    return await get_history(
        db,
        user_id=current_user.id,
        page=page,
        page_size=page_size,
        search=search,
        mode=mode,
        difficulty=difficulty,
        status_filter=status_filter,
        skill=skill,
        date_from=date_from,
        date_to=date_to,
    )


@router.get("/analytics", summary="Real persisted assessment performance analytics")
async def assessment_analytics(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await get_analytics(db, user_id=current_user.id)


@router.get("/skills/{skill_id}/evidence", summary="Assessment evidence summary for a skill")
async def skill_assessment_evidence(
    skill_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await get_skill_evidence_summary(db, user_id=current_user.id, skill_id=skill_id)


@router.get("/", response_model=AssessmentHistoryResponse, summary="List user assessments")
async def assessment_list(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> AssessmentHistoryResponse:
    return await get_history(db, user_id=current_user.id, page=page, page_size=page_size)


# --- Dynamic /{assessment_id} routes ---

@router.get("/{assessment_id}", response_model=AssessmentSessionResponse, summary="Get assessment session")
async def assessment_get(
    assessment_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> AssessmentSessionResponse:
    return await get_session(db, user=current_user, assessment_id=assessment_id)


@router.get("/{assessment_id}/session", response_model=AssessmentSessionResponse, summary="Get active exam session")
async def assessment_session(
    assessment_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> AssessmentSessionResponse:
    return await get_session(db, user=current_user, assessment_id=assessment_id)


@router.post("/{assessment_id}/start", response_model=AssessmentSessionResponse, summary="Start timer and enter assessment")
async def assessment_start(
    assessment_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> AssessmentSessionResponse:
    return await start_assessment(db, user=current_user, assessment_id=assessment_id)


@router.put(
    "/{assessment_id}/responses/{question_id}",
    response_model=SaveResponseResult,
    summary="Save or clear an answer response",
)
async def assessment_save_response(
    assessment_id: uuid.UUID,
    question_id: uuid.UUID,
    payload: SaveResponseRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> SaveResponseResult:
    return await save_response(
        db,
        user=current_user,
        assessment_id=assessment_id,
        question_id=question_id,
        selected_option_id=payload.selected_option_id,
        clear=payload.clear,
    )


@router.patch("/{assessment_id}/review/{question_id}", summary="Toggle mark-for-review flag")
async def assessment_toggle_review(
    assessment_id: uuid.UUID,
    question_id: uuid.UUID,
    payload: ToggleReviewRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await toggle_review(
        db,
        user=current_user,
        assessment_id=assessment_id,
        question_id=question_id,
        marked=payload.marked_for_review,
    )


@router.post("/{assessment_id}/submit", response_model=AssessmentResultResponse, summary="Submit and score assessment (idempotent)")
async def assessment_submit(
    assessment_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> AssessmentResultResponse:
    return await submit_assessment(db, user=current_user, assessment_id=assessment_id)


@router.post("/{assessment_id}/abandon", summary="Abandon an active assessment")
async def assessment_abandon(
    assessment_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await abandon_assessment(db, user=current_user, assessment_id=assessment_id)


@router.get("/{assessment_id}/results", response_model=AssessmentResultResponse, summary="Get finalized assessment results")
async def assessment_results(
    assessment_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> AssessmentResultResponse:
    return await get_results(db, user=current_user, assessment_id=assessment_id)


@router.get("/{assessment_id}/review", response_model=AssessmentReviewPayload, summary="Get post-submission answer review and explanations")
async def assessment_review(
    assessment_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> AssessmentReviewPayload:
    return await get_review(db, user=current_user, assessment_id=assessment_id)


@router.post(
    "/{assessment_id}/retry-incorrect",
    response_model=AssessmentSessionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a revision assessment from missed/unanswered questions",
)
async def assessment_retry_incorrect(
    assessment_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> AssessmentSessionResponse:
    return await retry_incorrect(db, user=current_user, assessment_id=assessment_id)


@router.post("/{assessment_id}/questions/{question_id}/report", summary="Report an issue with a question")
async def assessment_report_question(
    assessment_id: uuid.UUID,
    question_id: uuid.UUID,
    payload: AssessmentReportQuestionRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await report_question(
        db,
        user=current_user,
        assessment_id=assessment_id,
        question_id=question_id,
        payload=payload,
    )
