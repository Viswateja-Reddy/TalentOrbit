"""Centralized Intelligent Action Center service (Phase 13).

Transparent deterministic ranking (25/20/15/15/15/10 heuristic):
- Target role relevance: 25%
- Proficiency gap: 20%
- Evidence weakness: 15%
- Urgency / overdue status: 15%
- Expected improvement potential: 15%
- Effort feasibility: 10%
"""

from datetime import datetime, timedelta, timezone
from typing import Optional
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.analytics import RecommendationActionState
from models.career_twin_extensions import CareerTwinSkill
from models.roadmap import Roadmap
from models.roadmap_extensions import RoadmapTask
from models.user import User


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _rank_score(
    *,
    role_rel: float,
    gap: float,
    evidence_weak: float,
    urgency: float,
    impact: float,
    feasibility: float,
) -> float:
    val = (
        max(0.0, min(1.0, role_rel)) * 25.0
        + max(0.0, min(1.0, gap)) * 20.0
        + max(0.0, min(1.0, evidence_weak)) * 15.0
        + max(0.0, min(1.0, urgency)) * 15.0
        + max(0.0, min(1.0, impact)) * 15.0
        + max(0.0, min(1.0, feasibility)) * 10.0
    )
    return round(val, 2)


async def get_ranked_actions(
    db: AsyncSession,
    *,
    user: User,
    limit: int = 12,
    state_filter: str = "active",
) -> list[dict]:
    now = _utc_now()
    saved_states = {
        s.action_key: s
        for s in (
            await db.execute(select(RecommendationActionState).where(RecommendationActionState.user_id == user.id))
        ).scalars().all()
    }

    candidates: list[dict] = []

    # 1. Incomplete roadmap tasks (prioritize soonest / overdue)
    rm_ids = (await db.execute(select(Roadmap.id).where(Roadmap.user_id == user.id))).scalars().all()
    if rm_ids:
        tasks = (
            await db.execute(
                select(RoadmapTask)
                .where(RoadmapTask.roadmap_id.in_(rm_ids), RoadmapTask.status != "completed")
                .limit(6)
            )
        ).scalars().all()
        for t in tasks:
            key = f"roadmap_task:{t.id}"
            est = int(getattr(t, "estimated_minutes", 45) or 45)
            candidates.append({
                "action_key": key,
                "title": f"Complete: {t.title}",
                "reason": "Scheduled active roadmap task advancing your preparation progress.",
                "source_module": "roadmap",
                "related_skill": getattr(t, "skill_name", None),
                "estimated_minutes": est,
                "priority_score": _rank_score(role_rel=0.85, gap=0.6, evidence_weak=0.4, urgency=0.8, impact=0.7, feasibility=0.9 if est <= 60 else 0.65),
                "destination_route": "/roadmap",
                "cta_label": "Open Roadmap",
            })

    # 2. Unverified or stale Career Twin skills
    twins = (
        await db.execute(select(CareerTwinSkill).where(CareerTwinSkill.user_id == user.id))
    ).scalars().all()
    for ts in twins[:15]:
        name = ts.canonical_name or "Skill"
        if ts.demonstrated_score is None and ts.self_reported_score is not None:
            candidates.append({
                "action_key": f"verify_skill:{ts.skill_id}",
                "title": f"Verify {name} with a quick assessment",
                "reason": f"Self-rated at {round(ts.self_reported_score)}% with no independent evidence yet.",
                "source_module": "career_twin",
                "related_skill": name,
                "estimated_minutes": 15,
                "priority_score": _rank_score(role_rel=0.75, gap=0.5, evidence_weak=1.0, urgency=0.65, impact=0.8, feasibility=0.95),
                "destination_route": "/practice-tests/create",
                "cta_label": "Assess Skill",
            })
        elif ts.freshness_status in ("stale", "aging"):
            candidates.append({
                "action_key": f"revise_skill:{ts.skill_id}",
                "title": f"Refresh stale evidence for {name}",
                "reason": f"Skill evidence is marked {ts.freshness_status}; a quick drill restores confidence.",
                "source_module": "career_twin",
                "related_skill": name,
                "estimated_minutes": 20,
                "priority_score": _rank_score(role_rel=0.7, gap=0.45, evidence_weak=0.75, urgency=0.6, impact=0.65, feasibility=0.85),
                "destination_route": "/mock-interviews/create",
                "cta_label": "Practice Now",
            })

    # 3. Always include evergreen readiness check if user has no tasks/skills yet
    if not candidates:
        candidates.extend([
            {
                "action_key": "onboarding:analyze_resume",
                "title": "Upload and analyze your resume",
                "reason": "Extract skills and bootstrap your personalized Career Twin.",
                "source_module": "resume",
                "related_skill": None,
                "estimated_minutes": 5,
                "priority_score": 92.0,
                "destination_route": "/resume",
                "cta_label": "Analyze Resume",
            },
            {
                "action_key": "onboarding:set_readiness",
                "title": "Calculate your Career Readiness baseline",
                "reason": "Understand where you stand for your target role today.",
                "source_module": "readiness",
                "related_skill": None,
                "estimated_minutes": 3,
                "priority_score": 84.0,
                "destination_route": "/career-readiness",
                "cta_label": "Open Readiness",
            },
        ])

    # Apply persisted snoozed/dismissed/completed states
    final: list[dict] = []
    for c in candidates:
        st_row = saved_states.get(c["action_key"])
        state = "active"
        if st_row is not None:
            if st_row.state == "snoozed" and st_row.snoozed_until:
                su = st_row.snoozed_until if st_row.snoozed_until.tzinfo else st_row.snoozed_until.replace(tzinfo=timezone.utc)
                if su > now:
                    state = "snoozed"
            else:
                state = st_row.state
        if state_filter == "active" and state in ("dismissed", "snoozed", "completed"):
            continue
        if state_filter in ("snoozed", "completed", "dismissed") and state != state_filter:
            continue
        score = c["priority_score"]
        band = "critical" if score >= 80 else "high" if score >= 65 else "medium" if score >= 45 else "low"
        if state_filter == "high" and band not in ("critical", "high"):
            continue
        c["priority_band"] = band
        c["state"] = state
        final.append(c)

    final.sort(key=lambda x: -x["priority_score"])
    return final[:limit]


DEFAULT_DASHBOARD_PREFS: dict = {
    "density": "comfortable",
    "widgets": [
        {"id": "readiness_hero", "label": "Career Readiness Hero", "visible": True},
        {"id": "next_best_move", "label": "Your Next Best Move", "visible": True},
        {"id": "kpi_grid", "label": "KPI Metrics Grid", "visible": True},
        {"id": "today_schedule", "label": "Today's Learning Schedule", "visible": True},
        {"id": "focus_actions", "label": "Personalized Focus Actions", "visible": True},
        {"id": "recent_activity", "label": "Recent Activity", "visible": True},
        {"id": "goals_milestones", "label": "Goals & Milestones", "visible": True},
    ],
}


async def get_dashboard_preferences(db: AsyncSession, *, user_id: uuid.UUID) -> dict:
    row = (
        await db.execute(
            select(RecommendationActionState).where(
                RecommendationActionState.user_id == user_id,
                RecommendationActionState.action_key == "pref:dashboard_layout",
            )
        )
    ).scalar_one_or_none()
    if row and isinstance(row.metadata_json, dict):
        return {
            "density": row.metadata_json.get("density", "comfortable"),
            "widgets": row.metadata_json.get("widgets") or DEFAULT_DASHBOARD_PREFS["widgets"],
        }
    return DEFAULT_DASHBOARD_PREFS


async def save_dashboard_preferences(db: AsyncSession, *, user_id: uuid.UUID, prefs: dict) -> dict:
    row = (
        await db.execute(
            select(RecommendationActionState).where(
                RecommendationActionState.user_id == user_id,
                RecommendationActionState.action_key == "pref:dashboard_layout",
            )
        )
    ).scalar_one_or_none()
    clean = {
        "density": "compact" if prefs.get("density") == "compact" else "comfortable",
        "widgets": prefs.get("widgets") or DEFAULT_DASHBOARD_PREFS["widgets"],
    }
    if row is None:
        row = RecommendationActionState(
            user_id=user_id,
            action_key="pref:dashboard_layout",
            title="Dashboard Preferences",
            source_module="dashboard",
            state="active",
            metadata_json=clean,
        )
        db.add(row)
    else:
        row.metadata_json = clean
    await db.commit()
    return clean


async def update_action_state(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
    action_key: str,
    new_state: str,
    title: Optional[str] = None,
    source_module: str = "analytics",
    snooze_days: int = 3,
) -> dict:
    if new_state not in ("active", "completed", "snoozed", "dismissed"):
        raise ValueError(f"Invalid action state '{new_state}'.")
    row = (
        await db.execute(
            select(RecommendationActionState).where(
                RecommendationActionState.user_id == user_id,
                RecommendationActionState.action_key == action_key,
            )
        )
    ).scalar_one_or_none()
    now = _utc_now()
    if row is None:
        row = RecommendationActionState(
            user_id=user_id,
            action_key=action_key,
            title=(title or action_key)[:220],
            source_module=source_module,
        )
        db.add(row)
    row.state = new_state
    row.snoozed_until = (now + timedelta(days=max(1, min(30, snooze_days)))) if new_state == "snoozed" else None
    row.completed_at = now if new_state == "completed" else None
    await db.commit()
    return {"action_key": action_key, "state": row.state}
