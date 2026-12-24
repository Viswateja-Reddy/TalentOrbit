"""Multi-round Full Recruitment Simulation service (Phase 10.3, Improvement 4)."""

from typing import Optional
import uuid

from fastapi import HTTPException
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from models.career_role import CareerRole
from models.company import Company
from models.interview import Interview
from models.interview_extensions import InterviewRound, InterviewSimulation
from models.user import User
from schemas.interview import InterviewConfigRequest
from services.interview_service import generate_interview
from utils.interview_rubrics import classify_performance_band
from utils.interview_timer import utc_now

DEFAULT_ROUND_TEMPLATES: dict[str, dict] = {
    "technical_fundamentals": {
        "title": "Technical Fundamentals",
        "interview_type": "technical",
        "duration_minutes": 15,
        "question_count": 4,
    },
    "problem_solving_dsa": {
        "title": "Problem-Solving & DSA",
        "interview_type": "technical",
        "duration_minutes": 20,
        "question_count": 4,
    },
    "role_technical": {
        "title": "Role-Specific Technical Interview",
        "interview_type": "role",
        "duration_minutes": 20,
        "question_count": 5,
    },
    "project_resume": {
        "title": "Project & Resume Discussion",
        "interview_type": "project",
        "duration_minutes": 15,
        "question_count": 4,
    },
    "managerial_situational": {
        "title": "Managerial & Situational Interview",
        "interview_type": "mixed",
        "duration_minutes": 15,
        "question_count": 3,
    },
    "hr_behavioral": {
        "title": "HR & Behavioral Interview",
        "interview_type": "behavioral",
        "duration_minutes": 15,
        "question_count": 4,
    },
}


def get_round_templates() -> list[dict]:
    return [{"round_type": k, **v} for k, v in DEFAULT_ROUND_TEMPLATES.items()]


def _serialize_round(r: InterviewRound) -> dict:
    return {
        "id": str(r.id),
        "simulation_id": str(r.simulation_id),
        "interview_id": str(r.interview_id) if r.interview_id else None,
        "round_order": r.round_order,
        "round_type": r.round_type,
        "title": r.title,
        "status": r.status,
        "difficulty": r.difficulty,
        "duration_minutes": r.duration_minutes,
        "question_count": r.question_count,
        "round_score": r.round_score,
        "started_at": r.started_at.isoformat() if r.started_at else None,
        "completed_at": r.completed_at.isoformat() if r.completed_at else None,
    }


def _serialize_simulation(sim: InterviewSimulation) -> dict:
    rounds = sorted(sim.rounds or [], key=lambda x: x.round_order)
    completed_rounds = sum(1 for r in rounds if r.status == "completed")
    return {
        "id": str(sim.id),
        "title": sim.title,
        "status": sim.status,
        "difficulty": sim.difficulty,
        "feedback_mode": sim.feedback_mode,
        "company_id": str(sim.company_id) if sim.company_id else None,
        "role_id": str(sim.role_id) if sim.role_id else None,
        "resume_id": str(sim.resume_id) if sim.resume_id else None,
        "ai_enabled": sim.ai_enabled,
        "ai_consent": sim.ai_consent,
        "overall_score": sim.overall_score,
        "readiness_band": sim.readiness_band,
        "readiness_note": sim.readiness_note,
        "total_rounds": len(rounds),
        "completed_rounds": completed_rounds,
        "rounds": [_serialize_round(r) for r in rounds],
        "started_at": sim.started_at.isoformat() if sim.started_at else None,
        "completed_at": sim.completed_at.isoformat() if sim.completed_at else None,
        "created_at": sim.created_at.isoformat() if sim.created_at else None,
    }


async def _get_owned_simulation(
    db: AsyncSession, *, user_id: uuid.UUID, simulation_id: uuid.UUID
) -> InterviewSimulation:
    sim = (
        await db.execute(
            select(InterviewSimulation)
            .options(selectinload(InterviewSimulation.rounds))
            .where(InterviewSimulation.id == simulation_id, InterviewSimulation.user_id == user_id)
        )
    ).scalar_one_or_none()
    if sim is None:
        raise HTTPException(status_code=404, detail="Simulation not found.")
    return sim


async def create_simulation(
    db: AsyncSession,
    *,
    user: User,
    title: Optional[str],
    role_id: Optional[uuid.UUID],
    company_id: Optional[uuid.UUID],
    resume_id: Optional[uuid.UUID],
    difficulty: str,
    feedback_mode: str,
    ai_enabled: bool,
    ai_consent: bool,
    round_configs: list[dict],
) -> dict:
    if not round_configs:
        raise HTTPException(status_code=400, detail="Select at least one simulation round.")
    if len(round_configs) > 6:
        raise HTTPException(status_code=400, detail="A simulation can contain at most 6 rounds.")
    if ai_enabled and not ai_consent:
        raise HTTPException(status_code=400, detail="Explicit AI consent is required when AI evaluation is enabled.")

    role_title = None
    company_name = None
    if role_id:
        role = (await db.execute(select(CareerRole).where(CareerRole.id == role_id))).scalar_one_or_none()
        if role is None:
            raise HTTPException(status_code=404, detail="Career role not found.")
        role_title = role.title
    if company_id:
        comp = (await db.execute(select(Company).where(Company.id == company_id))).scalar_one_or_none()
        if comp is None:
            raise HTTPException(status_code=404, detail="Company not found.")
        company_name = comp.name

    sim_title = (title or "").strip() or (
        f"Full Recruitment Simulation — {company_name + ' ' if company_name else ''}{role_title or 'General'}"
    )
    sim = InterviewSimulation(
        user_id=user.id,
        role_id=role_id,
        company_id=company_id,
        resume_id=resume_id,
        title=sim_title,
        status="ready",
        difficulty=difficulty,
        feedback_mode=feedback_mode,
        ai_enabled=ai_enabled,
        ai_consent=ai_consent,
        readiness_note="Mock preparation readiness is calculated strictly from evaluated simulation rounds and does not predict hiring outcomes.",
        config_snapshot={"rounds": round_configs},
    )
    db.add(sim)
    await db.flush()

    for idx, rc in enumerate(round_configs, start=1):
        rtype = rc.get("round_type", "technical_fundamentals")
        tpl = DEFAULT_ROUND_TEMPLATES.get(rtype, DEFAULT_ROUND_TEMPLATES["technical_fundamentals"])
        db.add(
            InterviewRound(
                simulation_id=sim.id,
                round_order=idx,
                round_type=rtype,
                title=rc.get("title") or tpl["title"],
                status="pending",
                difficulty=rc.get("difficulty") or difficulty,
                duration_minutes=max(5, min(60, int(rc.get("duration_minutes") or tpl["duration_minutes"]))),
                question_count=max(1, min(10, int(rc.get("question_count") or tpl["question_count"]))),
            )
        )
    await db.commit()
    sim = await _get_owned_simulation(db, user_id=user.id, simulation_id=sim.id)
    return _serialize_simulation(sim)


async def list_simulations(db: AsyncSession, *, user_id: uuid.UUID) -> list[dict]:
    rows = (
        await db.execute(
            select(InterviewSimulation)
            .options(selectinload(InterviewSimulation.rounds))
            .where(InterviewSimulation.user_id == user_id)
            .order_by(desc(InterviewSimulation.created_at))
        )
    ).scalars().all()
    return [_serialize_simulation(s) for s in rows]


async def sync_and_get_simulation(
    db: AsyncSession, *, user: User, simulation_id: uuid.UUID
) -> dict:
    """Sync round statuses/scores from linked Interview records and compute aggregate."""
    sim = await _get_owned_simulation(db, user_id=user.id, simulation_id=simulation_id)
    changed = False
    round_scores: list[float] = []
    all_done = bool(sim.rounds)

    for rnd in sim.rounds:
        if rnd.interview_id is not None:
            iv = (await db.execute(select(Interview).where(Interview.id == rnd.interview_id))).scalar_one_or_none()
            if iv is not None:
                if iv.status in {"completed", "expired"} and rnd.status != "completed":
                    rnd.status = "completed"
                    rnd.completed_at = iv.completed_at or utc_now()
                    changed = True
                elif iv.status == "abandoned" and rnd.status != "abandoned":
                    rnd.status = "abandoned"
                    changed = True
                if iv.overall_score is not None and rnd.round_score != iv.overall_score:
                    rnd.round_score = iv.overall_score
                    changed = True
        if rnd.round_score is not None:
            round_scores.append(float(rnd.round_score))
        if rnd.status not in {"completed", "abandoned"}:
            all_done = False

    if round_scores:
        agg = round(sum(round_scores) / len(round_scores), 2)
        if sim.overall_score != agg:
            sim.overall_score = agg
            sim.readiness_band = classify_performance_band(agg)
            changed = True
    if all_done and sim.status not in {"completed", "abandoned"}:
        sim.status = "completed"
        sim.completed_at = utc_now()
        changed = True
    elif any(r.status in {"in_progress", "completed"} for r in sim.rounds) and sim.status == "ready":
        sim.status = "in_progress"
        changed = True

    if changed:
        await db.commit()
        sim = await _get_owned_simulation(db, user_id=user.id, simulation_id=simulation_id)
    return _serialize_simulation(sim)


async def start_simulation_round(
    db: AsyncSession, *, user: User, simulation_id: uuid.UUID, round_id: uuid.UUID
) -> dict:
    sim = await _get_owned_simulation(db, user_id=user.id, simulation_id=simulation_id)
    if sim.status == "abandoned":
        raise HTTPException(status_code=409, detail="Cannot start a round in an abandoned simulation.")
    rnd = next((r for r in sim.rounds if r.id == round_id), None)
    if rnd is None:
        raise HTTPException(status_code=404, detail="Simulation round not found.")
    if rnd.interview_id is not None:
        return {"round": _serialize_round(rnd), "interview_id": str(rnd.interview_id)}

    tpl = DEFAULT_ROUND_TEMPLATES.get(rnd.round_type, DEFAULT_ROUND_TEMPLATES["technical_fundamentals"])
    cfg = InterviewConfigRequest(
        interview_type=tpl["interview_type"],
        title=f"{sim.title} — Round {rnd.round_order}: {rnd.title}",
        role_id=sim.role_id,
        company_id=sim.company_id,
        resume_id=sim.resume_id,
        difficulty=rnd.difficulty if rnd.difficulty in {"easy", "medium", "hard", "mixed", "adaptive"} else "mixed",
        feedback_mode=sim.feedback_mode if sim.feedback_mode in {"practice", "simulation"} else "simulation",
        question_count=rnd.question_count,
        is_timed=True,
        duration_minutes=rnd.duration_minutes,
        ai_enabled=sim.ai_enabled,
        ai_consent=sim.ai_consent,
        allow_partial_count=True,
    )
    session_resp = await generate_interview(db, user=user, cfg=cfg)
    rnd.interview_id = session_resp.id
    rnd.status = "in_progress"
    rnd.started_at = utc_now()
    if sim.status == "ready":
        sim.status = "in_progress"
        sim.started_at = utc_now()
    await db.commit()
    return {"round": _serialize_round(rnd), "interview_id": str(session_resp.id)}


async def abandon_simulation(db: AsyncSession, *, user: User, simulation_id: uuid.UUID) -> dict:
    sim = await _get_owned_simulation(db, user_id=user.id, simulation_id=simulation_id)
    sim.status = "abandoned"
    await db.commit()
    return _serialize_simulation(sim)
