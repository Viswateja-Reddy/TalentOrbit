"""Roadmap persistence, progress tracking, adaptive regeneration, and lifecycle service."""

from datetime import date, datetime, timezone
import uuid

from fastapi import HTTPException
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ai.agents.roadmap_agent import RoadmapAgent
from models.knowledge import LearningResource
from models.roadmap import Roadmap, RoadmapProgress, RoadmapTopic
from models.roadmap_extensions import RoadmapMilestone, RoadmapTask, RoadmapVersion
from models.skill_gap import SkillGapAnalysis
from models.user import User
from schemas.roadmap import (
    RoadmapAdaptPreviewResponse,
    RoadmapAdaptRequest,
    RoadmapDetailResponse,
    RoadmapListItem,
    RoadmapMilestoneResponse,
    RoadmapOptionsResponse,
    RoadmapPreviewResponse,
    RoadmapProgressSummary,
    RoadmapScheduleConfig,
    RoadmapTaskResponse,
    RoadmapTaskUpdateRequest,
    RoadmapWeekResponse,
)
from services.roadmap_scheduling_service import build_deterministic_plan
from utils.workload_estimator import (
    compute_capacity_minutes,
    compute_effort_weighted_progress,
    compute_end_date_for_weeks,
    compute_study_dates,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


async def _load_catalog_resources(db: AsyncSession) -> list[dict]:
    rows = (await db.execute(select(LearningResource))).scalars().all()
    return [
        {
            "title": r.title,
            "provider": r.provider,
            "url": r.url,
            "description": r.description,
            "skill_ids": list(r.skill_ids or []),
            "role_ids": list(r.role_ids or []),
            "resource_type": r.resource_type,
            "difficulty": r.difficulty,
            "access_type": r.access_type,
            "verification_status": r.verification_status,
        }
        for r in rows
    ]


async def _get_owned_analysis(db: AsyncSession, user: User, analysis_id: uuid.UUID) -> SkillGapAnalysis:
    row = (
        await db.execute(
            select(SkillGapAnalysis)
            .options(selectinload(SkillGapAnalysis.role), selectinload(SkillGapAnalysis.company))
            .where(SkillGapAnalysis.id == analysis_id, SkillGapAnalysis.user_id == user.id)
        )
    ).scalar_one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="Selected skill gap analysis was not found.")
    return row


async def _get_owned_roadmap(db: AsyncSession, user: User, roadmap_id: uuid.UUID) -> Roadmap:
    row = (
        await db.execute(
            select(Roadmap)
            .options(
                selectinload(Roadmap.role),
                selectinload(Roadmap.company),
                selectinload(Roadmap.topics).selectinload(RoadmapTopic.progress),
            )
            .where(Roadmap.id == roadmap_id, Roadmap.user_id == user.id)
        )
    ).scalar_one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="Roadmap not found.")
    return row


async def get_roadmap_options(db: AsyncSession, user: User) -> RoadmapOptionsResponse:
    from core.config import settings

    rows = (
        await db.execute(
            select(SkillGapAnalysis)
            .options(selectinload(SkillGapAnalysis.role), selectinload(SkillGapAnalysis.company))
            .where(SkillGapAnalysis.user_id == user.id)
            .order_by(desc(SkillGapAnalysis.created_at))
            .limit(20)
        )
    ).scalars().all()
    analyses = []
    for a in rows:
        d = a.analysis_details or {}
        summary = d.get("summary") or {}
        analyses.append(
            {
                "analysis_id": str(a.id),
                "target_role": a.role.title if a.role else "Career Role",
                "target_company": a.company.name if a.company else None,
                "skill_alignment": d.get("skill_alignment"),
                "missing_skills_count": int(summary.get("missing_skills", 0)) + int(summary.get("recorded_zero_skills", 0)),
                "underdeveloped_skills_count": int(summary.get("underdeveloped_skills", 0)),
                "created_at": a.created_at.isoformat(),
            }
        )
    return RoadmapOptionsResponse(
        analyses=analyses,
        pace_options=["relaxed", "balanced", "intensive"],
        preference_options=["balanced", "theory", "practical", "project"],
        resource_options=["free", "all", "documentation", "video", "course", "mixed"],
        ai_enrichment_available=settings.has_groq_api_key,
    )


async def preview_roadmap(
    db: AsyncSession,
    user: User,
    config: RoadmapScheduleConfig,
) -> RoadmapPreviewResponse:
    analysis = await _get_owned_analysis(db, user, config.analysis_id)
    d = analysis.analysis_details or {}
    resources = await _load_catalog_resources(db)
    plan = build_deterministic_plan(
        config=config,
        role_title=analysis.role.title if analysis.role else "Career Role",
        company_name=analysis.company.name if analysis.company else None,
        skill_evaluations=list(d.get("skills") or []),
        catalog_resources=resources,
    )
    return RoadmapPreviewResponse(
        start_date=config.start_date,
        target_end_date=plan["target_end_date"],
        duration_weeks=plan["duration_weeks"],
        available_study_days=plan["available_study_days"],
        total_available_minutes=plan["total_available_minutes"],
        buffer_minutes=plan["buffer_minutes"],
        usable_minutes=plan["usable_minutes"],
        estimated_required_minutes=plan["estimated_required_minutes"],
        shortfall_minutes=plan["shortfall_minutes"],
        feasible=plan["feasible"],
        topics_count=len(plan["topics"]),
        deferred_topics=plan["deferred_topics"],
        warnings=plan["warnings"],
    )


async def generate_roadmap(
    db: AsyncSession,
    user: User,
    config: RoadmapScheduleConfig,
) -> RoadmapDetailResponse:
    analysis = await _get_owned_analysis(db, user, config.analysis_id)
    d = analysis.analysis_details or {}
    resources = await _load_catalog_resources(db)
    role_title = analysis.role.title if analysis.role else "Career Role"
    company_name = analysis.company.name if analysis.company else None

    agent = RoadmapAgent()
    res = await agent.run(
        {
            "config": config,
            "role_title": role_title,
            "company_name": company_name,
            "skill_evaluations": list(d.get("skills") or []),
            "catalog_resources": resources,
        }
    )
    plan = res.data

    # Pause any currently active roadmap safely rather than deleting it
    existing_active = (
        await db.execute(
            select(Roadmap).where(Roadmap.user_id == user.id, Roadmap.status == "active")
        )
    ).scalars().all()
    for active in existing_active:
        active.status = "paused"

    meta = {
        "source_analysis_id": str(analysis.id),
        "daily_minutes": config.daily_minutes,
        "study_days": list(config.study_days),
        "learning_pace": config.learning_pace,
        "learning_preference": config.learning_preference,
        "resource_preference": config.resource_preference,
        "timezone": config.timezone,
        "available_study_days": plan["available_study_days"],
        "total_available_minutes": plan["total_available_minutes"],
        "scheduled_minutes": plan["scheduled_minutes"],
        "buffer_minutes": plan["buffer_minutes"],
        "deferred_topics": plan["deferred_topics"],
        "warnings": plan["warnings"],
        "ai_enrichment_status": plan["ai_enrichment_status"],
        "ai_summary": plan["ai_summary"],
        "weeks_meta": [
            {
                "week_number": w["week_number"],
                "title": w["title"],
                "objective": w["objective"],
                "target_skills": w["target_skills"],
                "start_date": w["start_date"].isoformat(),
                "end_date": w["end_date"].isoformat(),
            }
            for w in plan["weeks"]
        ],
        "current_version": 1,
    }

    roadmap = Roadmap(
        user_id=user.id,
        company_id=analysis.company_id,
        role_id=analysis.role_id,
        title=f"{role_title}" + (f" — {company_name}" if company_name else "") + " Roadmap",
        total_weeks=plan["duration_weeks"],
        current_week=1,
        start_date=config.start_date,
        target_end_date=plan["target_end_date"],
        status="active",
        generation_metadata=meta,
    )
    db.add(roadmap)
    await db.flush()

    topic_map: dict[str, RoadmapTopic] = {}
    for order_idx, pt in enumerate(plan["topics"]):
        topic_row = RoadmapTopic(
            roadmap_id=roadmap.id,
            skill_id=uuid.UUID(pt["skill_id"]) if pt.get("skill_id") else None,
            week_number=1,
            topic_title=pt["title"],
            description=pt["description"],
            learning_resources=pt["resources"],
            estimated_hours=round(pt["estimated_minutes"] / 60.0, 2),
            display_order=order_idx,
        )
        db.add(topic_row)
        await db.flush()
        db.add(RoadmapProgress(roadmap_topic_id=topic_row.id, completed=False, completed_at=None))
        topic_map[pt["topic_key"]] = topic_row

    # Track first week assigned to each topic
    for task_def in plan["tasks"]:
        t_row = topic_map.get(task_def["topic_key"])
        if t_row is None:
            continue
        if t_row.week_number == 1 and task_def["week_number"] > 1:
            t_row.week_number = task_def["week_number"]
        db.add(
            RoadmapTask(
                roadmap_id=roadmap.id,
                roadmap_topic_id=t_row.id,
                skill_id=uuid.UUID(task_def["skill_id"]) if task_def.get("skill_id") else None,
                stable_key=task_def["stable_key"],
                week_number=task_def["week_number"],
                scheduled_date=task_def["scheduled_date"],
                title=task_def["title"],
                description=task_def["description"],
                learning_objective=task_def["learning_objective"],
                task_type=task_def["task_type"],
                difficulty=task_def["difficulty"],
                duration_minutes=task_def["duration_minutes"],
                priority=task_def["priority"],
                is_required=task_def["is_required"],
                completion_criteria=task_def["completion_criteria"],
                resources_json=task_def["resources"],
                status="pending",
            )
        )

    for ms in plan["milestones"]:
        db.add(
            RoadmapMilestone(
                roadmap_id=roadmap.id,
                milestone_key=ms["milestone_key"],
                title=ms["title"],
                description=ms["description"],
                milestone_type=ms["milestone_type"],
                week_number=ms["week_number"],
                target_date=ms["target_date"],
                related_skills=ms["related_skills"],
                required_task_keys=ms["required_task_keys"],
                completion_criteria=ms["completion_criteria"],
                status="pending",
            )
        )

    db.add(
        RoadmapVersion(
            roadmap_id=roadmap.id,
            version_number=1,
            source_analysis_id=analysis.id,
            generation_reason="initial_generation",
            schedule_settings=config.model_dump(mode="json"),
            summary_snapshot={
                "total_tasks": len(plan["tasks"]),
                "scheduled_minutes": plan["scheduled_minutes"],
                "deferred_topics": plan["deferred_topics"],
            },
        )
    )

    await db.commit()
    return await build_roadmap_detail(db, user, roadmap.id)


async def build_roadmap_detail(
    db: AsyncSession,
    user: User,
    roadmap_id: uuid.UUID,
) -> RoadmapDetailResponse:
    roadmap = await _get_owned_roadmap(db, user, roadmap_id)
    tasks = (
        await db.execute(
            select(RoadmapTask)
            .where(RoadmapTask.roadmap_id == roadmap.id)
            .order_by(RoadmapTask.scheduled_date, RoadmapTask.priority)
        )
    ).scalars().all()
    milestones = (
        await db.execute(
            select(RoadmapMilestone)
            .where(RoadmapMilestone.roadmap_id == roadmap.id)
            .order_by(RoadmapMilestone.week_number)
        )
    ).scalars().all()

    meta = roadmap.generation_metadata or {}
    today = date.today()
    topic_by_id = {t.id: t for t in roadmap.topics}

    task_dicts_for_math = [
        {
            "is_required": t.is_required,
            "duration_minutes": t.duration_minutes,
            "status": t.status,
            "actual_minutes_spent": t.actual_minutes_spent,
        }
        for t in tasks
    ]
    math_prog = compute_effort_weighted_progress(task_dicts_for_math)
    overdue_count = sum(
        1 for t in tasks if t.status in ("pending", "in_progress") and t.scheduled_date < today
    )
    completed_topics = sum(1 for t in roadmap.topics if t.progress and t.progress.completed)
    completed_ms = sum(1 for m in milestones if m.status == "completed")

    task_responses: list[RoadmapTaskResponse] = []
    for t in tasks:
        tr = topic_by_id.get(t.roadmap_topic_id)
        is_overdue = t.status in ("pending", "in_progress") and t.scheduled_date < today
        task_responses.append(
            RoadmapTaskResponse(
                id=str(t.id),
                roadmap_topic_id=str(t.roadmap_topic_id),
                stable_key=t.stable_key,
                week_number=t.week_number,
                scheduled_date=t.scheduled_date,
                title=t.title,
                description=t.description,
                learning_objective=t.learning_objective,
                skill_name=tr.topic_title.split(" — ")[0] if tr else None,
                task_type=t.task_type,
                difficulty=t.difficulty,
                duration_minutes=t.duration_minutes,
                priority=t.priority,
                is_required=t.is_required,
                completion_criteria=t.completion_criteria,
                resources=list(t.resources_json or []),
                status=t.status,  # type: ignore[arg-type]
                is_overdue=is_overdue,
                completed_at=t.completed_at,
                actual_minutes_spent=t.actual_minutes_spent,
                notes=t.notes,
                skip_reason=t.skip_reason,
            )
        )

    weeks_meta = {w["week_number"]: w for w in (meta.get("weeks_meta") or [])}
    weeks: list[RoadmapWeekResponse] = []
    for w_num in range(1, roadmap.total_weeks + 1):
        wm = weeks_meta.get(w_num, {})
        w_tasks = [tr for tr in task_responses if tr.week_number == w_num]
        w_planned = sum(tr.duration_minutes for tr in w_tasks if tr.is_required)
        w_done = sum(tr.duration_minutes for tr in w_tasks if tr.is_required and tr.status == "completed")
        w_pct = round(100.0 * w_done / w_planned, 1) if w_planned > 0 else 0.0
        w_status = (
            "completed"
            if w_tasks and w_done == w_planned
            else ("overdue" if any(tr.is_overdue for tr in w_tasks) else ("current" if w_num == roadmap.current_week else "upcoming"))
        )
        w_start = date.fromisoformat(wm["start_date"]) if wm.get("start_date") else (roadmap.start_date or today)
        w_end = date.fromisoformat(wm["end_date"]) if wm.get("end_date") else (roadmap.target_end_date or today)
        weeks.append(
            RoadmapWeekResponse(
                week_number=w_num,
                title=wm.get("title", f"Week {w_num}"),
                start_date=w_start,
                end_date=w_end,
                objective=wm.get("objective", ""),
                target_skills=list(wm.get("target_skills") or []),
                planned_minutes=w_planned,
                completed_minutes=w_done,
                progress_percentage=w_pct,
                status=w_status,
                tasks=w_tasks,
            )
        )

    return RoadmapDetailResponse(
        roadmap_id=str(roadmap.id),
        title=roadmap.title,
        status=roadmap.status,
        target_role_id=str(roadmap.role_id) if roadmap.role_id else None,
        target_role=roadmap.role.title if roadmap.role else None,
        target_company_id=str(roadmap.company_id) if roadmap.company_id else None,
        target_company=roadmap.company.name if roadmap.company else None,
        source_analysis_id=meta.get("source_analysis_id"),
        start_date=roadmap.start_date or today,
        target_end_date=roadmap.target_end_date or today,
        duration_weeks=roadmap.total_weeks,
        current_week=roadmap.current_week,
        daily_minutes=int(meta.get("daily_minutes", 120)),
        study_days=list(meta.get("study_days") or []),
        learning_pace=meta.get("learning_pace", "balanced"),
        learning_preference=meta.get("learning_preference", "balanced"),
        resource_preference=meta.get("resource_preference", "free"),
        timezone=meta.get("timezone", "Asia/Kolkata"),
        available_study_days=int(meta.get("available_study_days", 0)),
        total_available_minutes=int(meta.get("total_available_minutes", 0)),
        scheduled_minutes=int(math_prog["total_planned_minutes"]),
        buffer_minutes=int(meta.get("buffer_minutes", 0)),
        progress=RoadmapProgressSummary(
            total_required_tasks=int(math_prog["total_required_tasks"]),
            completed_required_tasks=int(math_prog["completed_required_tasks"]),
            skipped_tasks=int(math_prog["skipped_tasks"]),
            overdue_tasks=overdue_count,
            total_topics=len(roadmap.topics),
            completed_topics=completed_topics,
            total_milestones=len(milestones),
            completed_milestones=completed_ms,
            total_planned_minutes=int(math_prog["total_planned_minutes"]),
            completed_planned_minutes=int(math_prog["completed_planned_minutes"]),
            actual_logged_minutes=int(math_prog["actual_logged_minutes"]),
            progress_percentage=float(math_prog["progress_percentage"]),
            task_count_percentage=float(math_prog["task_count_percentage"]),
        ),
        weeks=weeks,
        milestones=[
            RoadmapMilestoneResponse(
                id=str(m.id),
                milestone_key=m.milestone_key,
                title=m.title,
                description=m.description,
                milestone_type=m.milestone_type,
                week_number=m.week_number,
                target_date=m.target_date,
                related_skills=list(m.related_skills or []),
                completion_criteria=m.completion_criteria,
                status=m.status,
                completed_at=m.completed_at,
            )
            for m in milestones
        ],
        deferred_topics=list(meta.get("deferred_topics") or []),
        warnings=list(meta.get("warnings") or []),
        ai_enrichment_status=meta.get("ai_enrichment_status", "disabled"),
        ai_summary=meta.get("ai_summary"),
        current_version=int(meta.get("current_version", 1)),
        created_at=roadmap.created_at,
        updated_at=roadmap.updated_at,
    )


async def get_active_roadmap(db: AsyncSession, user: User) -> RoadmapDetailResponse | None:
    row = (
        await db.execute(
            select(Roadmap)
            .where(Roadmap.user_id == user.id, Roadmap.status == "active")
            .order_by(desc(Roadmap.updated_at))
            .limit(1)
        )
    ).scalar_one_or_none()
    if row is None:
        return None
    return await build_roadmap_detail(db, user, row.id)


async def list_roadmaps(
    db: AsyncSession,
    user: User,
    *,
    limit: int = 20,
    offset: int = 0,
) -> list[RoadmapListItem]:
    rows = (
        await db.execute(
            select(Roadmap)
            .options(selectinload(Roadmap.role), selectinload(Roadmap.company))
            .where(Roadmap.user_id == user.id)
            .order_by(desc(Roadmap.created_at))
            .limit(limit)
            .offset(offset)
        )
    ).scalars().all()
    items: list[RoadmapListItem] = []
    for r in rows:
        tasks = (
            await db.execute(select(RoadmapTask).where(RoadmapTask.roadmap_id == r.id))
        ).scalars().all()
        mp = compute_effort_weighted_progress(
            [
                {
                    "is_required": t.is_required,
                    "duration_minutes": t.duration_minutes,
                    "status": t.status,
                    "actual_minutes_spent": t.actual_minutes_spent,
                }
                for t in tasks
            ]
        )
        items.append(
            RoadmapListItem(
                roadmap_id=str(r.id),
                title=r.title,
                status=r.status,
                target_role=r.role.title if r.role else None,
                target_company=r.company.name if r.company else None,
                duration_weeks=r.total_weeks,
                start_date=r.start_date,
                target_end_date=r.target_end_date,
                progress_percentage=float(mp["progress_percentage"]),
                created_at=r.created_at,
            )
        )
    return items


async def update_task(
    db: AsyncSession,
    user: User,
    roadmap_id: uuid.UUID,
    task_id: uuid.UUID,
    payload: RoadmapTaskUpdateRequest,
) -> RoadmapDetailResponse:
    roadmap = await _get_owned_roadmap(db, user, roadmap_id)
    task = (
        await db.execute(
            select(RoadmapTask).where(
                RoadmapTask.id == task_id,
                RoadmapTask.roadmap_id == roadmap.id,
            )
        )
    ).scalar_one_or_none()
    if task is None:
        raise HTTPException(status_code=404, detail="Roadmap task not found.")

    if payload.status is not None:
        if payload.status == "completed":
            if task.status != "completed":
                task.status = "completed"
                task.completed_at = _utcnow()
        else:
            task.status = payload.status
            task.completed_at = None

    if payload.scheduled_date is not None:
        task.scheduled_date = payload.scheduled_date
    if payload.actual_minutes_spent is not None:
        task.actual_minutes_spent = payload.actual_minutes_spent
    if payload.notes is not None:
        task.notes = payload.notes
    if payload.skip_reason is not None:
        task.skip_reason = payload.skip_reason

    await db.flush()

    # Recompute parent topic completion status
    sibling_tasks = (
        await db.execute(
            select(RoadmapTask).where(
                RoadmapTask.roadmap_topic_id == task.roadmap_topic_id,
                RoadmapTask.is_required.is_(True),
            )
        )
    ).scalars().all()
    all_done = bool(sibling_tasks) and all(st.status == "completed" for st in sibling_tasks)
    tp = (
        await db.execute(
            select(RoadmapProgress).where(
                RoadmapProgress.roadmap_topic_id == task.roadmap_topic_id
            )
        )
    ).scalar_one_or_none()
    if tp is not None:
        if all_done and not tp.completed:
            tp.completed = True
            tp.completed_at = _utcnow()
        elif not all_done and tp.completed:
            tp.completed = False
            tp.completed_at = None

    # Recompute milestones
    all_tasks = (
        await db.execute(select(RoadmapTask).where(RoadmapTask.roadmap_id == roadmap.id))
    ).scalars().all()
    status_by_key = {t.stable_key: t.status for t in all_tasks}
    milestones = (
        await db.execute(select(RoadmapMilestone).where(RoadmapMilestone.roadmap_id == roadmap.id))
    ).scalars().all()
    for ms in milestones:
        req_keys = list(ms.required_task_keys or [])
        if req_keys and all(status_by_key.get(k) == "completed" for k in req_keys):
            if ms.status != "completed":
                ms.status = "completed"
                ms.completed_at = _utcnow()
        elif ms.status == "completed":
            ms.status = "pending"
            ms.completed_at = None

    await db.commit()
    return await build_roadmap_detail(db, user, roadmap.id)


async def preview_adaptation(
    db: AsyncSession,
    user: User,
    roadmap_id: uuid.UUID,
    payload: RoadmapAdaptRequest,
) -> RoadmapAdaptPreviewResponse:
    roadmap = await _get_owned_roadmap(db, user, roadmap_id)
    meta = roadmap.generation_metadata or {}
    tasks = (
        await db.execute(select(RoadmapTask).where(RoadmapTask.roadmap_id == roadmap.id))
    ).scalars().all()

    completed_count = sum(1 for t in tasks if t.status == "completed")
    remaining = [t for t in tasks if t.status != "completed"]
    rem_minutes = sum(t.duration_minutes for t in remaining)

    new_daily = payload.daily_minutes or int(meta.get("daily_minutes", 120))
    new_days = list(payload.study_days or meta.get("study_days") or ["monday", "tuesday", "wednesday", "thursday", "friday"])
    new_pace = payload.learning_pace or meta.get("learning_pace", "balanced")
    new_start = payload.start_date or max(date.today(), roadmap.start_date or date.today())

    if payload.target_deadline is not None:
        new_end = payload.target_deadline
        new_weeks = max(1, ((new_end - new_start).days + 6) // 7)
    else:
        new_weeks = payload.duration_weeks or roadmap.total_weeks
        new_end = compute_end_date_for_weeks(new_start, new_weeks)

    cap = compute_capacity_minutes(
        start_date=new_start,
        end_date=new_end,
        study_days=new_days,
        daily_minutes=new_daily,
        learning_pace=new_pace,
    )
    shortfall = max(0, rem_minutes - cap["total_available_minutes"])
    warnings = []
    if shortfall > 0:
        warnings.append(
            f"Remaining workload ({round(rem_minutes / 60, 1)} hrs) exceeds proposed capacity "
            f"({round(cap['total_available_minutes'] / 60, 1)} hrs). Some tasks may spill past the target end date."
        )

    return RoadmapAdaptPreviewResponse(
        current_end_date=roadmap.target_end_date or date.today(),
        proposed_end_date=new_end,
        current_daily_minutes=int(meta.get("daily_minutes", 120)),
        proposed_daily_minutes=new_daily,
        current_duration_weeks=roadmap.total_weeks,
        proposed_duration_weeks=new_weeks,
        completed_tasks_preserved=completed_count,
        remaining_tasks_rescheduled=len(remaining),
        deferred_tasks=1 if shortfall > 0 else 0,
        shortfall_minutes=shortfall,
        reason=payload.reason,
        warnings=warnings,
    )


async def apply_adaptation(
    db: AsyncSession,
    user: User,
    roadmap_id: uuid.UUID,
    payload: RoadmapAdaptRequest,
) -> RoadmapDetailResponse:
    roadmap = await _get_owned_roadmap(db, user, roadmap_id)
    meta = dict(roadmap.generation_metadata or {})
    tasks = (
        await db.execute(
            select(RoadmapTask)
            .where(RoadmapTask.roadmap_id == roadmap.id)
            .order_by(RoadmapTask.priority, RoadmapTask.scheduled_date)
        )
    ).scalars().all()

    completed = [t for t in tasks if t.status == "completed"]
    incomplete = [t for t in tasks if t.status != "completed"]

    new_daily = payload.daily_minutes or int(meta.get("daily_minutes", 120))
    new_days = list(payload.study_days or meta.get("study_days") or ["monday", "tuesday", "wednesday", "thursday", "friday"])
    new_pace = payload.learning_pace or meta.get("learning_pace", "balanced")
    new_start = payload.start_date or max(date.today(), roadmap.start_date or date.today())

    if payload.target_deadline is not None:
        new_end = payload.target_deadline
        new_weeks = max(1, ((new_end - new_start).days + 6) // 7)
    else:
        new_weeks = payload.duration_weeks or roadmap.total_weeks
        new_end = compute_end_date_for_weeks(new_start, new_weeks)

    study_dates = compute_study_dates(start_date=new_start, end_date=new_end, study_days=new_days)
    d_idx = 0
    used_today = 0

    for t in incomplete:
        while d_idx < len(study_dates) and (used_today + t.duration_minutes > new_daily) and used_today > 0:
            d_idx += 1
            used_today = 0
        if d_idx < len(study_dates):
            t.scheduled_date = study_dates[d_idx]
            used_today += t.duration_minutes
            t.week_number = min(new_weeks, ((t.scheduled_date - new_start).days // 7) + 1)

    next_ver = int(meta.get("current_version", 1)) + 1
    meta["daily_minutes"] = new_daily
    meta["study_days"] = new_days
    meta["learning_pace"] = new_pace
    meta["current_version"] = next_ver
    roadmap.total_weeks = new_weeks
    roadmap.target_end_date = new_end
    roadmap.current_week = min(roadmap.current_week, new_weeks)
    roadmap.generation_metadata = meta

    db.add(
        RoadmapVersion(
            roadmap_id=roadmap.id,
            version_number=next_ver,
            source_analysis_id=uuid.UUID(meta["source_analysis_id"]) if meta.get("source_analysis_id") else None,
            generation_reason=payload.reason,
            schedule_settings={
                "daily_minutes": new_daily,
                "study_days": new_days,
                "learning_pace": new_pace,
                "start_date": new_start.isoformat(),
                "target_end_date": new_end.isoformat(),
                "duration_weeks": new_weeks,
            },
            summary_snapshot={
                "completed_tasks_preserved": len(completed),
                "rescheduled_tasks": len(incomplete),
            },
        )
    )
    await db.commit()
    return await build_roadmap_detail(db, user, roadmap.id)


async def set_roadmap_status(
    db: AsyncSession,
    user: User,
    roadmap_id: uuid.UUID,
    new_status: str,
) -> RoadmapDetailResponse:
    roadmap = await _get_owned_roadmap(db, user, roadmap_id)
    if new_status == "active":
        others = (
            await db.execute(
                select(Roadmap).where(
                    Roadmap.user_id == user.id,
                    Roadmap.status == "active",
                    Roadmap.id != roadmap.id,
                )
            )
        ).scalars().all()
        for o in others:
            o.status = "paused"
    roadmap.status = new_status
    await db.commit()
    return await build_roadmap_detail(db, user, roadmap.id)


async def list_versions(db: AsyncSession, user: User, roadmap_id: uuid.UUID) -> list[dict]:
    roadmap = await _get_owned_roadmap(db, user, roadmap_id)
    rows = (
        await db.execute(
            select(RoadmapVersion)
            .where(RoadmapVersion.roadmap_id == roadmap.id)
            .order_by(desc(RoadmapVersion.version_number))
        )
    ).scalars().all()
    return [
        {
            "version_id": str(v.id),
            "version_number": v.version_number,
            "generation_reason": v.generation_reason,
            "schedule_settings": v.schedule_settings,
            "summary_snapshot": v.summary_snapshot,
            "created_at": v.created_at.isoformat(),
        }
        for v in rows
    ]


async def retry_enrichment(db: AsyncSession, user: User, roadmap_id: uuid.UUID) -> RoadmapDetailResponse:
    roadmap = await _get_owned_roadmap(db, user, roadmap_id)
    meta = dict(roadmap.generation_metadata or {})
    skills = list(dict.fromkeys(t.topic_title.split(" — ")[0] for t in roadmap.topics[:8]))
    ai_status, ai_summary, warnings = await RoadmapAgent().enrich_plan(
        role_title=roadmap.role.title if roadmap.role else "Career Role",
        company_name=roadmap.company.name if roadmap.company else None,
        duration_weeks=roadmap.total_weeks,
        daily_minutes=int(meta.get("daily_minutes", 120)),
        priority_skills=skills,
        learning_preference=meta.get("learning_preference", "balanced"),
    )
    meta["ai_enrichment_status"] = ai_status
    if ai_summary:
        meta["ai_summary"] = ai_summary
    meta["warnings"] = warnings
    roadmap.generation_metadata = meta
    await db.commit()
    return await build_roadmap_detail(db, user, roadmap.id)


async def delete_roadmap(db: AsyncSession, user: User, roadmap_id: uuid.UUID) -> None:
    roadmap = await _get_owned_roadmap(db, user, roadmap_id)
    await db.delete(roadmap)
    await db.commit()
