"""Authenticated FastAPI router for Phase 10 AI Mock Interview System."""

from typing import Optional
import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from core.dependencies import get_current_active_user
from models.user import User
from schemas.interview import (
    CompareInterviewsRequest,
    InterviewConfigRequest,
    InterviewHistoryResponse,
    InterviewPreviewResponse,
    InterviewReportResponse,
    InterviewSessionResponse,
    SaveDraftRequest,
    SubmitAnswerRequest,
    SubmitAnswerResponse,
)
from services.interview_service import (
    abandon_interview,
    compare_interviews,
    delete_interview,
    finish_interview,
    generate_interview,
    get_analytics,
    get_availability,
    get_context_assessments,
    get_context_resumes,
    get_history,
    get_options,
    get_overview,
    get_report,
    get_session,
    get_transcript,
    pause_interview,
    preview_interview,
    resume_interview,
    retry_pending_evaluations,
    save_draft,
    skip_turn,
    start_interview,
    submit_answer,
)

router = APIRouter(prefix="/interviews", tags=["AI Mock Interviews"])


# --- Static routes registered BEFORE dynamic /{interview_id} routes ---

@router.get("/context/resumes", summary="User's uploaded/analyzed resumes for interview context")
async def interview_context_resumes(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await get_context_resumes(db, user=current_user)


@router.get("/context/assessments", summary="User's completed practice tests for interview context")
async def interview_context_assessments(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await get_context_assessments(db, user=current_user)


@router.get("/options", summary="Available interview modes, roles, companies, and skills")
async def interview_options(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await get_options(db)


@router.get("/overview", summary="Mock interviews home metrics, active and recent sessions")
async def interview_overview(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await get_overview(db, user_id=current_user.id)


@router.get("/history", response_model=InterviewHistoryResponse, summary="Paginated interview history")
async def interview_history(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    search: Optional[str] = Query(default=None, max_length=100),
    interview_type: Optional[str] = Query(default=None, max_length=40),
    difficulty: Optional[str] = Query(default=None, max_length=30),
    status_filter: Optional[str] = Query(default=None, alias="status", max_length=30),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> InterviewHistoryResponse:
    return await get_history(
        db,
        user_id=current_user.id,
        page=page,
        page_size=page_size,
        search=search,
        interview_type=interview_type,
        difficulty=difficulty,
        status_filter=status_filter,
    )


@router.get("/analytics", summary="Real persisted mock interview performance analytics")
async def interview_analytics(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await get_analytics(db, user_id=current_user.id)


@router.post("/availability", summary="Real-time matching interview question availability")
async def interview_availability(
    payload: InterviewConfigRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await get_availability(db, user=current_user, cfg=payload)


@router.post("/preview", response_model=InterviewPreviewResponse, summary="Preview interview inventory and setup")
async def interview_preview(
    payload: InterviewConfigRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> InterviewPreviewResponse:
    return await preview_interview(db, user=current_user, cfg=payload)


@router.post(
    "/generate",
    response_model=InterviewSessionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Generate a new mock interview session",
)
async def interview_generate(
    payload: InterviewConfigRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> InterviewSessionResponse:
    return await generate_interview(db, user=current_user, cfg=payload)


@router.post("/compare", summary="Compare two completed mock interviews")
async def interview_compare(
    payload: CompareInterviewsRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await compare_interviews(
        db, user=current_user, id_a=payload.interview_id_a, id_b=payload.interview_id_b
    )


# --- Dynamic /{interview_id} routes ---

@router.get("/{interview_id}", response_model=InterviewSessionResponse, summary="Get interview session")
async def interview_get(
    interview_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> InterviewSessionResponse:
    return await get_session(db, user=current_user, interview_id=interview_id)


@router.get("/{interview_id}/session", response_model=InterviewSessionResponse, summary="Get active interview session")
async def interview_session(
    interview_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> InterviewSessionResponse:
    return await get_session(db, user=current_user, interview_id=interview_id)


@router.post("/{interview_id}/start", response_model=InterviewSessionResponse, summary="Start interview timer")
async def interview_start(
    interview_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> InterviewSessionResponse:
    return await start_interview(db, user=current_user, interview_id=interview_id)


@router.put("/{interview_id}/turns/{turn_id}/draft", summary="Autosave draft response")
async def interview_save_draft(
    interview_id: uuid.UUID,
    turn_id: uuid.UUID,
    payload: SaveDraftRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await save_draft(
        db,
        user=current_user,
        interview_id=interview_id,
        turn_id=turn_id,
        draft_answer=payload.draft_answer,
        input_mode=payload.input_mode,
    )


@router.post(
    "/{interview_id}/turns/{turn_id}/answer",
    response_model=SubmitAnswerResponse,
    summary="Submit answer, evaluate with rubric if AI enabled, and generate optional follow-up",
)
async def interview_submit_answer(
    interview_id: uuid.UUID,
    turn_id: uuid.UUID,
    payload: SubmitAnswerRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> SubmitAnswerResponse:
    return await submit_answer(
        db,
        user=current_user,
        interview_id=interview_id,
        turn_id=turn_id,
        answer_text=payload.answer_text,
        input_mode=payload.input_mode,
    )


@router.post("/{interview_id}/turns/{turn_id}/skip", summary="Skip an interview question")
async def interview_skip_turn(
    interview_id: uuid.UUID,
    turn_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await skip_turn(db, user=current_user, interview_id=interview_id, turn_id=turn_id)


@router.post("/{interview_id}/pause", response_model=InterviewSessionResponse, summary="Pause practice mode interview")
async def interview_pause(
    interview_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> InterviewSessionResponse:
    return await pause_interview(db, user=current_user, interview_id=interview_id)


@router.post("/{interview_id}/resume", response_model=InterviewSessionResponse, summary="Resume paused interview")
async def interview_resume(
    interview_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> InterviewSessionResponse:
    return await resume_interview(db, user=current_user, interview_id=interview_id)


@router.post("/{interview_id}/finish", response_model=InterviewReportResponse, summary="Finish interview and build report")
async def interview_finish(
    interview_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> InterviewReportResponse:
    return await finish_interview(db, user=current_user, interview_id=interview_id)


@router.post("/{interview_id}/abandon", summary="Abandon active interview")
async def interview_abandon(
    interview_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await abandon_interview(db, user=current_user, interview_id=interview_id)


@router.get("/{interview_id}/report", response_model=InterviewReportResponse, summary="Get finalized interview report")
async def interview_report(
    interview_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> InterviewReportResponse:
    return await get_report(db, user=current_user, interview_id=interview_id)


@router.get("/{interview_id}/transcript", summary="Get private interview transcript")
async def interview_transcript(
    interview_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await get_transcript(db, user=current_user, interview_id=interview_id)


@router.post("/{interview_id}/retry-evaluation", summary="Retry pending/unavailable AI evaluations")
async def interview_retry_evaluation(
    interview_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await retry_pending_evaluations(db, user=current_user, interview_id=interview_id)


@router.delete("/{interview_id}", summary="Delete an owned mock interview session")
async def interview_delete(
    interview_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await delete_interview(db, user=current_user, interview_id=interview_id)
