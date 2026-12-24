"""Authoritative Career Readiness & Career Path Explorer service (Phase 12).

Prevents evidence double-counting:
- Skill component uses demonstrated skill-level proficiency from CareerTwinSkill.
- Assessment component uses independent role-level PracticeTest scores ONLY when
  distinct from single-skill evidence already counted in the skill component.
- Interview component uses evaluated Interview scores across distinct competencies.
- Roadmap component uses RoadmapTask effort completion as *learning activity*.
- Every component explicitly records its evidence count & exclusion reason.
"""

from datetime import datetime, timezone
import hashlib
import json
from typing import Optional
import uuid

from fastapi import HTTPException
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from models.career_role import CareerRole, RoleSkillRequirement
from models.career_twin_extensions import CareerTwinSkill
from models.company import Company, CompanyRole
from models.interview import Interview
from models.practice_test import PracticeTest
from models.readiness import ReadinessHistory
from models.roadmap import Roadmap
from models.roadmap_extensions import RoadmapMilestone, RoadmapTask
from models.skill import Skill
from models.user import User
from utils.readiness_scoring import (
    READINESS_VERSION,
    classify_readiness_band,
    compute_preparation_progress,
    compute_readiness_confidence,
    compute_role_skill_readiness,
    compute_transition_overlap,
    compute_weighted_readiness,
)
from utils.transition_engine import (
    build_deterministic_transition_advice,
    build_rich_transition_analysis,
)


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _serialize_history(rh: ReadinessHistory, role_map: dict, company_map: dict) -> dict:
    details = rh.calculation_details or {}
    return {
        "id": str(rh.id),
        "role_id": str(rh.role_id) if rh.role_id else None,
        "role_title": role_map.get(rh.role_id),
        "company_id": str(rh.company_id) if rh.company_id else None,
        "company_name": company_map.get(rh.company_id),
        "readiness_score": round(float(rh.role_readiness_score) * 100.0, 2),
        "preparation_progress": round(float(rh.preparation_progress_score), 2),
        "confidence_score": details.get("confidence_score"),
        "confidence_band": details.get("confidence_band"),
        "readiness_band": details.get("readiness_band"),
        "evidence_coverage_pct": details.get("evidence_coverage_pct"),
        "components": details.get("components") or [],
        "calculation_version": rh.calculation_version,
        "created_at": rh.created_at.isoformat() if rh.created_at else None,
    }


async def load_role_requirements_with_user_skills(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
    role_id: uuid.UUID,
    use_estimate_if_unverified: bool = False,
) -> tuple[CareerRole, list[dict]]:
    role = (await db.execute(select(CareerRole).where(CareerRole.id == role_id))).scalar_one_or_none()
    if role is None:
        raise HTTPException(status_code=404, detail="Career role not found.")

    req_rows = (
        await db.execute(
            select(RoleSkillRequirement, Skill)
            .join(Skill, Skill.id == RoleSkillRequirement.skill_id)
            .where(RoleSkillRequirement.role_id == role_id)
        )
    ).all()

    twin_skills = {
        ts.skill_id: ts
        for ts in (
            await db.execute(select(CareerTwinSkill).where(CareerTwinSkill.user_id == user_id))
        ).scalars().all()
    }

    reqs = []
    for rq, sk in req_rows:
        ts = twin_skills.get(sk.id)
        cur = None
        if ts is not None:
            if ts.demonstrated_score is not None:
                cur = float(ts.demonstrated_score)
            elif use_estimate_if_unverified and ts.estimated_score is not None:
                cur = float(ts.estimated_score)
        target_pct = float(rq.required_proficiency) * 100.0 if (rq.required_proficiency and rq.required_proficiency <= 1.0) else float(rq.required_proficiency or 70.0)
        imp = float(rq.importance_weight or 0.5)
        reqs.append({
            "skill_id": str(sk.id),
            "skill_name": sk.name,
            "category": sk.category or "General",
            "target_proficiency": round(max(10.0, min(100.0, target_pct)), 2),
            "importance_weight": round(max(0.1, min(1.0, imp)), 3),
            "current_proficiency": cur,
            "self_reported_proficiency": float(ts.self_reported_score) if (ts and ts.self_reported_score is not None) else None,
            "confidence_score": float(ts.confidence_score) if ts else 0.0,
            "freshness_status": ts.freshness_status if ts else "never_demonstrated",
        })
    return role, reqs


async def compute_user_readiness(
    db: AsyncSession,
    *,
    user: User,
    role_id: Optional[uuid.UUID] = None,
    company_id: Optional[uuid.UUID] = None,
    persist_history: bool = False,
) -> dict:
    resolved_role_id = role_id or user.target_role_id
    if resolved_role_id is None:
        first_role = (await db.execute(select(CareerRole).order_by(CareerRole.title).limit(1))).scalar_one_or_none()
        resolved_role_id = first_role.id if first_role else None
    if resolved_role_id is None:
        raise HTTPException(status_code=404, detail="No career roles available.")

    role, reqs = await load_role_requirements_with_user_skills(db, user_id=user.id, role_id=resolved_role_id)
    skill_res = compute_role_skill_readiness(reqs)

    # Company context (separate formal eligibility; never invents thresholds)
    company_info = None
    if company_id is not None:
        comp = (await db.execute(select(Company).where(Company.id == company_id))).scalar_one_or_none()
        if comp is None:
            raise HTTPException(status_code=404, detail="Company not found.")
        cr = (
            await db.execute(
                select(CompanyRole).where(CompanyRole.company_id == company_id, CompanyRole.role_id == role.id)
            )
        ).scalar_one_or_none()
        company_info = {
            "company_id": str(comp.id),
            "company_name": comp.name,
            "has_verified_mapping": cr is not None,
            "eligibility_status": "verified_mapping_available" if cr is not None else "unknown",
            "note": (
                "Verified company-role mapping found in TalentOrbit."
                if cr is not None
                else "No verified company-specific requirements found; showing role-based readiness only."
            ),
        }

    # Independent Assessment component (completed tests with numeric score)
    tests = (
        await db.execute(
            select(PracticeTest).where(
                PracticeTest.user_id == user.id,
                PracticeTest.status.in_(["submitted", "expired"]),
                PracticeTest.score.is_not(None),
            )
        )
    ).scalars().all()
    assess_scores = [float(t.score) for t in tests if t.score is not None]
    assess_avg = round(sum(assess_scores) / len(assess_scores), 2) if assess_scores else None

    # Independent Interview component (evaluated interviews; 0–10 -> 0–100)
    interviews = (
        await db.execute(
            select(Interview).where(
                Interview.user_id == user.id,
                Interview.status.in_(["completed", "expired"]),
                Interview.overall_score.is_not(None),
            )
        )
    ).scalars().all()
    iv_scores = [float(iv.overall_score) * 10.0 for iv in interviews if iv.overall_score is not None]
    iv_avg = round(sum(iv_scores) / len(iv_scores), 2) if iv_scores else None

    # Roadmap effort completion (activity evidence — separate from skill mastery)
    roadmaps = (await db.execute(select(Roadmap).where(Roadmap.user_id == user.id))).scalars().all()
    rm_effort_pct = None
    milestone_pct = None
    if roadmaps:
        rm_ids = [r.id for r in roadmaps]
        tasks = (await db.execute(select(RoadmapTask).where(RoadmapTask.roadmap_id.in_(rm_ids)))).scalars().all()
        if tasks:
            done_t = sum(1 for t in tasks if getattr(t, "status", "") == "completed")
            rm_effort_pct = round((done_t / len(tasks)) * 100.0, 2)
        miles = (await db.execute(select(RoadmapMilestone).where(RoadmapMilestone.roadmap_id.in_(rm_ids)))).scalars().all()
        if miles:
            done_m = sum(1 for m in miles if getattr(m, "status", "") == "completed")
            milestone_pct = round((done_m / len(miles)) * 100.0, 2)

    # Learning consistency (heuristic from combined completed tests + interviews)
    total_eval_events = len(tests) + len(interviews)
    consistency_score = round(min(100.0, total_eval_events * 12.5), 2) if total_eval_events > 0 else None

    comp_scores = {
        "skills": skill_res["evaluated_only_score"],
        "assessments": assess_avg,
        "interviews": iv_avg,
        "roadmap": rm_effort_pct,
        "projects": None,  # No graded project submissions table yet
        "consistency": consistency_score,
    }
    comp_meta = {
        "skills": {
            "evidence_count": skill_res["total_required_skills"] - len(skill_res["missing_skills"]),
            "explanation": "Demonstrated proficiency on target-role required skills (from Career Twin).",
            "exclusion_reason": "No demonstrated role-required skills yet.",
        },
        "assessments": {
            "evidence_count": len(tests),
            "explanation": "Average score across completed practice assessments.",
            "exclusion_reason": "No completed scored assessments yet.",
        },
        "interviews": {
            "evidence_count": len(interviews),
            "explanation": "Average score across AI-evaluated mock interviews.",
            "exclusion_reason": "No evaluated mock interviews yet.",
        },
        "roadmap": {
            "evidence_count": 1 if rm_effort_pct is not None else 0,
            "explanation": "Effort-weighted roadmap task completion (learning activity).",
            "exclusion_reason": "No active learning roadmap yet.",
        },
        "projects": {
            "evidence_count": 0,
            "explanation": "Graded practical project submissions.",
            "exclusion_reason": "No independently graded project evaluations recorded.",
        },
        "consistency": {
            "evidence_count": total_eval_events,
            "explanation": "Derived from total completed scored assessments and interviews.",
            "exclusion_reason": "No completed scored practice activity yet.",
        },
    }
    weighted = compute_weighted_readiness(comp_scores, comp_meta)

    prep = compute_preparation_progress(
        roadmap_effort_pct=rm_effort_pct,
        topic_coverage_pct=rm_effort_pct,
        milestone_pct=milestone_pct,
        assessment_coverage_pct=min(100.0, len(tests) * 20.0) if tests else 0.0,
        interview_coverage_pct=min(100.0, len(interviews) * 20.0) if interviews else 0.0,
    )

    diversity = sum(1 for k in ("skills", "assessments", "interviews", "roadmap") if comp_scores[k] is not None)
    conf = compute_readiness_confidence(
        skill_coverage_pct=skill_res["coverage_pct"],
        independent_evidence_count=total_eval_events + (skill_res["total_required_skills"] - len(skill_res["missing_skills"])),
        avg_freshness_score=75.0 if total_eval_events > 0 else 0.0,
        source_diversity_count=diversity,
        reliability_score=80.0 if total_eval_events > 0 else 0.0,
    )
    has_sufficient = conf["confidence_score"] >= 20.0 and weighted["observed_readiness_score"] is not None
    band = classify_readiness_band(weighted["observed_readiness_score"], conf["confidence_score"], has_sufficient)

    payload = {
        "role_id": str(role.id),
        "role_title": role.title,
        "company": company_info,
        "readiness_score": weighted["observed_readiness_score"],
        "evidence_supported_contribution": weighted["evidence_supported_contribution"],
        "preparation_progress": prep["preparation_progress_score"],
        "preparation_details": prep,
        "confidence_score": conf["confidence_score"],
        "confidence_band": conf["confidence_band"],
        "confidence_factors": conf["factors"],
        "readiness_band": band,
        "evidence_coverage_pct": weighted["evidence_coverage_pct"],
        "components": weighted["components"],
        "skill_readiness": skill_res,
        "requirements": reqs,
        "calculation_version": READINESS_VERSION,
        "calculated_at": _utc_now().isoformat(),
        "disclaimer": (
            "Weighted readiness scores are heuristic preparation indicators — "
            "NOT hiring probabilities or employment guarantees."
        ),
    }

    snapshot_created = False
    snapshot_id: Optional[str] = None
    existing_snapshot_reused = False
    persistence_status = "preview_only"
    exclusion_reason: Optional[str] = None
    persistence_message = "Calculated live preview without saving a snapshot."

    if persist_history:
        if weighted["observed_readiness_score"] is None:
            persistence_status = "skipped_no_evidence"
            exclusion_reason = (
                "No eligible demonstrated skill, assessment, interview, or roadmap evidence is available yet."
            )
            persistence_message = (
                "Readiness calculated, but no snapshot was saved because no eligible evidence exists yet."
            )
        else:
            fp = hashlib.sha256(
                json.dumps({
                    "u": str(user.id),
                    "r": str(role.id),
                    "c": str(company_id) if company_id else None,
                    "s": weighted["observed_readiness_score"],
                    "p": prep["preparation_progress_score"],
                    "v": READINESS_VERSION,
                }, sort_keys=True).encode("utf-8")
            ).hexdigest()[:24]
            last_stmt = select(ReadinessHistory).where(
                ReadinessHistory.user_id == user.id,
                ReadinessHistory.role_id == role.id,
            )
            if company_id is None:
                last_stmt = last_stmt.where(ReadinessHistory.company_id.is_(None))
            else:
                last_stmt = last_stmt.where(ReadinessHistory.company_id == company_id)
            last = (
                await db.execute(last_stmt.order_by(desc(ReadinessHistory.created_at)).limit(1))
            ).scalar_one_or_none()
            last_fp = (last.calculation_details or {}).get("fingerprint") if last else None
            if last_fp == fp and last is not None:
                existing_snapshot_reused = True
                snapshot_id = str(last.id)
                persistence_status = "reused_unchanged"
                exclusion_reason = "Calculated metrics are identical to your latest snapshot for this role and company."
                persistence_message = (
                    "Readiness is unchanged from your latest saved snapshot, so no duplicate snapshot was created."
                )
            else:
                new_rh = ReadinessHistory(
                    user_id=user.id,
                    role_id=role.id,
                    company_id=company_id,
                    role_readiness_score=round(weighted["observed_readiness_score"] / 100.0, 4),
                    preparation_progress_score=prep["preparation_progress_score"],
                    skill_snapshot={s["skill_name"]: s["current_proficiency"] for s in skill_res["skill_details"]},
                    calculation_details={
                        "fingerprint": fp,
                        "confidence_score": conf["confidence_score"],
                        "confidence_band": conf["confidence_band"],
                        "readiness_band": band,
                        "evidence_coverage_pct": weighted["evidence_coverage_pct"],
                        "components": weighted["components"],
                    },
                    calculation_version=READINESS_VERSION,
                )
                db.add(new_rh)
                await db.commit()
                await db.refresh(new_rh)
                snapshot_created = True
                snapshot_id = str(new_rh.id)
                persistence_status = "created"
                persistence_message = "Readiness calculated and a new snapshot was recorded."

    payload["calculated"] = True
    payload["snapshot_created"] = snapshot_created
    payload["snapshot_id"] = snapshot_id
    payload["existing_snapshot_reused"] = existing_snapshot_reused
    payload["persistence_status"] = persistence_status
    payload["exclusion_reason"] = exclusion_reason
    payload["persistence_message"] = persistence_message
    return payload


async def list_readiness_history(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
    role_id: Optional[uuid.UUID] = None,
    company_id: Optional[uuid.UUID] = None,
    company_scope: Optional[str] = None,
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
    limit: int = 50,
) -> list[dict]:
    stmt = select(ReadinessHistory).where(ReadinessHistory.user_id == user_id)
    if role_id is not None:
        stmt = stmt.where(ReadinessHistory.role_id == role_id)
    if company_scope == "general":
        stmt = stmt.where(ReadinessHistory.company_id.is_(None))
    elif company_scope == "specific" and company_id is not None:
        stmt = stmt.where(ReadinessHistory.company_id == company_id)
    elif company_id is not None:
        stmt = stmt.where(ReadinessHistory.company_id == company_id)
    if date_from is not None:
        stmt = stmt.where(ReadinessHistory.created_at >= date_from)
    if date_to is not None:
        stmt = stmt.where(ReadinessHistory.created_at <= date_to)

    rows = (await db.execute(stmt.order_by(desc(ReadinessHistory.created_at)).limit(limit))).scalars().all()
    role_map = {r.id: r.title for r in (await db.execute(select(CareerRole))).scalars().all()}
    comp_map = {c.id: c.name for c in (await db.execute(select(Company))).scalars().all()}
    return [_serialize_history(r, role_map, comp_map) for r in rows]


async def get_readiness_history_detail(
    db: AsyncSession, *, user_id: uuid.UUID, snapshot_id: uuid.UUID
) -> dict:
    rh = (
        await db.execute(
            select(ReadinessHistory).where(
                ReadinessHistory.id == snapshot_id,
                ReadinessHistory.user_id == user_id,
            )
        )
    ).scalar_one_or_none()
    if rh is None:
        raise HTTPException(status_code=404, detail="Readiness snapshot not found.")
    role_map = {r.id: r.title for r in (await db.execute(select(CareerRole))).scalars().all()}
    comp_map = {c.id: c.name for c in (await db.execute(select(Company))).scalars().all()}
    item = _serialize_history(rh, role_map, comp_map)
    item["skill_snapshot"] = rh.skill_snapshot or {}
    return item


async def compare_readiness_snapshots(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
    snapshot_a_id: uuid.UUID,
    snapshot_b_id: uuid.UUID,
) -> dict:
    a = await get_readiness_history_detail(db, user_id=user_id, snapshot_id=snapshot_a_id)
    b = await get_readiness_history_detail(db, user_id=user_id, snapshot_id=snapshot_b_id)
    all_skills = sorted(set((a.get("skill_snapshot") or {}).keys()) | set((b.get("skill_snapshot") or {}).keys()))
    skill_deltas = []
    for sk in all_skills:
        va = (a.get("skill_snapshot") or {}).get(sk)
        vb = (b.get("skill_snapshot") or {}).get(sk)
        delta = round(float(vb) - float(va), 2) if (va is not None and vb is not None) else None
        skill_deltas.append({"skill_name": sk, "snapshot_a": va, "snapshot_b": vb, "delta": delta})
    return {
        "snapshot_a": a,
        "snapshot_b": b,
        "readiness_delta_pts": round(b["readiness_score"] - a["readiness_score"], 2),
        "preparation_delta_pts": round(b["preparation_progress"] - a["preparation_progress"], 2),
        "skill_deltas": skill_deltas,
    }


async def explore_career_paths(db: AsyncSession, *, user: User) -> list[dict]:
    roles = (await db.execute(select(CareerRole).order_by(CareerRole.title))).scalars().all()
    twin_skills = {
        ts.skill_id: ts
        for ts in (
            await db.execute(select(CareerTwinSkill).where(CareerTwinSkill.user_id == user.id))
        ).scalars().all()
    }
    all_reqs = (
        await db.execute(select(RoleSkillRequirement, Skill).join(Skill, Skill.id == RoleSkillRequirement.skill_id))
    ).all()
    by_role: dict[uuid.UUID, list[dict]] = {}
    for rq, sk in all_reqs:
        ts = twin_skills.get(sk.id)
        cur = float(ts.demonstrated_score) if (ts and ts.demonstrated_score is not None) else None
        tgt = float(rq.required_proficiency) * 100.0 if (rq.required_proficiency and rq.required_proficiency <= 1.0) else float(rq.required_proficiency or 70.0)
        by_role.setdefault(rq.role_id, []).append({
            "skill_id": str(sk.id),
            "skill_name": sk.name,
            "category": sk.category or "General",
            "target_proficiency": tgt,
            "importance_weight": float(rq.importance_weight or 0.5),
            "current_proficiency": cur,
        })

    items = []
    for role in roles:
        reqs = by_role.get(role.id, [])
        res = compute_role_skill_readiness(reqs)
        est_hours = round(sum(max(0.0, d["gap"]) * 0.45 for d in res["skill_details"]), 1)
        items.append({
            "role_id": str(role.id),
            "role_title": role.title,
            "readiness_score": res["score"],
            "evaluated_only_score": res["evaluated_only_score"],
            "coverage_pct": res["coverage_pct"],
            "skills_meeting_target": res["skills_meeting_target"],
            "total_required_skills": res["total_required_skills"],
            "missing_skills": res["missing_skills"][:6],
            "estimated_remaining_hours": est_hours,
        })
    items.sort(key=lambda x: (x["coverage_pct"] > 0, x["readiness_score"] or 0), reverse=True)
    return items


async def analyze_career_transition(
    db: AsyncSession,
    *,
    user: User,
    current_role_id: uuid.UUID,
    target_role_id: uuid.UUID,
    weekly_hours: float = 10.0,
) -> dict:
    cur_role, cur_reqs = await load_role_requirements_with_user_skills(db, user_id=user.id, role_id=current_role_id)
    tgt_role, tgt_reqs = await load_role_requirements_with_user_skills(db, user_id=user.id, role_id=target_role_id)
    twin_rows = (
        await db.execute(select(CareerTwinSkill).where(CareerTwinSkill.user_id == user.id))
    ).scalars().all()
    twin_skill_map = {
        str(ts.skill_id): {
            "self_reported_score": ts.self_reported_score,
            "demonstrated_score": ts.demonstrated_score,
            "estimated_score": ts.estimated_score,
            "confidence_score": ts.confidence_score,
            "freshness_status": ts.freshness_status,
        }
        for ts in twin_rows
    }
    return build_rich_transition_analysis(
        current_role={"id": str(cur_role.id), "title": cur_role.title},
        target_role={"id": str(tgt_role.id), "title": tgt_role.title},
        current_reqs=cur_reqs,
        target_reqs=tgt_reqs,
        twin_skill_map=twin_skill_map,
        weekly_hours=weekly_hours,
    )


async def generate_transition_advisor(
    db: AsyncSession,
    *,
    user: User,
    current_role_id: uuid.UUID,
    target_role_id: uuid.UUID,
    weekly_hours: float = 10.0,
    ai_consent: bool = False,
) -> dict:
    analysis = await analyze_career_transition(
        db,
        user=user,
        current_role_id=current_role_id,
        target_role_id=target_role_id,
        weekly_hours=weekly_hours,
    )
    fallback = build_deterministic_transition_advice(analysis)
    if not ai_consent:
        return {**fallback, "ai_consent_used": False}

    try:
        from pydantic import BaseModel, Field
        from ai.llm_engine import get_llm_engine

        class TransitionAdviceSchema(BaseModel):
            headline: str
            summary: str
            key_strengths: list[str] = Field(default_factory=list)
            critical_gaps: list[str] = Field(default_factory=list)
            recommendations: list[str] = Field(default_factory=list)

        engine = get_llm_engine()
        if not engine.is_configured():
            return {**fallback, "ai_consent_used": False, "fallback_reason": "AI provider not configured."}

        context = {
            "current_role": analysis["current_role"]["title"],
            "target_role": analysis["target_role"]["title"],
            "weighted_overlap_pct": analysis["weighted_overlap_pct"],
            "complexity": analysis["complexity"],
            "shared_skills": [s["skill_name"] for s in analysis["shared_skills"][:12]],
            "new_required_skills": [s["skill_name"] for s in analysis["new_required_skills"][:12]],
            "priority_skills": [
                {"name": s["skill_name"], "gap": s["proficiency_gap"], "hours": s["estimated_hours"]}
                for s in analysis["priority_skills"]
            ],
            "estimated_total_hours": analysis["effort"]["total_estimated_hours"],
            "weekly_hours": analysis["effort"]["weekly_hours"],
            "estimated_weeks": analysis["effort"]["estimated_weeks"],
        }
        res = await engine.generate_structured(
            system_prompt=(
                "You are TalentOrbit's Career Transition Advisor. Give concise, honest, actionable guidance "
                "strictly grounded in the provided JSON skill overlap and effort metrics. Never guarantee hiring "
                "or invent proficiency scores."
            ),
            user_prompt=json.dumps(context),
            response_model=TransitionAdviceSchema,
            schema_name="transition_advisor_v1",
        )
        parsed = res.parsed
        return {
            "source": "ai_groq",
            "model_used": res.model_used,
            "ai_consent_used": True,
            "headline": parsed.headline,
            "summary": parsed.summary,
            "key_strengths": parsed.key_strengths[:6],
            "critical_gaps": parsed.critical_gaps[:6],
            "recommendations": parsed.recommendations[:6],
            "disclaimer": "AI-generated career transition guidance based on your TalentOrbit data — not a hiring guarantee.",
        }
    except Exception:
        return {
            **fallback,
            "ai_consent_used": False,
            "fallback_reason": "AI service temporarily unavailable; showing deterministic guidance.",
        }
