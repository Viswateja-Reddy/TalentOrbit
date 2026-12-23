"""FastAPI router for RAG knowledge status, hybrid retrieval, grounded Q&A, and catalog browsing."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ai.rag.embeddings import EmbeddingError
from ai.rag.vector_store import QdrantStoreError
from core.config import settings
from core.database import get_db
from core.dependencies import get_current_user
from models.career_role import CareerRole, RoleSkillRequirement
from models.company import Company, CompanyRole
from models.knowledge import InterviewQuestion, LearningResource
from models.user import User
from schemas.knowledge import (
    KnowledgeIngestResponse,
    PublicCompanyItem,
    PublicInterviewQuestionItem,
    PublicResourceItem,
    PublicRoleItem,
    RAGQueryRequest,
    RAGQueryResponse,
    RAGRetrieveRequest,
    RAGRetrieveResponse,
    RAGStatusResponse,
)
from services.rag_service import rag_service

router = APIRouter(prefix="/rag", tags=["Knowledge & RAG"])


@router.get("/status", response_model=RAGStatusResponse, summary="RAG Pipeline Status")
async def get_rag_status() -> RAGStatusResponse:
    """Return honest runtime readiness status without calling Groq or downloading models."""
    return rag_service.get_status()


@router.post(
    "/retrieve",
    response_model=RAGRetrieveResponse,
    summary="Hybrid Knowledge Retrieval",
)
async def retrieve_knowledge(
    payload: RAGRetrieveRequest,
    current_user: User = Depends(get_current_user),
) -> RAGRetrieveResponse:
    """Retrieve relevant knowledge chunks using local hybrid BGE + BM25 search (no Groq tokens)."""
    try:
        return await rag_service.retrieve(payload)
    except (QdrantStoreError, EmbeddingError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post(
    "/query",
    response_model=RAGQueryResponse,
    summary="Ask Grounded Career Assistant",
)
async def query_knowledge_assistant(
    payload: RAGQueryRequest,
    current_user: User = Depends(get_current_user),
) -> RAGQueryResponse:
    """Run hybrid retrieval and generate a source-cited answer using Groq (with retrieval_only fallback)."""
    try:
        return await rag_service.answer_query(payload)
    except (QdrantStoreError, EmbeddingError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post(
    "/ingest",
    response_model=KnowledgeIngestResponse,
    summary="Knowledge Ingestion (CLI-only by default)",
)
async def ingest_knowledge_base(
    current_user: User = Depends(get_current_user),
) -> KnowledgeIngestResponse:
    """Disabled for ordinary users by default; use `python -m scripts.ingest_knowledge` CLI."""
    if not settings.RAG_ALLOW_INGEST_ENDPOINT:
        raise HTTPException(
            status_code=403,
            detail="Knowledge ingestion is restricted to CLI administration.",
        )
    raise HTTPException(
        status_code=403,
        detail="Administrative authorization is required for API-triggered ingestion.",
    )


@router.get("/companies", response_model=list[PublicCompanyItem], summary="List Catalog Companies")
async def list_companies(
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[PublicCompanyItem]:
    rows = (
        await db.execute(
            select(Company)
            .options(selectinload(Company.company_roles).selectinload(CompanyRole.role))
            .order_by(Company.name)
            .limit(limit)
            .offset(offset)
        )
    ).scalars().all()
    return [
        PublicCompanyItem(
            id=str(c.id),
            name=c.name,
            industry=c.industry,
            description=c.description,
            website=c.website,
            roles=[
                {
                    "role_id": str(cr.role_id),
                    "role_title": cr.role.title if cr.role else None,
                    "minimum_cgpa": cr.minimum_cgpa,
                    "source_url": cr.source_url,
                }
                for cr in c.company_roles
            ],
        )
        for c in rows
    ]


@router.get("/companies/{company_id}", response_model=PublicCompanyItem, summary="Get Company Details")
async def get_company_detail(
    company_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PublicCompanyItem:
    comp = (
        await db.execute(
            select(Company)
            .options(selectinload(Company.company_roles).selectinload(CompanyRole.role))
            .where(Company.id == company_id)
        )
    ).scalar_one_or_none()
    if comp is None:
        raise HTTPException(status_code=404, detail="Company not found.")
    return PublicCompanyItem(
        id=str(comp.id),
        name=comp.name,
        industry=comp.industry,
        description=comp.description,
        website=comp.website,
        roles=[
            {
                "role_id": str(cr.role_id),
                "role_title": cr.role.title if cr.role else None,
                "minimum_cgpa": cr.minimum_cgpa,
                "source_url": cr.source_url,
            }
            for cr in comp.company_roles
        ],
    )


@router.get("/roles", response_model=list[PublicRoleItem], summary="List Career Roles")
async def list_roles(
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[PublicRoleItem]:
    rows = (
        await db.execute(
            select(CareerRole)
            .options(
                selectinload(CareerRole.skill_requirements).selectinload(
                    RoleSkillRequirement.skill
                )
            )
            .order_by(CareerRole.title)
            .limit(limit)
            .offset(offset)
        )
    ).scalars().all()
    return [
        PublicRoleItem(
            id=str(r.id),
            title=r.title,
            category=r.category,
            description=r.description,
            skills=[
                {
                    "skill_name": req.skill.name if req.skill else None,
                    "required_proficiency": req.required_proficiency,
                    "importance_weight": req.importance_weight,
                    "is_mandatory": req.is_mandatory,
                }
                for req in r.skill_requirements
            ],
        )
        for r in rows
    ]


@router.get("/roles/{role_id}", response_model=PublicRoleItem, summary="Get Role Details")
async def get_role_detail(
    role_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PublicRoleItem:
    role = (
        await db.execute(
            select(CareerRole)
            .options(
                selectinload(CareerRole.skill_requirements).selectinload(
                    RoleSkillRequirement.skill
                )
            )
            .where(CareerRole.id == role_id)
        )
    ).scalar_one_or_none()
    if role is None:
        raise HTTPException(status_code=404, detail="Career role not found.")
    return PublicRoleItem(
        id=str(role.id),
        title=role.title,
        category=role.category,
        description=role.description,
        skills=[
            {
                "skill_name": req.skill.name if req.skill else None,
                "required_proficiency": req.required_proficiency,
                "importance_weight": req.importance_weight,
                "is_mandatory": req.is_mandatory,
            }
            for req in role.skill_requirements
        ],
    )


@router.get("/resources", response_model=list[PublicResourceItem], summary="List Learning Resources")
async def list_resources(
    difficulty: str | None = Query(default=None),
    resource_type: str | None = Query(default=None),
    access_type: str | None = Query(default=None),
    limit: int = Query(default=30, ge=1, le=150),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[PublicResourceItem]:
    stmt = select(LearningResource).order_by(LearningResource.title)
    if difficulty:
        stmt = stmt.where(LearningResource.difficulty == difficulty)
    if resource_type:
        stmt = stmt.where(LearningResource.resource_type == resource_type)
    if access_type:
        stmt = stmt.where(LearningResource.access_type == access_type)
    rows = (await db.execute(stmt.limit(limit).offset(offset))).scalars().all()
    return [
        PublicResourceItem(
            resource_id=r.resource_key,
            title=r.title,
            description=r.description,
            provider=r.provider,
            url=r.url,
            skill_ids=r.skill_ids,
            role_ids=r.role_ids,
            difficulty=r.difficulty,
            resource_type=r.resource_type,
            access_type=r.access_type,
            verification_status=r.verification_status,
        )
        for r in rows
    ]


@router.get(
    "/interview-questions",
    response_model=list[PublicInterviewQuestionItem],
    summary="List Public Interview Questions (No Answer Keys)",
)
async def list_interview_questions(
    category: str | None = Query(default=None),
    difficulty: str | None = Query(default=None),
    limit: int = Query(default=30, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[PublicInterviewQuestionItem]:
    """Return educational interview questions strictly WITHOUT private reference_answer fields."""
    stmt = select(InterviewQuestion).order_by(InterviewQuestion.category, InterviewQuestion.question_key)
    if category:
        stmt = stmt.where(InterviewQuestion.category == category)
    if difficulty:
        stmt = stmt.where(InterviewQuestion.difficulty == difficulty)
    rows = (await db.execute(stmt.limit(limit).offset(offset))).scalars().all()
    return [
        PublicInterviewQuestionItem(
            question_id=q.question_key,
            category=q.category,
            difficulty=q.difficulty,
            question_type=q.question_type,
            question=q.question_text,
            skill_ids=q.skill_ids,
            role_ids=q.role_ids,
        )
        for q in rows
    ]
