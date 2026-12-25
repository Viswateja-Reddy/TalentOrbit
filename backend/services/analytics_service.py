"""Unified Phase 13 Analytics Engine.

Strictly user-scoped, SQL-backed, null-safe, and reuses authoritative Phase 7–12
scoring engines without duplicating records or fabricating historical values.
"""

from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
import hashlib
import json
from typing import Any, Optional
import uuid

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from ai.agents.analytics_agent import AnalyticsAgent
from models.analytics import AnalyticsInsight, UserGoal
from models.career_role import CareerRole
from models.career_twin import SkillEvidence
from models.career_twin_extensions import CareerTwinSkill, CareerTwinSnapshot
from models.interview import Interview
from models.practice_test import PracticeTest
from models.readiness import ReadinessHistory
from models.resume import Resume
from models.roadmap import Roadmap
from models.roadmap_extensions import RoadmapMilestone, RoadmapTask
from models.scenario import CareerScenario
from models.skill import Skill, UserSkill
from models.user import User
from services.goal_service import list_goals
from services.readiness_service import compute_user_readiness, explore_career_paths, list_readiness_history
from utils.analytics_math import (
    compute_assessment_accuracies,
    compute_conservative_projection,
    compute_effort_weighted_progress,
    compute_evaluated_average,
    compute_period_delta,
    compute_safe_pearson,
    compute_streaks,
    safe_pct,
)


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _as_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _date_cutoff(range_key: Optional[str]) -> Optional[datetime]:
    now = _utc_now()
    mapping = {
        "7d": 7,
        "30d": 30,
        "90d": 90,
        "180d": 180,
        "365d": 365,
    }
    days = mapping.get(str(range_key or "").lower())
    return (now - timedelta(days=days)) if days else None


def _proficiency_band(score: Optional[float], self_reported: Optional[float]) -> str:
    if score is None:
        return "self_reported_only" if self_reported is not None else "not_evaluated"
    if score >= 85:
        return "advanced"
    if score >= 70:
        return "strong"
    if score >= 55:
        return "competent"
    if score >= 35:
        return "developing"
    return "needs_improvement"


async def get_skills_analytics(db: AsyncSession, *, user: User, role_id: Optional[uuid.UUID] = None) -> dict[str, Any]:
    twin_rows = (
        await db.execute(select(CareerTwinSkill).where(CareerTwinSkill.user_id == user.id))
    ).scalars().all()
    sk_map = {s.id: s for s in (await db.execute(select(Skill))).scalars().all()}

    dist = Counter()
    freshness = Counter()
    skills_list: list[dict[str, Any]] = []
    matrix: list[dict[str, Any]] = []

    for ts in twin_rows:
        sk = sk_map.get(ts.skill_id)
        name = ts.canonical_name or (sk.name if sk else "Skill")
        cat = ts.category or (sk.category if sk else "General")
        demo = float(ts.demonstrated_score) if ts.demonstrated_score is not None else None
        self_r = float(ts.self_reported_score) if ts.self_reported_score is not None else None
        est = float(ts.estimated_score) if ts.estimated_score is not None else None
        conf = float(ts.confidence_score or 0.0)
        fresh = ts.freshness_status or "never_demonstrated"
        ev_cnt = int(getattr(ts, "evidence_count", 0) or 0)
        band = _proficiency_band(demo, self_r)
        dist[band] += 1
        freshness[fresh] += 1
        item = {
            "skill_id": str(ts.skill_id),
            "skill_name": name,
            "category": cat,
            "self_reported": round(self_r, 2) if self_r is not None else None,
            "demonstrated": round(demo, 2) if demo is not None else None,
            "estimated": round(est, 2) if est is not None else None,
            "confidence": round(conf, 2),
            "evidence_count": ev_cnt,
            "freshness_status": fresh,
            "proficiency_band": band,
            "velocity_per_week": round(float(ts.velocity_per_week), 2) if ts.velocity_per_week is not None else None,
            "priority_score": round(float(ts.priority_score or 0.0), 2),
            "recommended_action": ts.recommended_action or "Add assessment or interview evidence.",
        }
        skills_list.append(item)
        if demo is not None:
            matrix.append({
                "skill_id": str(ts.skill_id),
                "skill_name": name,
                "x": round(demo, 2),
                "y": round(conf, 2),
                "z": max(1, ev_cnt),
                "quadrant": (
                    "strong_verified" if demo >= 65 and conf >= 50
                    else "strong_low_evidence" if demo >= 65
                    else "weak_verified" if conf >= 50
                    else "needs_evaluation"
                ),
            })

    skills_list.sort(key=lambda x: (-(x["priority_score"] or 0), x["skill_name"]))
    demo_scores = [s["demonstrated"] for s in skills_list if s["demonstrated"] is not None]
    avg_demo = round(sum(demo_scores) / len(demo_scores), 2) if demo_scores else None
    conf_scores = [s["confidence"] for s in skills_list]
    avg_conf = round(sum(conf_scores) / len(conf_scores), 2) if conf_scores else 0.0

    # Role gap radar (capped at top 8 skills for readable axes)
    radar = [
        {
            "skill": s["skill_name"][:18],
            "self_reported": s["self_reported"] or 0,
            "demonstrated": s["demonstrated"] or 0,
            "estimated": s["estimated"] or 0,
        }
        for s in skills_list[:8]
    ]

    return {
        "total_skills": len(skills_list),
        "demonstrated_skills_count": len(demo_scores),
        "unverified_skills_count": len(skills_list) - len(demo_scores),
        "avg_demonstrated_proficiency": avg_demo,
        "avg_confidence_score": avg_conf,
        "distribution": dict(dist),
        "freshness_distribution": dict(freshness),
        "radar": radar,
        "evidence_matrix": matrix,
        "skills": skills_list,
    }


async def get_learning_analytics(db: AsyncSession, *, user: User, range_key: str = "all") -> dict[str, Any]:
    roadmaps = (await db.execute(select(Roadmap).where(Roadmap.user_id == user.id))).scalars().all()
    if not roadmaps:
        return {
            "roadmaps_count": 0,
            "total_tasks": 0,
            "completed_tasks": 0,
            "overdue_tasks": 0,
            "total_planned_minutes": 0,
            "completed_effort_minutes": 0,
            "effort_weighted_progress_pct": 0.0,
            "task_type_breakdown": [],
            "weekly_workload": [],
            "milestones": [],
        }

    rm_ids = [r.id for r in roadmaps]
    tasks = (await db.execute(select(RoadmapTask).where(RoadmapTask.roadmap_id.in_(rm_ids)))).scalars().all()
    milestones = (await db.execute(select(RoadmapMilestone).where(RoadmapMilestone.roadmap_id.in_(rm_ids)))).scalars().all()

    total_min = 0.0
    done_min = 0.0
    done_cnt = 0
    overdue_cnt = 0
    now = _utc_now()
    by_type: dict[str, dict[str, Any]] = {}
    by_week: dict[int, dict[str, Any]] = {}

    for t in tasks:
        est = float(getattr(t, "estimated_minutes", 45) or 45)
        is_done = getattr(t, "status", "") == "completed"
        total_min += est
        if is_done:
            done_min += est
            done_cnt += 1
        due = _as_utc(getattr(t, "due_date", None))
        if not is_done and due and due < now:
            overdue_cnt += 1
        ttype = str(getattr(t, "activity_type", None) or getattr(t, "task_type", None) or "learn").lower()
        entry = by_type.setdefault(ttype, {"type": ttype, "planned": 0, "completed": 0, "planned_minutes": 0})
        entry["planned"] += 1
        entry["planned_minutes"] += int(est)
        if is_done:
            entry["completed"] += 1

        wk = int(getattr(t, "week_number", None) or 1)
        wentry = by_week.setdefault(wk, {"week": f"W{wk}", "week_num": wk, "planned_hours": 0.0, "completed_hours": 0.0})
        wentry["planned_hours"] = round(wentry["planned_hours"] + est / 60.0, 2)
        if is_done:
            wentry["completed_hours"] = round(wentry["completed_hours"] + est / 60.0, 2)

    effort_pct = compute_effort_weighted_progress(done_min, total_min) or 0.0
    return {
        "roadmaps_count": len(roadmaps),
        "total_tasks": len(tasks),
        "completed_tasks": done_cnt,
        "overdue_tasks": overdue_cnt,
        "total_planned_minutes": int(total_min),
        "completed_effort_minutes": int(done_min),
        "effort_weighted_progress_pct": effort_pct,
        "task_type_breakdown": sorted(by_type.values(), key=lambda x: -x["planned"]),
        "weekly_workload": sorted(by_week.values(), key=lambda x: x["week_num"])[:16],
        "milestones": [
            {
                "id": str(m.id),
                "title": m.title,
                "status": m.status,
                "target_week": getattr(m, "target_week", None),
            }
            for m in milestones[:20]
        ],
    }


async def get_assessments_analytics(db: AsyncSession, *, user: User, range_key: str = "all") -> dict[str, Any]:
    cutoff = _date_cutoff(range_key)
    stmt = select(PracticeTest).where(PracticeTest.user_id == user.id)
    if cutoff:
        stmt = stmt.where(PracticeTest.created_at >= cutoff)
    tests = (await db.execute(stmt.order_by(PracticeTest.created_at.asc()))).scalars().all()
    completed = [t for t in tests if t.status in ("submitted", "expired")]
    scored = [t for t in completed if t.score is not None]

    avg_eval = compute_evaluated_average([float(t.score) for t in completed if t.score is not None] + [None for t in completed if t.score is None])
    attempts = [
        {"correct": getattr(t, "correct_answers", None), "total": getattr(t, "total_questions", None)}
        for t in completed
    ]
    acc = compute_assessment_accuracies(attempts)
    by_diff: dict[str, list[float]] = defaultdict(list)
    trend = []
    for t in scored:
        diff = str(getattr(t, "difficulty", None) or "mixed").lower()
        by_diff[diff].append(float(t.score))
        trend.append({
            "id": str(t.id),
            "date": t.created_at.isoformat()[:10] if t.created_at else "",
            "score": round(float(t.score), 2),
            "difficulty": diff,
            "title": getattr(t, "title", None) or "Assessment",
        })

    return {
        "total_tests": len(tests),
        "completed_tests": len(completed),
        "abandoned_or_active": len(tests) - len(completed),
        "average_score": avg_eval["average_score"],
        "evaluation_coverage_pct": avg_eval["coverage_pct"],
        "weighted_question_accuracy_pct": acc["weighted_question_accuracy_pct"],
        "unweighted_average_test_accuracy_pct": acc["unweighted_average_test_accuracy_pct"],
        "difficulty_breakdown": [
            {"difficulty": k, "avg_score": round(sum(v) / len(v), 2), "count": len(v)}
            for k, v in sorted(by_diff.items())
        ],
        "score_trend": trend,
    }


async def get_interviews_analytics(db: AsyncSession, *, user: User, range_key: str = "all") -> dict[str, Any]:
    cutoff = _date_cutoff(range_key)
    stmt = select(Interview).where(Interview.user_id == user.id)
    if cutoff:
        stmt = stmt.where(Interview.created_at >= cutoff)
    ivs = (await db.execute(stmt.order_by(Interview.created_at.asc()))).scalars().all()
    completed = [iv for iv in ivs if iv.status in ("completed", "expired")]

    # Exclude unavailable/None evaluations instead of treating as zero!
    raw_scores = [float(iv.overall_score) * 10.0 if iv.overall_score is not None else None for iv in completed]
    eval_stats = compute_evaluated_average(raw_scores)

    by_type: dict[str, list[float]] = defaultdict(list)
    trend = []
    for iv in completed:
        if iv.overall_score is None:
            continue
        itype = str(getattr(iv, "interview_type", None) or "technical").lower()
        sc = round(float(iv.overall_score) * 10.0, 2)
        by_type[itype].append(sc)
        trend.append({
            "id": str(iv.id),
            "date": iv.created_at.isoformat()[:10] if iv.created_at else "",
            "score": sc,
            "type": itype,
        })

    return {
        "total_interviews": len(ivs),
        "completed_interviews": len(completed),
        "evaluated_interviews": eval_stats["evaluated_count"],
        "average_score": eval_stats["average_score"],
        "evaluation_coverage_pct": eval_stats["coverage_pct"],
        "type_comparison": [
            {"type": k, "avg_score": round(sum(v) / len(v), 2), "count": len(v)}
            for k, v in sorted(by_type.items())
        ],
        "score_trend": trend,
    }


async def get_activity_heatmap(
    db: AsyncSession,
    *,
    user: User,
    days: int = 180,
) -> dict[str, Any]:
    safe_days = max(30, min(365, int(days)))
    today = _utc_now().date()
    start_day = today - timedelta(days=safe_days - 1)
    start_dt = datetime(start_day.year, start_day.month, start_day.day, tzinfo=timezone.utc)

    daily_events: dict[str, dict[str, Any]] = defaultdict(
        lambda: {"count": 0, "tasks": 0, "assessments": 0, "interviews": 0, "readiness": 0, "resumes": 0}
    )
    active_dates: set[date] = set()

    def _bump(dt: Optional[datetime], field: str) -> None:
        adt = _as_utc(dt)
        if not adt or adt < start_dt:
            return
        d = adt.date()
        active_dates.add(d)
        key = d.isoformat()
        daily_events[key]["count"] += 1
        daily_events[key][field] += 1

    tests = (await db.execute(select(PracticeTest.created_at).where(PracticeTest.user_id == user.id, PracticeTest.status.in_(["submitted", "expired"])))).scalars().all()
    for dt in tests:
        _bump(dt, "assessments")

    ivs = (await db.execute(select(Interview.created_at).where(Interview.user_id == user.id, Interview.status.in_(["completed", "expired"])))).scalars().all()
    for dt in ivs:
        _bump(dt, "interviews")

    rhs = (await db.execute(select(ReadinessHistory.created_at).where(ReadinessHistory.user_id == user.id))).scalars().all()
    for dt in rhs:
        _bump(dt, "readiness")

    resumes = (await db.execute(select(Resume.uploaded_at).where(Resume.user_id == user.id))).scalars().all()
    for dt in resumes:
        _bump(dt, "resumes")

    rm_ids = (await db.execute(select(Roadmap.id).where(Roadmap.user_id == user.id))).scalars().all()
    if rm_ids:
        t_rows = (
            await db.execute(
                select(RoadmapTask.completed_at, RoadmapTask.updated_at).where(
                    RoadmapTask.roadmap_id.in_(rm_ids),
                    RoadmapTask.status == "completed",
                )
            )
        ).all()
        for comp_at, upd_at in t_rows:
            _bump(comp_at or upd_at, "tasks")

    streaks = compute_streaks(active_dates, today=today)
    grid = []
    weekday_counts = Counter()
    for offset in range(safe_days):
        d = start_day + timedelta(days=offset)
        key = d.isoformat()
        info = daily_events.get(key) or {"count": 0, "tasks": 0, "assessments": 0, "interviews": 0, "readiness": 0, "resumes": 0}
        if info["count"] > 0:
            weekday_counts[d.strftime("%A")] += info["count"]
        level = 0 if info["count"] == 0 else 1 if info["count"] == 1 else 2 if info["count"] <= 3 else 3 if info["count"] <= 5 else 4
        grid.append({"date": key, "level": level, **info})

    most_active_day = weekday_counts.most_common(1)[0][0] if weekday_counts else None
    return {
        "days": safe_days,
        "start_date": start_day.isoformat(),
        "end_date": today.isoformat(),
        "total_events": sum(g["count"] for g in grid),
        "most_active_weekday": most_active_day,
        **streaks,
        "heatmap": grid,
    }


async def get_unified_timeline(db: AsyncSession, *, user: User, limit: int = 30) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []

    for r in (await db.execute(select(Resume).where(Resume.user_id == user.id).order_by(desc(Resume.uploaded_at)).limit(8))).scalars().all():
        events.append({
            "id": f"resume:{r.id}",
            "type": "resume",
            "title": f"Analyzed resume: {r.original_filename}",
            "source_module": "resume",
            "route": "/resume",
            "is_hypothetical": False,
            "timestamp": r.uploaded_at.isoformat() if r.uploaded_at else None,
        })

    for t in (await db.execute(select(PracticeTest).where(PracticeTest.user_id == user.id, PracticeTest.status.in_(["submitted", "expired"])).order_by(desc(PracticeTest.created_at)).limit(10))).scalars().all():
        sc = f" ({round(float(t.score))}%)" if t.score is not None else ""
        events.append({
            "id": f"assessment:{t.id}",
            "type": "assessment",
            "title": f"Completed assessment{sc}",
            "source_module": "assessments",
            "route": f"/practice-tests/{t.id}/results",
            "is_hypothetical": False,
            "timestamp": t.created_at.isoformat() if t.created_at else None,
        })

    for iv in (await db.execute(select(Interview).where(Interview.user_id == user.id, Interview.status.in_(["completed", "expired"])).order_by(desc(Interview.created_at)).limit(10))).scalars().all():
        sc = f" ({round(float(iv.overall_score) * 10)}%)" if iv.overall_score is not None else ""
        events.append({
            "id": f"interview:{iv.id}",
            "type": "interview",
            "title": f"Completed mock interview{sc}",
            "source_module": "interviews",
            "route": f"/mock-interviews/{iv.id}/report",
            "is_hypothetical": False,
            "timestamp": iv.created_at.isoformat() if iv.created_at else None,
        })

    for rh in (await db.execute(select(ReadinessHistory).where(ReadinessHistory.user_id == user.id).order_by(desc(ReadinessHistory.created_at)).limit(8))).scalars().all():
        events.append({
            "id": f"readiness:{rh.id}",
            "type": "readiness",
            "title": f"Readiness snapshot recorded ({round(float(rh.role_readiness_score) * 100, 1)}%)",
            "source_module": "readiness",
            "route": "/career-readiness",
            "is_hypothetical": False,
            "timestamp": rh.created_at.isoformat() if rh.created_at else None,
        })

    for sc in (await db.execute(select(CareerScenario).where(CareerScenario.user_id == user.id).order_by(desc(CareerScenario.created_at)).limit(6))).scalars().all():
        events.append({
            "id": f"scenario:{sc.id}",
            "type": "scenario",
            "title": f"Saved hypothetical scenario: {sc.scenario_name}",
            "source_module": "scenarios",
            "route": "/career-readiness",
            "is_hypothetical": True,
            "timestamp": sc.created_at.isoformat() if sc.created_at else None,
        })

    events.sort(key=lambda e: e.get("timestamp") or "", reverse=True)
    return events[:limit]


async def get_cross_module_intelligence(db: AsyncSession, *, user: User) -> dict[str, Any]:
    skills_data = await get_skills_analytics(db, user=user)
    assess_data = await get_assessments_analytics(db, user=user)
    iv_data = await get_interviews_analytics(db, user=user)

    findings: list[dict[str, Any]] = []
    # Self-reported vs demonstrated discrepancy
    self_only = [s for s in skills_data["skills"] if s["demonstrated"] is None and (s["self_reported"] or 0) >= 60]
    if self_only:
        names = ", ".join(s["skill_name"] for s in self_only[:4])
        findings.append({
            "type": "unverified_confidence",
            "title": "High self-rated skills need verification",
            "detail": f"{names} are self-rated ≥60% without independent assessment or interview evidence.",
            "action": "Take a targeted practice test to build verified confidence.",
            "route": "/practice-tests/create",
        })

    # Assessment vs Interview gap
    a_avg = assess_data["average_score"]
    i_avg = iv_data["average_score"]
    if a_avg is not None and i_avg is not None:
        diff = round(a_avg - i_avg, 2)
        if abs(diff) >= 12:
            findings.append({
                "type": "assessment_interview_gap",
                "title": "Assessment vs Interview performance discrepancy",
                "detail": (
                    f"Assessments average {a_avg}% while mock interviews average {i_avg}% "
                    f"({'+' if diff > 0 else ''}{diff} pts difference)."
                ),
                "action": "Practice verbalizing reasoning in mock interviews." if diff > 0 else "Sharpen speed and accuracy with practice quizzes.",
                "route": "/mock-interviews/create" if diff > 0 else "/practice-tests/create",
            })

    # Safe Pearson correlation between self-reported and demonstrated scores
    paired_self = [s["self_reported"] for s in skills_data["skills"] if s["self_reported"] is not None and s["demonstrated"] is not None]
    paired_demo = [s["demonstrated"] for s in skills_data["skills"] if s["self_reported"] is not None and s["demonstrated"] is not None]
    corr = compute_safe_pearson(paired_self, paired_demo, min_samples=5)

    return {
        "findings": findings,
        "self_vs_demonstrated_correlation": corr,
        "sample_sizes": {
            "skills": skills_data["total_skills"],
            "assessments": assess_data["completed_tests"],
            "interviews": iv_data["evaluated_interviews"],
        },
    }


async def get_analytics_overview(
    db: AsyncSession,
    *,
    user: User,
    role_id: Optional[uuid.UUID] = None,
    company_id: Optional[uuid.UUID] = None,
    range_key: str = "all",
) -> dict[str, Any]:
    readiness = await compute_user_readiness(db, user=user, role_id=role_id, company_id=company_id, persist_history=False)
    skills = await get_skills_analytics(db, user=user, role_id=role_id)
    learning = await get_learning_analytics(db, user=user, range_key=range_key)
    assessments = await get_assessments_analytics(db, user=user, range_key=range_key)
    interviews = await get_interviews_analytics(db, user=user, range_key=range_key)
    heatmap = await get_activity_heatmap(db, user=user, days=90)
    history = await list_readiness_history(db, user_id=user.id, role_id=uuid.UUID(readiness["role_id"]), limit=12)

    # Period delta vs previous snapshot
    readiness_delta = (
        compute_period_delta(history[1]["readiness_score"], history[0]["readiness_score"])
        if len(history) >= 2
        else compute_period_delta(None, readiness["readiness_score"])
    )

    # Projection (requires >= 2 snapshots for the same role)
    weekly_vel = None
    if len(history) >= 2:
        weekly_vel = round((history[0]["readiness_score"] - history[-1]["readiness_score"]) / max(1, len(history) - 1), 2)
    projection = compute_conservative_projection(
        readiness["readiness_score"],
        weekly_vel,
        horizon_weeks=8,
        min_observations=2,
        observation_count=len(history),
    )

    return {
        "generated_at": _utc_now().isoformat(),
        "effective_filters": {"role_id": readiness["role_id"], "company_id": str(company_id) if company_id else None, "range": range_key},
        "role_title": readiness["role_title"],
        "readiness": readiness,
        "readiness_delta": readiness_delta,
        "readiness_history": list(reversed(history)),
        "projection": projection,
        "kpis": {
            "readiness_score": readiness["readiness_score"],
            "preparation_progress": readiness["preparation_progress"],
            "confidence_score": readiness["confidence_score"],
            "total_skills": skills["total_skills"],
            "demonstrated_skills": skills["demonstrated_skills_count"],
            "avg_demonstrated_proficiency": skills["avg_demonstrated_proficiency"],
            "roadmap_effort_pct": learning["effort_weighted_progress_pct"],
            "assessment_avg_score": assessments["average_score"],
            "interview_avg_score": interviews["average_score"],
            "current_streak": heatmap["current_streak"],
            "active_days_90d": heatmap["active_days"],
            "completed_learning_hours": round(learning["completed_effort_minutes"] / 60.0, 1),
        },
        "skills": skills,
        "learning": learning,
        "assessments": assessments,
        "interviews": interviews,
        "heatmap_summary": {
            "current_streak": heatmap["current_streak"],
            "longest_streak": heatmap["longest_streak"],
            "active_days": heatmap["active_days"],
            "total_events": heatmap["total_events"],
        },
    }


async def generate_cached_analytics_insights(
    db: AsyncSession,
    *,
    user: User,
    role_id: Optional[uuid.UUID] = None,
    ai_consent: bool = False,
    force_refresh: bool = False,
) -> dict[str, Any]:
    ov = await get_analytics_overview(db, user=user, role_id=role_id)
    top_weak = ov["skills"]["skills"][0]["skill_name"] if ov["skills"]["skills"] else None
    metrics = {
        "role_title": ov["role_title"],
        "readiness_score": ov["kpis"]["readiness_score"],
        "preparation_progress": ov["kpis"]["preparation_progress"],
        "confidence_score": ov["kpis"]["confidence_score"],
        "avg_demonstrated_proficiency": ov["kpis"]["avg_demonstrated_proficiency"],
        "assessment_avg_score": ov["kpis"]["assessment_avg_score"],
        "interview_avg_score": ov["kpis"]["interview_avg_score"],
        "current_streak": ov["kpis"]["current_streak"],
        "unverified_skills_count": ov["skills"]["unverified_skills_count"],
        "top_weak_skill": top_weak,
    }
    fp = hashlib.sha256(json.dumps(metrics, sort_keys=True).encode("utf-8")).hexdigest()

    if not force_refresh and not ai_consent:
        cached = (
            await db.execute(
                select(AnalyticsInsight)
                .where(
                    AnalyticsInsight.user_id == user.id,
                    AnalyticsInsight.evidence_fingerprint == fp,
                )
                .order_by(desc(AnalyticsInsight.created_at))
                .limit(1)
            )
        ).scalar_one_or_none()
        if cached:
            return cached.payload

    agent = AnalyticsAgent()
    res = await agent.run({"metrics": metrics, "ai_consent": ai_consent})
    payload = res.data or {}
    db.add(
        AnalyticsInsight(
            user_id=user.id,
            role_id=uuid.UUID(ov["effective_filters"]["role_id"]),
            evidence_fingerprint=fp,
            scope="overview",
            generation_mode=payload.get("generation_mode") or "deterministic_fallback",
            model_used=payload.get("model_used"),
            payload=payload,
        )
    )
    await db.commit()
    return payload
