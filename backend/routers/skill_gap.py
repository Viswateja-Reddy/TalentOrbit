"""Authenticated FastAPI router for Multi-Agent Skill Gap Analysis."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from ai.agents.profile_agent import ProfileAgent
from core.database import get_db
from core.dependencies import get_current_active_user
from models.user import User
from schemas.skill_gap import (
    ProfileSnapshot,
    SkillGapAnalysisResponse,
    SkillGapAnalyzeRequest,
    SkillGapHistoryItem,
    SkillGapOptionsResponse,
)
from services.skill_gap_service import (
    _load_user_inputs,
    delete_analysis,
    get_latest_analysis,
    get_options,
    get_owned_analysis,
    list_history,
    retry_recommendations,
    run_and_persist_analysis,
)

router = APIRouter(prefix="/skill-gap", tags=["Skill Gap Analysis"])


@router.get("/options", response_model=SkillGapOptionsResponse, summary="Available roles and companies")
async def skill_gap_options(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> SkillGapOptionsResponse:
    return await get_options(db)


@router.get("/profile-summary", response_model=ProfileSnapshot, summary="Analysis-ready user profile summary")
async def skill_gap_profile_summary(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> ProfileSnapshot:
    user_skills, resume_skills = await _load_user_inputs(db, current_user)
    res = await ProfileAgent().run(
        {
            "user": current_user,
            "user_skills": user_skills,
            "latest_resume_skills": resume_skills,
        }
    )
    return res.data


@router.post(
    "/analyze",
    response_model=SkillGapAnalysisResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Run multi-agent skill gap analysis",
)
async def analyze_skill_gap(
    payload: SkillGapAnalyzeRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> SkillGapAnalysisResponse:
    return await run_and_persist_analysis(db, user=current_user, payload=payload)


@router.get("/history", response_model=list[SkillGapHistoryItem], summary="List owned analysis history")
async def skill_gap_history(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> list[SkillGapHistoryItem]:
    return await list_history(db, user=current_user, limit=limit, offset=offset)


@router.get("/latest", response_model=SkillGapAnalysisResponse | None, summary="Get latest owned analysis")
async def skill_gap_latest(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> SkillGapAnalysisResponse | None:
    return await get_latest_analysis(db, user=current_user)


@router.get("/{analysis_id}", response_model=SkillGapAnalysisResponse, summary="Get owned analysis snapshot")
async def skill_gap_detail(
    analysis_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> SkillGapAnalysisResponse:
    return await get_owned_analysis(db, user=current_user, analysis_id=analysis_id)


@router.post(
    "/{analysis_id}/recommendations",
    response_model=SkillGapAnalysisResponse,
    summary="Generate or retry AI recommendations for an owned analysis",
)
async def skill_gap_retry_recommendations(
    analysis_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> SkillGapAnalysisResponse:
    return await retry_recommendations(db, user=current_user, analysis_id=analysis_id)


@router.delete(
    "/{analysis_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete an owned analysis",
)
async def skill_gap_delete(
    analysis_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> Response:
    await delete_analysis(db, user=current_user, analysis_id=analysis_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
