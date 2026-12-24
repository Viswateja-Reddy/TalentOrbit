"""Deterministic, AI-optional personalized improvement plan service (Phase 10.3, Improvement 10)."""

from typing import Optional
import uuid

from fastapi import HTTPException
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from models.interview import Interview
from models.interview_extensions import (
    InterviewImprovementActivity,
    InterviewImprovementPlan,
)
from models.knowledge import LearningResource
from models.user import User
from services.interview_weakness_service import analyze_interview_weaknesses
from utils.interview_timer import utc_now


def _serialize_plan(plan: InterviewImprovementPlan) -> dict:
    acts = sorted(plan.activities or [], key=lambda a: (a.day_number, a.created_at))
    done = sum(1 for a in acts if a.is_completed)
    return {
        "id": str(plan.id),
        "interview_id": str(plan.interview_id) if plan.interview_id else None,
        "title": plan.title,
        "duration_days": plan.duration_days,
        "daily_minutes": plan.daily_minutes,
        "status": plan.status,
        "summary": plan.summary,
        "prioritized_skills": plan.prioritized_skills or [],
        "total_activities": len(acts),
        "completed_activities": done,
        "progress_pct": round((done / len(acts)) * 100.0, 1) if acts else 0.0,
        "activities": [
            {
                "id": str(a.id),
                "day_number": a.day_number,
                "skill_name": a.skill_name,
                "topic": a.topic,
                "activity_type": a.activity_type,
                "title": a.title,
                "description": a.description,
                "estimated_minutes": a.estimated_minutes,
                "resource_title": a.resource_title,
                "resource_url": a.resource_url,
                "is_completed": a.is_completed,
                "completed_at": a.completed_at.isoformat() if a.completed_at else None,
            }
            for a in acts
        ],
        "created_at": plan.created_at.isoformat() if plan.created_at else None,
    }


async def generate_improvement_plan(
    db: AsyncSession,
    *,
    user: User,
    interview_id: Optional[uuid.UUID] = None,
    duration_days: int = 7,
    daily_minutes: int = 60,
) -> dict:
    if duration_days not in {3, 7, 14, 30}:
        raise HTTPException(status_code=400, detail="Duration must be 3, 7, 14, or 30 days.")
    daily_minutes = max(20, min(240, int(daily_minutes)))

    if interview_id is not None:
        iv = (
            await db.execute(
                select(Interview).where(Interview.id == interview_id, Interview.user_id == user.id)
            )
        ).scalar_one_or_none()
        if iv is None:
            raise HTTPException(status_code=404, detail="Interview not found.")

    weak_data = await analyze_interview_weaknesses(db, user_id=user.id)
    prioritized = [
        w for w in weak_data["weaknesses"]
        if w["priority"] in {"critical", "high", "medium", "insufficient_evidence"}
    ][:5]
    if not prioritized:
        prioritized = [
            {
                "skill_name": "Core Technical Depth",
                "priority": "medium",
                "average_score": None,
                "recurring_missing_concepts": ["System trade-offs", "Edge-case reasoning"],
                "recommended_action": "Practice structured explanations with concrete examples.",
            }
        ]

    # Fetch real curated learning resources
    resources = (await db.execute(select(LearningResource).limit(120))).scalars().all()
    res_by_skill: dict[str, LearningResource] = {}
    for res in resources:
        key = (res.title or "").lower()
        for p in prioritized:
            sk_l = p["skill_name"].lower()
            if sk_l in key or (res.description and sk_l in res.description.lower()):
                res_by_skill.setdefault(sk_l, res)

    plan = InterviewImprovementPlan(
        user_id=user.id,
        interview_id=interview_id,
        title=f"{duration_days}-Day Personalized Interview Improvement Plan",
        duration_days=duration_days,
        daily_minutes=daily_minutes,
        status="active",
        summary=(
            f"Built deterministically from your evaluated interview evidence targeting "
            f"{', '.join(p['skill_name'] for p in prioritized[:3])} ({daily_minutes} min/day)."
        ),
        prioritized_skills=prioritized,
        config_snapshot={"duration_days": duration_days, "daily_minutes": daily_minutes},
    )
    db.add(plan)
    await db.flush()

    act_templates = [
        ("study", "Core concept review", "Review foundational concepts and close missing gaps"),
        ("practice", "Hands-on exercise", "Write a short working example and explain every trade-off aloud"),
        ("assessment", "Quick self-check quiz", "Take a targeted TalentOrbit practice assessment on this skill"),
        ("interview", "Targeted mock question", "Answer 2 open-ended questions using structured reasoning"),
    ]

    for day in range(1, duration_days + 1):
        target = prioritized[(day - 1) % len(prioritized)]
        sk = target["skill_name"]
        concepts = target.get("recurring_missing_concepts") or []
        focus_topic = concepts[(day - 1) % len(concepts)] if concepts else f"{sk} fundamentals"
        matched_res = res_by_skill.get(sk.lower())

        if day == duration_days:
            db.add(
                InterviewImprovementActivity(
                    plan_id=plan.id,
                    day_number=day,
                    skill_name=sk,
                    topic="Reassessment checkpoint",
                    activity_type="reassessment",
                    title="Reassessment: Full Targeted Mock Interview",
                    description="Complete a fresh mock interview covering your prioritized weak skills and compare scores.",
                    estimated_minutes=daily_minutes,
                )
            )
            continue

        atype, label, desc_txt = act_templates[(day - 1) % len(act_templates)]
        study_mins = max(15, daily_minutes // 2)
        db.add(
            InterviewImprovementActivity(
                plan_id=plan.id,
                day_number=day,
                skill_name=sk,
                topic=focus_topic,
                activity_type=atype,
                title=f"{sk} — {label}",
                description=f"{desc_txt} focusing on: {focus_topic}.",
                estimated_minutes=study_mins,
                resource_title=matched_res.title if matched_res else None,
                resource_url=matched_res.url if matched_res else None,
            )
        )
        db.add(
            InterviewImprovementActivity(
                plan_id=plan.id,
                day_number=day,
                skill_name=sk,
                topic=focus_topic,
                activity_type="revision",
                title=f"Spaced reflection & STAR/technical note on {sk}",
                description="Summarize key takeaways, trade-offs, and one concrete example in your Saved Questions notes.",
                estimated_minutes=max(10, daily_minutes - study_mins),
            )
        )

    await db.commit()
    loaded = (
        await db.execute(
            select(InterviewImprovementPlan)
            .options(selectinload(InterviewImprovementPlan.activities))
            .where(InterviewImprovementPlan.id == plan.id)
        )
    ).scalar_one()
    return _serialize_plan(loaded)


async def list_improvement_plans(db: AsyncSession, *, user_id: uuid.UUID) -> list[dict]:
    rows = (
        await db.execute(
            select(InterviewImprovementPlan)
            .options(selectinload(InterviewImprovementPlan.activities))
            .where(InterviewImprovementPlan.user_id == user_id)
            .order_by(desc(InterviewImprovementPlan.created_at))
        )
    ).scalars().all()
    return [_serialize_plan(p) for p in rows]


async def toggle_improvement_activity(
    db: AsyncSession, *, user_id: uuid.UUID, activity_id: uuid.UUID, is_completed: bool
) -> dict:
    row = (
        await db.execute(
            select(InterviewImprovementActivity)
            .join(InterviewImprovementPlan, InterviewImprovementPlan.id == InterviewImprovementActivity.plan_id)
            .where(
                InterviewImprovementActivity.id == activity_id,
                InterviewImprovementPlan.user_id == user_id,
            )
        )
    ).scalar_one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="Improvement activity not found.")
    row.is_completed = is_completed
    row.completed_at = utc_now() if is_completed else None
    await db.commit()
    return {"id": str(row.id), "is_completed": row.is_completed}
