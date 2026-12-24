"""Skill Gap Analysis orchestration, persistence, RAG resource lookup, and history service."""

import hashlib
import json
import logging
import uuid

from fastapi import HTTPException
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ai.agents.agent_orchestrator import orchestrator
from ai.agents.recommendation_agent import RecommendationAgent
from core.config import settings
from models.career_role import CareerRole, RoleSkillRequirement
from models.company import Company, CompanyRole
from models.knowledge import LearningResource
from models.resume import Resume
from models.skill import UserSkill
from models.skill_gap import SkillGapAnalysis
from models.user import User
from schemas.company_requirements import CompanyRequirementSnapshot
from schemas.eligibility import EligibilityEvaluation
from schemas.skill_gap import (
    SkillEvaluationItem,
    SkillGapAnalysisResponse,
    SkillGapAnalyzeRequest,
    SkillGapHistoryItem,
    SkillGapOptionsResponse,
    SkillGapSummaryCounts,
    SkillRecommendationItem,
)

logger = logging.getLogger("talentorbit.skill_gap")


def _compute_input_fingerprint(user_skills: list[UserSkill], role_id: uuid.UUID, company_id: uuid.UUID | None) -> str:
    items = sorted(
        (str(us.skill_id), round(float(us.proficiency_level), 4) if us.proficiency_level is not None else None)
        for us in user_skills
    )
    payload = json.dumps({"role": str(role_id), "company": str(company_id) if company_id else None, "skills": items})
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:24]


async def get_options(db: AsyncSession) -> SkillGapOptionsResponse:
    roles = (await db.execute(select(CareerRole).order_by(CareerRole.title))).scalars().all()
    companies = (await db.execute(select(Company).order_by(Company.name))).scalars().all()
    links = (await db.execute(select(CompanyRole))).scalars().all()

    return SkillGapOptionsResponse(
        roles=[
            {"id": str(r.id), "title": r.title, "category": r.category}
            for r in roles
        ],
        companies=[
            {"id": str(c.id), "name": c.name, "industry": c.industry, "website": c.website}
            for c in companies
        ],
        company_role_links=[
            {
                "company_id": str(l.company_id),
                "role_id": str(l.role_id),
                "minimum_cgpa": l.minimum_cgpa,
            }
            for l in links
        ],
        web_agent_enabled=settings.WEB_AGENT_ENABLED,
        ai_recommendations_enabled=settings.SKILL_GAP_AI_ENABLED and settings.has_groq_api_key,
        tavily_configured=settings.has_tavily_api_key,
    )


async def _fetch_supporting_sources(
    db: AsyncSession,
    role_title: str,
    priority_names: list[str],
) -> list[dict]:
    """Gather concise, verified/catalog learning resource references strictly from SQL (no N+1)."""
    rows = (
        await db.execute(
            select(LearningResource)
            .order_by(LearningResource.title)
            .limit(150)
        )
    ).scalars().all()

    wanted_tokens = {n.lower().replace(".js", "") for n in priority_names[:6]}
    matched: list[dict] = []
    seen_urls: set[str] = set()
    for r in rows:
        hay = f"{r.title} {r.description} {' '.join(r.skill_ids or [])}".lower()
        if any(tok in hay for tok in wanted_tokens):
            if r.url in seen_urls:
                continue
            seen_urls.add(r.url)
            matched.append(
                {
                    "source_ref": f"S{len(matched) + 1}",
                    "source_type": "learning_resource",
                    "title": r.title,
                    "provider": r.provider,
                    "snippet": r.description,
                    "source_url": r.url,
                    "verification_status": r.verification_status,
                    "access_type": r.access_type,
                }
            )
            if len(matched) >= 6:
                break
    return matched


async def _load_user_inputs(db: AsyncSession, user: User):
    user_skills = (
        await db.execute(
            select(UserSkill)
            .options(selectinload(UserSkill.skill), selectinload(UserSkill.evidence_records))
            .where(UserSkill.user_id == user.id)
        )
    ).scalars().all()

    latest_resume = (
        await db.execute(
            select(Resume)
            .where(Resume.user_id == user.id)
            .order_by(desc(Resume.uploaded_at))
            .limit(1)
        )
    ).scalar_one_or_none()
    resume_skills = (latest_resume.extracted_skills or []) if latest_resume else []
    return list(user_skills), list(resume_skills)


def _row_to_response(
    row: SkillGapAnalysis,
    *,
    role_title: str,
    company_name: str | None,
    current_fingerprint: str | None = None,
) -> SkillGapAnalysisResponse:
    d = row.analysis_details or {}
    stored_fp = d.get("input_fingerprint")
    is_outdated = bool(current_fingerprint and stored_fp and stored_fp != current_fingerprint)

    return SkillGapAnalysisResponse(
        analysis_id=str(row.id),
        status=d.get("status", "completed"),
        created_at=row.created_at,
        target_role_id=str(row.role_id),
        target_role=role_title,
        target_company_id=str(row.company_id) if row.company_id else None,
        target_company=company_name,
        skill_alignment=d.get("skill_alignment"),
        evidence_coverage=d.get("evidence_coverage"),
        required_skill_alignment=d.get("required_skill_alignment"),
        recommended_skill_alignment=d.get("recommended_skill_alignment"),
        summary=SkillGapSummaryCounts.model_validate(d.get("summary") or {}),
        skills=[SkillEvaluationItem.model_validate(s) for s in (d.get("skills") or [])],
        priority_skills=[SkillEvaluationItem.model_validate(s) for s in (d.get("priority_skills") or [])],
        category_radar=list(d.get("category_radar") or []),
        eligibility=EligibilityEvaluation.model_validate(d.get("eligibility") or {"status": "NOT_APPLICABLE"}),
        company_requirements=(
            CompanyRequirementSnapshot.model_validate(d["company_requirements"])
            if d.get("company_requirements")
            else None
        ),
        recommendation_status=d.get("recommendation_status", "skipped"),
        recommendation_summary=d.get("recommendation_summary", ""),
        recommendations=[
            SkillRecommendationItem.model_validate(r) for r in (row.recommended_skills or [])
        ],
        project_suggestions=list(d.get("project_suggestions") or []),
        sources=list(d.get("sources") or []),
        agent_summaries=list(d.get("agent_summaries") or []),
        warnings=list(d.get("warnings") or []),
        algorithm_version=d.get("algorithm_version", settings.SKILL_GAP_ALGORITHM_VERSION),
        is_outdated=is_outdated,
    )


async def run_and_persist_analysis(
    db: AsyncSession,
    *,
    user: User,
    payload: SkillGapAnalyzeRequest,
) -> SkillGapAnalysisResponse:
    role = (
        await db.execute(
            select(CareerRole)
            .options(
                selectinload(CareerRole.skill_requirements).selectinload(
                    RoleSkillRequirement.skill
                )
            )
            .where(CareerRole.id == payload.role_id)
        )
    ).scalar_one_or_none()
    if role is None:
        raise HTTPException(status_code=404, detail="Selected career role was not found.")

    company = None
    company_role_row = None
    if payload.company_id is not None:
        company = (
            await db.execute(select(Company).where(Company.id == payload.company_id))
        ).scalar_one_or_none()
        if company is None:
            raise HTTPException(status_code=404, detail="Selected company was not found.")
        company_role_row = (
            await db.execute(
                select(CompanyRole).where(
                    CompanyRole.company_id == company.id,
                    CompanyRole.role_id == role.id,
                )
            )
        ).scalar_one_or_none()

    user_skills, resume_skills = await _load_user_inputs(db, user)
    role_reqs = [
        {
            "skill_id": str(req.skill_id),
            "name": req.skill.name if req.skill else "Unknown",
            "category": req.skill.category if req.skill else "Other Skills",
            "required_proficiency": req.required_proficiency,
            "importance_weight": req.importance_weight,
            "is_mandatory": req.is_mandatory,
        }
        for req in role.skill_requirements
    ]

    # Collect resource references using canonical required skill names
    sources = await _fetch_supporting_sources(
        db,
        role.title,
        [r["name"] for r in role_reqs],
    )

    result = await orchestrator.run_analysis(
        user=user,
        user_skills=user_skills,
        latest_resume_skills=resume_skills,
        role_title=role.title,
        role_requirements=role_reqs,
        company_name=company.name if company else None,
        official_url=company.website if company else None,
        company_role_row=company_role_row,
        supporting_sources=sources,
        include_live_requirements=payload.include_live_requirements,
        include_ai_recommendations=payload.include_ai_recommendations,
    )

    sd = result["skill_data"]
    skills_eval: list[SkillEvaluationItem] = sd.get("skills", [])
    priorities: list[SkillEvaluationItem] = sd.get("priority_skills", [])
    alignment = sd.get("skill_alignment")
    input_fp = _compute_input_fingerprint(user_skills, role.id, company.id if company else None)

    analysis_details = {
        "status": result["status"],
        "skill_alignment": alignment,
        "evidence_coverage": sd.get("evidence_coverage"),
        "required_skill_alignment": sd.get("required_skill_alignment"),
        "recommended_skill_alignment": sd.get("recommended_skill_alignment"),
        "summary": sd["summary"].model_dump() if sd.get("summary") else {},
        "skills": [s.model_dump() for s in skills_eval],
        "priority_skills": [p.model_dump() for p in priorities],
        "category_radar": sd.get("category_radar", []),
        "eligibility": result["eligibility"].model_dump(),
        "company_requirements": (
            result["company_requirements"].model_dump()
            if result.get("company_requirements")
            else None
        ),
        "recommendation_status": result["recommendation_status"],
        "recommendation_summary": result["recommendation_summary"],
        "project_suggestions": result["project_suggestions"],
        "sources": result["sources"],
        "agent_summaries": [a.model_dump() for a in result["agent_summaries"]],
        "warnings": result["warnings"],
        "algorithm_version": settings.SKILL_GAP_ALGORITHM_VERSION,
        "input_fingerprint": input_fp,
    }

    row = SkillGapAnalysis(
        user_id=user.id,
        company_id=company.id if company else None,
        role_id=role.id,
        existing_skills=[
            s.model_dump() for s in skills_eval if s.status in ("sufficient", "needs_improvement")
        ],
        missing_skills=[
            s.model_dump() for s in skills_eval if s.status in ("missing", "recorded_zero")
        ],
        recommended_skills=[r.model_dump() for r in result["recommendations"]],
        # Column has CHECK 0..100; store 0.0 only internally when alignment is None while keeping None in analysis_details
        match_score=float(alignment) if alignment is not None else 0.0,
        analysis_details=analysis_details,
    )
    db.add(row)
    await db.commit()
    await db.refresh(row)

    return _row_to_response(
        row,
        role_title=role.title,
        company_name=company.name if company else None,
        current_fingerprint=input_fp,
    )


async def list_history(
    db: AsyncSession,
    *,
    user: User,
    limit: int = 20,
    offset: int = 0,
) -> list[SkillGapHistoryItem]:
    rows = (
        await db.execute(
            select(SkillGapAnalysis)
            .options(selectinload(SkillGapAnalysis.role), selectinload(SkillGapAnalysis.company))
            .where(SkillGapAnalysis.user_id == user.id)
            .order_by(desc(SkillGapAnalysis.created_at))
            .limit(limit)
            .offset(offset)
        )
    ).scalars().all()

    items: list[SkillGapHistoryItem] = []
    for r in rows:
        d = r.analysis_details or {}
        summary = d.get("summary") or {}
        items.append(
            SkillGapHistoryItem(
                analysis_id=str(r.id),
                created_at=r.created_at,
                target_role_id=str(r.role_id),
                target_role=r.role.title if r.role else "Unknown Role",
                target_company_id=str(r.company_id) if r.company_id else None,
                target_company=r.company.name if r.company else None,
                skill_alignment=d.get("skill_alignment"),
                missing_skills_count=int(summary.get("missing_skills", 0)) + int(summary.get("recorded_zero_skills", 0)),
                priority_skills_count=len(d.get("priority_skills") or []),
                status=d.get("status", "completed"),
                recommendation_status=d.get("recommendation_status", "skipped"),
            )
        )
    return items


async def get_owned_analysis(
    db: AsyncSession,
    *,
    user: User,
    analysis_id: uuid.UUID,
) -> SkillGapAnalysisResponse:
    row = (
        await db.execute(
            select(SkillGapAnalysis)
            .options(selectinload(SkillGapAnalysis.role), selectinload(SkillGapAnalysis.company))
            .where(SkillGapAnalysis.id == analysis_id, SkillGapAnalysis.user_id == user.id)
        )
    ).scalar_one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="Analysis not found.")

    user_skills, _ = await _load_user_inputs(db, user)
    cur_fp = _compute_input_fingerprint(user_skills, row.role_id, row.company_id)
    return _row_to_response(
        row,
        role_title=row.role.title if row.role else "Unknown Role",
        company_name=row.company.name if row.company else None,
        current_fingerprint=cur_fp,
    )


async def get_latest_analysis(
    db: AsyncSession,
    *,
    user: User,
) -> SkillGapAnalysisResponse | None:
    row = (
        await db.execute(
            select(SkillGapAnalysis)
            .options(selectinload(SkillGapAnalysis.role), selectinload(SkillGapAnalysis.company))
            .where(SkillGapAnalysis.user_id == user.id)
            .order_by(desc(SkillGapAnalysis.created_at))
            .limit(1)
        )
    ).scalar_one_or_none()
    if row is None:
        return None
    user_skills, _ = await _load_user_inputs(db, user)
    cur_fp = _compute_input_fingerprint(user_skills, row.role_id, row.company_id)
    return _row_to_response(
        row,
        role_title=row.role.title if row.role else "Unknown Role",
        company_name=row.company.name if row.company else None,
        current_fingerprint=cur_fp,
    )


async def retry_recommendations(
    db: AsyncSession,
    *,
    user: User,
    analysis_id: uuid.UUID,
) -> SkillGapAnalysisResponse:
    row = (
        await db.execute(
            select(SkillGapAnalysis)
            .options(selectinload(SkillGapAnalysis.role), selectinload(SkillGapAnalysis.company))
            .where(SkillGapAnalysis.id == analysis_id, SkillGapAnalysis.user_id == user.id)
        )
    ).scalar_one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="Analysis not found.")

    d = dict(row.analysis_details or {})
    agent = RecommendationAgent()
    res = await agent.run(
        {
            "include_ai_recommendations": True,
            "role_title": row.role.title if row.role else "Career Role",
            "company_name": row.company.name if row.company else None,
            "skill_alignment": d.get("skill_alignment"),
            "skills": [SkillEvaluationItem.model_validate(s) for s in (d.get("skills") or [])],
            "priority_skills": [SkillEvaluationItem.model_validate(s) for s in (d.get("priority_skills") or [])],
            "sources": list(d.get("sources") or []),
        }
    )
    rd = res.data or {}
    d["recommendation_status"] = rd.get("recommendation_status", "rule_based_fallback")
    d["recommendation_summary"] = rd.get("summary", "")
    d["project_suggestions"] = rd.get("project_suggestions", [])
    row.recommended_skills = [r.model_dump() for r in rd.get("recommendations", [])]
    row.analysis_details = d
    await db.commit()
    await db.refresh(row)

    return _row_to_response(
        row,
        role_title=row.role.title if row.role else "Unknown Role",
        company_name=row.company.name if row.company else None,
    )


async def delete_analysis(
    db: AsyncSession,
    *,
    user: User,
    analysis_id: uuid.UUID,
) -> None:
    row = (
        await db.execute(
            select(SkillGapAnalysis).where(
                SkillGapAnalysis.id == analysis_id,
                SkillGapAnalysis.user_id == user.id,
            )
        )
    ).scalar_one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    await db.delete(row)
    await db.commit()
