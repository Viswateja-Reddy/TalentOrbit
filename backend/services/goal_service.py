"""Personal Goals & Milestones service (Phase 13) with real automatic tracking."""

from datetime import datetime, timezone
from typing import Optional
import uuid

from fastapi import HTTPException
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from models.analytics import UserGoal, UserGoalProgress
from models.career_role import CareerRole
from models.career_twin_extensions import CareerTwinSkill
from models.interview import Interview
from models.practice_test import PracticeTest
from models.readiness import ReadinessHistory
from models.roadmap import Roadmap
from models.roadmap_extensions import RoadmapMilestone
from models.skill import Skill
from models.user import User
from utils.analytics_math import compute_goal_progress

ALLOWED_GOAL_TYPES = {
    "skill_proficiency",
    "assessments_completed",
    "assessment_accuracy",
    "interviews_completed",
    "interview_score",
    "roadmap_milestones",
    "learning_hours",
    "career_readiness",
    "verified_skills",
    "learning_consistency",
    "project_completed",
    "custom",
}


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _derive_status(goal: UserGoal, progress_pct: float, now: datetime) -> str:
    if goal.status in ("paused", "archived"):
        return goal.status
    if progress_pct >= 100.0:
        return "completed"
    if goal.start_date and goal.start_date.replace(tzinfo=timezone.utc) > now:
        return "upcoming"
    if goal.deadline:
        dl = goal.deadline if goal.deadline.tzinfo else goal.deadline.replace(tzinfo=timezone.utc)
        if dl < now:
            return "overdue"
        days_left = (dl - now).days
        if days_left <= 7 and progress_pct < 70.0:
            return "at_risk"
    return "on_track"


def _serialize_goal(g: UserGoal, skill_map: dict, role_map: dict) -> dict:
    progress_pct = compute_goal_progress(
        g.starting_value,
        g.target_value,
        g.current_value,
        lower_is_better=g.lower_is_better,
    )
    return {
        "id": str(g.id),
        "title": g.title,
        "description": g.description,
        "goal_type": g.goal_type,
        "role_id": str(g.role_id) if g.role_id else None,
        "role_title": role_map.get(g.role_id) if g.role_id else None,
        "skill_id": str(g.skill_id) if g.skill_id else None,
        "skill_name": skill_map.get(g.skill_id) if g.skill_id else None,
        "starting_value": round(float(g.starting_value), 2),
        "target_value": round(float(g.target_value), 2),
        "current_value": round(float(g.current_value), 2),
        "progress_pct": progress_pct,
        "unit": g.unit,
        "lower_is_better": g.lower_is_better,
        "is_auto_tracked": g.is_auto_tracked,
        "priority": g.priority,
        "status": g.status,
        "start_date": g.start_date.isoformat() if g.start_date else None,
        "deadline": g.deadline.isoformat() if g.deadline else None,
        "completed_at": g.completed_at.isoformat() if g.completed_at else None,
        "created_at": g.created_at.isoformat() if g.created_at else None,
    }


async def _measure_live_metric(db: AsyncSession, user_id: uuid.UUID, goal: UserGoal) -> Optional[float]:
    gt = goal.goal_type
    if gt == "skill_proficiency" and goal.skill_id:
        ts = (
            await db.execute(
                select(CareerTwinSkill).where(
                    CareerTwinSkill.user_id == user_id,
                    CareerTwinSkill.skill_id == goal.skill_id,
                )
            )
        ).scalar_one_or_none()
        return float(ts.demonstrated_score) if (ts and ts.demonstrated_score is not None) else 0.0
    if gt == "assessments_completed":
        rows = (
            await db.execute(
                select(PracticeTest.id).where(
                    PracticeTest.user_id == user_id,
                    PracticeTest.status.in_(["submitted", "expired"]),
                )
            )
        ).all()
        return float(len(rows))
    if gt == "assessment_accuracy":
        scores = (
            await db.execute(
                select(PracticeTest.score).where(
                    PracticeTest.user_id == user_id,
                    PracticeTest.status.in_(["submitted", "expired"]),
                    PracticeTest.score.is_not(None),
                )
            )
        ).scalars().all()
        return round(sum(float(s) for s in scores) / len(scores), 2) if scores else 0.0
    if gt == "interviews_completed":
        rows = (
            await db.execute(
                select(Interview.id).where(
                    Interview.user_id == user_id,
                    Interview.status.in_(["completed", "expired"]),
                )
            )
        ).all()
        return float(len(rows))
    if gt == "interview_score":
        scores = (
            await db.execute(
                select(Interview.overall_score).where(
                    Interview.user_id == user_id,
                    Interview.status.in_(["completed", "expired"]),
                    Interview.overall_score.is_not(None),
                )
            )
        ).scalars().all()
        return round((sum(float(s) for s in scores) / len(scores)) * 10.0, 2) if scores else 0.0
    if gt == "verified_skills":
        rows = (
            await db.execute(
                select(CareerTwinSkill.id).where(
                    CareerTwinSkill.user_id == user_id,
                    CareerTwinSkill.demonstrated_score.is_not(None),
                )
            )
        ).all()
        return float(len(rows))
    if gt == "career_readiness":
        stmt = select(ReadinessHistory.role_readiness_score).where(ReadinessHistory.user_id == user_id)
        if goal.role_id:
            stmt = stmt.where(ReadinessHistory.role_id == goal.role_id)
        latest = (await db.execute(stmt.order_by(desc(ReadinessHistory.created_at)).limit(1))).scalar_one_or_none()
        return round(float(latest) * 100.0, 2) if latest is not None else 0.0
    if gt == "roadmap_milestones":
        rm_ids = (await db.execute(select(Roadmap.id).where(Roadmap.user_id == user_id))).scalars().all()
        if not rm_ids:
            return 0.0
        done = (
            await db.execute(
                select(RoadmapMilestone.id).where(
                    RoadmapMilestone.roadmap_id.in_(rm_ids),
                    RoadmapMilestone.status == "completed",
                )
            )
        ).all()
        return float(len(done))
    return None


async def _load_maps(db: AsyncSession) -> tuple[dict, dict]:
    sk_map = {s.id: s.name for s in (await db.execute(select(Skill))).scalars().all()}
    r_map = {r.id: r.title for r in (await db.execute(select(CareerRole))).scalars().all()}
    return sk_map, r_map


async def sync_user_goals(db: AsyncSession, *, user_id: uuid.UUID) -> list[UserGoal]:
    goals = (await db.execute(select(UserGoal).where(UserGoal.user_id == user_id))).scalars().all()
    now = _utc_now()
    changed = False
    for g in goals:
        if g.status in ("paused", "archived"):
            continue
        if g.is_auto_tracked and g.goal_type != "custom":
            live = await _measure_live_metric(db, user_id, g)
            if live is not None and abs(live - float(g.current_value)) > 0.001:
                g.current_value = live
                pct = compute_goal_progress(g.starting_value, g.target_value, live, lower_is_better=g.lower_is_better)
                db.add(UserGoalProgress(goal_id=g.id, user_id=user_id, recorded_value=live, progress_pct=pct, source="auto_sync"))
                changed = True
        pct = compute_goal_progress(g.starting_value, g.target_value, g.current_value, lower_is_better=g.lower_is_better)
        new_status = _derive_status(g, pct, now)
        if new_status != g.status:
            g.status = new_status
            if new_status == "completed" and g.completed_at is None:
                g.completed_at = now
            changed = True
    if changed:
        await db.commit()
    return goals


async def list_goals(db: AsyncSession, *, user_id: uuid.UUID) -> list[dict]:
    goals = await sync_user_goals(db, user_id=user_id)
    sk_map, r_map = await _load_maps(db)
    goals.sort(key=lambda x: (x.status == "archived", x.status == "completed", x.created_at or _utc_now()))
    return [_serialize_goal(g, sk_map, r_map) for g in goals]


async def create_goal(db: AsyncSession, *, user: User, data: dict) -> dict:
    gt = data["goal_type"]
    if gt not in ALLOWED_GOAL_TYPES:
        raise HTTPException(status_code=400, detail=f"Unsupported goal_type '{gt}'.")

    target_mode = str(data.get("target_mode") or "absolute").lower()
    raw_start = float(data.get("starting_value") or 0.0)
    raw_target = float(data["target_value"])

    raw_auto = data.get("is_auto_tracked")
    is_auto = (gt not in ("custom", "project_completed", "learning_hours")) if raw_auto is None else bool(raw_auto)

    # Probe live metric first so 'additional' mode anchors cleanly to real baseline
    probe_goal = UserGoal(
        user_id=user.id,
        role_id=data.get("role_id"),
        skill_id=data.get("skill_id"),
        title=data["title"].strip()[:200],
        goal_type=gt,
        starting_value=raw_start,
        target_value=raw_target,
        current_value=raw_start,
        is_auto_tracked=is_auto,
    )
    live_baseline: Optional[float] = None
    if probe_goal.is_auto_tracked and gt != "custom":
        live_baseline = await _measure_live_metric(db, user.id, probe_goal)

    if target_mode == "additional":
        base = live_baseline if live_baseline is not None else raw_start
        start_val = base
        target_val = base + max(0.01, raw_target)
        current_val = base
    else:
        start_val = live_baseline if (live_baseline is not None and raw_start == 0.0 and gt in ("assessments_completed", "interviews_completed", "verified_skills", "roadmap_milestones")) else raw_start
        target_val = raw_target
        current_val = live_baseline if live_baseline is not None else raw_start

    g = UserGoal(
        user_id=user.id,
        role_id=data.get("role_id"),
        skill_id=data.get("skill_id"),
        title=data["title"].strip()[:200],
        description=data.get("description"),
        goal_type=gt,
        starting_value=start_val,
        target_value=target_val,
        current_value=current_val,
        unit=data.get("unit") or ("percent" if "score" in gt or "proficiency" in gt or "accuracy" in gt or "readiness" in gt else "count"),
        lower_is_better=bool(data.get("lower_is_better", False)),
        is_auto_tracked=probe_goal.is_auto_tracked,
        priority=data.get("priority") or "medium",
        start_date=data.get("start_date") or _utc_now(),
        deadline=data.get("deadline"),
        metadata_json={"target_mode": target_mode},
    )
    pct = compute_goal_progress(g.starting_value, g.target_value, g.current_value, lower_is_better=g.lower_is_better)
    g.status = _derive_status(g, pct, _utc_now())
    if g.status == "completed":
        g.completed_at = _utc_now()
    db.add(g)
    await db.flush()
    db.add(UserGoalProgress(goal_id=g.id, user_id=user.id, recorded_value=g.current_value, progress_pct=pct, source="created"))
    await db.commit()
    await db.refresh(g)
    sk_map, r_map = await _load_maps(db)
    return _serialize_goal(g, sk_map, r_map)


async def get_goal(db: AsyncSession, *, user_id: uuid.UUID, goal_id: uuid.UUID) -> dict:
    g = (await db.execute(select(UserGoal).where(UserGoal.id == goal_id, UserGoal.user_id == user_id))).scalar_one_or_none()
    if g is None:
        raise HTTPException(status_code=404, detail="Goal not found.")
    sk_map, r_map = await _load_maps(db)
    return _serialize_goal(g, sk_map, r_map)


async def update_goal(db: AsyncSession, *, user_id: uuid.UUID, goal_id: uuid.UUID, data: dict) -> dict:
    g = (await db.execute(select(UserGoal).where(UserGoal.id == goal_id, UserGoal.user_id == user_id))).scalar_one_or_none()
    if g is None:
        raise HTTPException(status_code=404, detail="Goal not found.")
    for field in ("title", "description", "priority", "deadline"):
        if field in data and data[field] is not None:
            setattr(g, field, data[field])
    if "target_value" in data and data["target_value"] is not None:
        g.target_value = float(data["target_value"])
    if "current_value" in data and data["current_value"] is not None:
        if g.is_auto_tracked and g.goal_type != "custom":
            raise HTTPException(status_code=400, detail="Auto-tracked evidence-based goals cannot be manually overwritten.")
        g.current_value = float(data["current_value"])
    if "status" in data and data["status"] in ("paused", "archived", "on_track"):
        g.status = data["status"]
    pct = compute_goal_progress(g.starting_value, g.target_value, g.current_value, lower_is_better=g.lower_is_better)
    if g.status not in ("paused", "archived"):
        g.status = _derive_status(g, pct, _utc_now())
    if g.status == "completed" and g.completed_at is None:
        g.completed_at = _utc_now()
    db.add(UserGoalProgress(goal_id=g.id, user_id=user_id, recorded_value=g.current_value, progress_pct=pct, source="update"))
    await db.commit()
    await db.refresh(g)
    sk_map, r_map = await _load_maps(db)
    return _serialize_goal(g, sk_map, r_map)


async def delete_goal(db: AsyncSession, *, user_id: uuid.UUID, goal_id: uuid.UUID) -> dict:
    g = (await db.execute(select(UserGoal).where(UserGoal.id == goal_id, UserGoal.user_id == user_id))).scalar_one_or_none()
    if g is None:
        raise HTTPException(status_code=404, detail="Goal not found.")
    await db.delete(g)
    await db.commit()
    return {"id": str(goal_id), "deleted": True}


async def get_goal_history(db: AsyncSession, *, user_id: uuid.UUID, goal_id: uuid.UUID) -> list[dict]:
    await get_goal(db, user_id=user_id, goal_id=goal_id)
    rows = (
        await db.execute(
            select(UserGoalProgress)
            .where(UserGoalProgress.goal_id == goal_id, UserGoalProgress.user_id == user_id)
            .order_by(UserGoalProgress.created_at.asc())
        )
    ).scalars().all()
    return [
        {
            "id": str(r.id),
            "recorded_value": round(float(r.recorded_value), 2),
            "progress_pct": round(float(r.progress_pct), 2),
            "source": r.source,
            "note": r.note,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]
