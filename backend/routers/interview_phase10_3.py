"""Phase 10.3 FastAPI router: full analytics, weaknesses, simulations, revisions, bookmarks, plans.

Registered BEFORE ``routers.interviews`` so static paths never collide with ``/{interview_id}``.
"""

from typing import Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from core.dependencies import get_current_active_user
from models.career_role import CareerRole
from models.company import Company, CompanyRole
from models.user import User
from services.interview_analytics_service import get_full_interview_analytics
from services.interview_bookmark_service import (
    add_bookmark_to_collection,
    create_bookmark,
    create_collection,
    delete_bookmark,
    delete_collection,
    list_bookmarks,
    list_collections,
    update_bookmark,
)
from services.interview_improvement_service import (
    generate_improvement_plan,
    list_improvement_plans,
    toggle_improvement_activity,
)
from services.interview_revision_service import (
    create_answer_revision,
    list_answer_revisions,
)
from services.interview_simulation_service import (
    abandon_simulation,
    create_simulation,
    get_round_templates,
    list_simulations,
    start_simulation_round,
    sync_and_get_simulation,
)
from services.interview_weakness_service import analyze_interview_weaknesses

router = APIRouter(prefix="/interviews", tags=["AI Mock Interviews — Phase 10.3"])


# --- Request schemas ---

class RoundConfigIn(BaseModel):
    round_type: str = Field(default="technical_fundamentals", max_length=50)
    title: Optional[str] = Field(default=None, max_length=255)
    difficulty: Optional[str] = Field(default=None, max_length=30)
    duration_minutes: int = Field(default=15, ge=5, le=60)
    question_count: int = Field(default=4, ge=1, le=10)


class CreateSimulationRequest(BaseModel):
    title: Optional[str] = Field(default=None, max_length=255)
    role_id: Optional[uuid.UUID] = None
    company_id: Optional[uuid.UUID] = None
    resume_id: Optional[uuid.UUID] = None
    difficulty: str = Field(default="mixed", max_length=30)
    feedback_mode: str = Field(default="simulation", max_length=30)
    ai_enabled: bool = False
    ai_consent: bool = False
    rounds: list[RoundConfigIn] = Field(min_length=1, max_length=6)


class CreateRevisionRequest(BaseModel):
    revised_answer: str = Field(min_length=1, max_length=8000)
    ai_enabled: bool = False
    ai_consent: bool = False


class CreateBookmarkRequest(BaseModel):
    response_id: Optional[uuid.UUID] = None
    question_bank_id: Optional[str] = Field(default=None, max_length=120)
    question_text: Optional[str] = Field(default=None, max_length=4000)
    question_category: Optional[str] = Field(default=None, max_length=80)
    rubric_type: str = Field(default="technical", max_length=40)
    skill_names: list[str] = Field(default_factory=list, max_length=20)
    difficulty: str = Field(default="medium", max_length=30)
    is_difficult: bool = False
    note: Optional[str] = Field(default=None, max_length=4000)


class UpdateBookmarkRequest(BaseModel):
    note: Optional[str] = Field(default=None, max_length=4000)
    is_difficult: Optional[bool] = None
    saved_improved_answer: Optional[str] = Field(default=None, max_length=8000)
    mastery_status: Optional[str] = Field(default=None, max_length=30)


class CreateCollectionRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: Optional[str] = Field(default=None, max_length=500)


class AddCollectionItemRequest(BaseModel):
    bookmark_id: uuid.UUID


class CreateImprovementPlanRequest(BaseModel):
    interview_id: Optional[uuid.UUID] = None
    duration_days: int = Field(default=7)
    daily_minutes: int = Field(default=60, ge=20, le=240)


class ToggleActivityRequest(BaseModel):
    is_completed: bool


# --- Analytics & Weaknesses ---

@router.get("/analytics/full", summary="Full 6-tab filtered interview analytics aggregation")
async def full_analytics(
    days: Optional[int] = Query(default=None, ge=1, le=3650),
    start_date: Optional[str] = Query(default=None, max_length=30),
    end_date: Optional[str] = Query(default=None, max_length=30),
    interview_type: Optional[str] = Query(default=None, max_length=40),
    role_id: Optional[uuid.UUID] = Query(default=None),
    company_id: Optional[uuid.UUID] = Query(default=None),
    difficulty: Optional[str] = Query(default=None, max_length=30),
    skill: Optional[str] = Query(default=None, max_length=120),
    feedback_mode: Optional[str] = Query(default=None, max_length=30),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await get_full_interview_analytics(
        db,
        user_id=current_user.id,
        days=days,
        start_date=start_date,
        end_date=end_date,
        interview_type=interview_type,
        role_id=role_id,
        company_id=company_id,
        difficulty=difficulty,
        skill=skill,
        feedback_mode=feedback_mode,
    )


@router.get("/weaknesses", summary="Cross-interview weakness detection and prioritization")
async def interview_weaknesses(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await analyze_interview_weaknesses(db, user_id=current_user.id)


# --- Company context ---

@router.get("/companies/{company_id}/context", summary="Verified company preparation context (no invented criteria)")
async def company_interview_context(
    company_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    comp = (await db.execute(select(Company).where(Company.id == company_id))).scalar_one_or_none()
    if comp is None:
        raise HTTPException(status_code=404, detail="Company not found.")
    cr_rows = (
        await db.execute(
            select(CareerRole)
            .join(CompanyRole, CompanyRole.role_id == CareerRole.id)
            .where(CompanyRole.company_id == company_id)
        )
    ).scalars().all()
    return {
        "company_id": str(comp.id),
        "company_name": comp.name,
        "industry": getattr(comp, "industry", None),
        "description": getattr(comp, "description", None),
        "verified_roles": [{"id": str(r.id), "title": r.title} for r in cr_rows],
        "has_verified_role_mapping": len(cr_rows) > 0,
        "disclaimer": (
            "Practice questions are AI/curated simulations — NOT actual or leaked company questions. "
            "Hiring criteria and rounds are shown only when verified in TalentOrbit datasets."
        ),
    }


# --- Multi-round Full Recruitment Simulations ---

@router.get("/simulations/templates", summary="Available recruitment simulation round templates")
async def simulation_templates(
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return {"templates": get_round_templates()}


@router.get("/simulations", summary="List user's multi-round recruitment simulations")
async def get_simulations(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return {"simulations": await list_simulations(db, user_id=current_user.id)}


@router.post("/simulations", status_code=status.HTTP_201_CREATED, summary="Create a multi-round simulation")
async def post_simulation(
    payload: CreateSimulationRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await create_simulation(
        db,
        user=current_user,
        title=payload.title,
        role_id=payload.role_id,
        company_id=payload.company_id,
        resume_id=payload.resume_id,
        difficulty=payload.difficulty,
        feedback_mode=payload.feedback_mode,
        ai_enabled=payload.ai_enabled,
        ai_consent=payload.ai_consent,
        round_configs=[r.model_dump() for r in payload.rounds],
    )


@router.get("/simulations/{simulation_id}", summary="Get simulation status synced from rounds")
async def get_simulation(
    simulation_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await sync_and_get_simulation(db, user=current_user, simulation_id=simulation_id)


@router.post("/simulations/{simulation_id}/rounds/{round_id}/start", summary="Start a simulation round")
async def start_round(
    simulation_id: uuid.UUID,
    round_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await start_simulation_round(
        db, user=current_user, simulation_id=simulation_id, round_id=round_id
    )


@router.post("/simulations/{simulation_id}/abandon", summary="Abandon a multi-round simulation")
async def post_abandon_simulation(
    simulation_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await abandon_simulation(db, user=current_user, simulation_id=simulation_id)


# --- Answer Revisions ("Improve My Answer") ---

@router.post("/responses/{response_id}/revisions", status_code=status.HTTP_201_CREATED, summary="Submit an improved answer revision")
async def post_answer_revision(
    response_id: uuid.UUID,
    payload: CreateRevisionRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await create_answer_revision(
        db,
        user=current_user,
        response_id=response_id,
        revised_answer=payload.revised_answer,
        ai_enabled=payload.ai_enabled,
        ai_consent=payload.ai_consent,
    )


@router.get("/responses/{response_id}/revisions", summary="List revision history for an interview answer")
async def get_answer_revisions(
    response_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await list_answer_revisions(db, user=current_user, response_id=response_id)


# --- Bookmarks & Revision Collections ---

@router.get("/bookmarks", summary="List saved interview questions")
async def get_bookmarks(
    search: Optional[str] = Query(default=None, max_length=120),
    difficulty: Optional[str] = Query(default=None, max_length=30),
    is_difficult: Optional[bool] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return {
        "bookmarks": await list_bookmarks(
            db, user_id=current_user.id, search=search, difficulty=difficulty, is_difficult=is_difficult
        )
    }


@router.post("/bookmarks", status_code=status.HTTP_201_CREATED, summary="Bookmark an interview question")
async def post_bookmark(
    payload: CreateBookmarkRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await create_bookmark(
        db,
        user=current_user,
        response_id=payload.response_id,
        question_bank_id=payload.question_bank_id,
        question_text=payload.question_text,
        question_category=payload.question_category,
        rubric_type=payload.rubric_type,
        skill_names=payload.skill_names,
        difficulty=payload.difficulty,
        is_difficult=payload.is_difficult,
        note=payload.note,
    )


@router.patch("/bookmarks/{bookmark_id}", summary="Update bookmark note, difficulty, or mastery status")
async def patch_bookmark(
    bookmark_id: uuid.UUID,
    payload: UpdateBookmarkRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await update_bookmark(
        db,
        user_id=current_user.id,
        bookmark_id=bookmark_id,
        note=payload.note,
        is_difficult=payload.is_difficult,
        saved_improved_answer=payload.saved_improved_answer,
        mastery_status=payload.mastery_status,
    )


@router.delete("/bookmarks/{bookmark_id}", summary="Remove a bookmarked question")
async def remove_bookmark(
    bookmark_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await delete_bookmark(db, user_id=current_user.id, bookmark_id=bookmark_id)


@router.get("/collections", summary="List user's custom revision collections")
async def get_collections(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return {"collections": await list_collections(db, user_id=current_user.id)}


@router.post("/collections", status_code=status.HTTP_201_CREATED, summary="Create a revision collection")
async def post_collection(
    payload: CreateCollectionRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await create_collection(db, user_id=current_user.id, name=payload.name, description=payload.description)


@router.post("/collections/{collection_id}/items", summary="Add a bookmark to a collection")
async def post_collection_item(
    collection_id: uuid.UUID,
    payload: AddCollectionItemRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await add_bookmark_to_collection(
        db, user_id=current_user.id, collection_id=collection_id, bookmark_id=payload.bookmark_id
    )


@router.delete("/collections/{collection_id}", summary="Delete a revision collection")
async def remove_collection(
    collection_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await delete_collection(db, user_id=current_user.id, collection_id=collection_id)


# --- Personalized Improvement Plans ---

@router.get("/improvement-plans", summary="List user's interview improvement plans")
async def get_improvement_plans(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return {"plans": await list_improvement_plans(db, user_id=current_user.id)}


@router.post("/improvement-plans", status_code=status.HTTP_201_CREATED, summary="Generate a 3/7/14/30-day improvement plan")
async def post_improvement_plan(
    payload: CreateImprovementPlanRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await generate_improvement_plan(
        db,
        user=current_user,
        interview_id=payload.interview_id,
        duration_days=payload.duration_days,
        daily_minutes=payload.daily_minutes,
    )


@router.patch("/improvement-plans/activities/{activity_id}", summary="Mark improvement activity complete/incomplete")
async def patch_improvement_activity(
    activity_id: uuid.UUID,
    payload: ToggleActivityRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    return await toggle_improvement_activity(
        db, user_id=current_user.id, activity_id=activity_id, is_completed=payload.is_completed
    )
