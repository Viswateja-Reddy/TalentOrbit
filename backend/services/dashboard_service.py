"""Centralized Phase 13 Dashboard service (Bento Command Center)."""

from datetime import datetime, timezone
from typing import Any, Optional
import uuid

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from models.roadmap import Roadmap
from models.roadmap_extensions import RoadmapMilestone, RoadmapTask
from models.user import User
from services.action_center_service import get_ranked_actions
from services.analytics_service import get_analytics_overview, get_unified_timeline
from services.goal_service import list_goals


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


async def get_today_schedule(db: AsyncSession, *, user: User, limit: int = 8) -> dict[str, Any]:
    rm_ids = (await db.execute(select(Roadmap.id).where(Roadmap.user_id == user.id))).scalars().all()
    if not rm_ids:
        return {"has_roadmap": False, "tasks": [], "completed_today": 0, "remaining_minutes": 0}

    tasks = (
        await db.execute(
            select(RoadmapTask)
            .where(RoadmapTask.roadmap_id.in_(rm_ids))
            .order_by(RoadmapTask.status == "completed", RoadmapTask.week_number.asc())
            .limit(limit * 2)
        )
    ).scalars().all()

    now = _utc_now()
    items = []
    remaining_min = 0
    done_cnt = 0
    for t in tasks[:limit]:
        is_done = getattr(t, "status", "") == "completed"
        est = int(getattr(t, "estimated_minutes", 45) or 45)
        due = getattr(t, "due_date", None)
        is_overdue = bool(not is_done and due and (due if due.tzinfo else due.replace(tzinfo=timezone.utc)) < now)
        if is_done:
            done_cnt += 1
        else:
            remaining_min += est
        items.append({
            "id": str(t.id),
            "roadmap_id": str(t.roadmap_id),
            "title": t.title,
            "skill_name": getattr(t, "skill_name", None),
            "activity_type": getattr(t, "activity_type", None) or "learn",
            "estimated_minutes": est,
            "status": getattr(t, "status", "pending"),
            "is_overdue": is_overdue,
            "week_number": getattr(t, "week_number", None),
        })

    return {
        "has_roadmap": True,
        "tasks": items,
        "completed_count": done_cnt,
        "remaining_minutes": remaining_min,
    }


async def get_dashboard_overview(
    db: AsyncSession,
    *,
    user: User,
    role_id: Optional[uuid.UUID] = None,
    company_id: Optional[uuid.UUID] = None,
) -> dict[str, Any]:
    analytics = await get_analytics_overview(db, user=user, role_id=role_id, company_id=company_id, range_key="30d")
    today = await get_today_schedule(db, user=user, limit=6)
    actions = await get_ranked_actions(db, user=user, limit=6)
    activity = await get_unified_timeline(db, user=user, limit=8)
    goals = await list_goals(db, user_id=user.id)

    rm_ids = (await db.execute(select(Roadmap.id).where(Roadmap.user_id == user.id))).scalars().all()
    milestones = []
    if rm_ids:
        ms = (
            await db.execute(
                select(RoadmapMilestone)
                .where(RoadmapMilestone.roadmap_id.in_(rm_ids))
                .order_by(RoadmapMilestone.status == "completed")
                .limit(4)
            )
        ).scalars().all()
        milestones = [
            {"id": str(m.id), "title": m.title, "status": m.status, "target_week": getattr(m, "target_week", None)}
            for m in ms
        ]

    last_activity_at = activity[0]["timestamp"] if activity else None
    return {
        "generated_at": _utc_now().isoformat(),
        "last_activity_at": last_activity_at,
        "user": {
            "id": str(user.id),
            "full_name": user.full_name,
            "target_role_id": str(user.target_role_id) if user.target_role_id else None,
        },
        "role_title": analytics["role_title"],
        "readiness": analytics["readiness"],
        "readiness_delta": analytics["readiness_delta"],
        "readiness_history": analytics["readiness_history"][-8:],
        "kpis": analytics["kpis"],
        "today_schedule": today,
        "focus_actions": actions,
        "recent_activity": activity,
        "upcoming_milestones": milestones,
        "active_goals": [g for g in goals if g["status"] not in ("archived", "completed")][:4],
    }
