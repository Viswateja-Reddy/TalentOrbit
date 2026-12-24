"""Comprehensive 6-tab Interview Analytics backend aggregation (Phase 10.3, Improvement 2)."""

from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from typing import Optional
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from models.career_role import CareerRole
from models.company import Company
from models.interview import Interview
from services.interview_weakness_service import analyze_interview_weaknesses


def _to_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _compute_streaks(dates: list[str]) -> tuple[int, int]:
    """Compute (current_streak_days, longest_streak_days) from sorted unique YYYY-MM-DD strings."""
    if not dates:
        return 0, 0
    parsed = sorted({datetime.strptime(d, "%Y-%m-%d").date() for d in dates})
    longest = 1
    run = 1
    for i in range(1, len(parsed)):
        if (parsed[i] - parsed[i - 1]).days == 1:
            run += 1
            longest = max(longest, run)
        else:
            run = 1
    today = datetime.now(timezone.utc).date()
    current = 0
    if (today - parsed[-1]).days <= 1:
        current = 1
        for i in range(len(parsed) - 2, -1, -1):
            if (parsed[i + 1] - parsed[i]).days == 1:
                current += 1
            else:
                break
    return current, longest


async def get_full_interview_analytics(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
    days: Optional[int] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    interview_type: Optional[str] = None,
    role_id: Optional[uuid.UUID] = None,
    company_id: Optional[uuid.UUID] = None,
    difficulty: Optional[str] = None,
    skill: Optional[str] = None,
    feedback_mode: Optional[str] = None,
) -> dict:
    # Single query with eager-loaded responses (avoids N+1)
    all_rows = (
        await db.execute(
            select(Interview)
            .options(selectinload(Interview.responses))
            .where(Interview.user_id == user_id)
            .order_by(Interview.created_at.asc())
        )
    ).scalars().all()

    role_map = {r.id: r.title for r in (await db.execute(select(CareerRole))).scalars().all()}
    company_map = {c.id: c.name for c in (await db.execute(select(Company))).scalars().all()}

    cutoff_start: Optional[datetime] = None
    cutoff_end: Optional[datetime] = None
    now = datetime.now(timezone.utc)
    if days and days > 0:
        cutoff_start = now - timedelta(days=days)
    if start_date:
        try:
            cutoff_start = datetime.fromisoformat(start_date).replace(tzinfo=timezone.utc)
        except ValueError:
            pass
    if end_date:
        try:
            cutoff_end = datetime.fromisoformat(end_date).replace(tzinfo=timezone.utc) + timedelta(days=1)
        except ValueError:
            pass

    filtered: list[Interview] = []
    for iv in all_rows:
        dt = _to_utc(iv.completed_at or iv.created_at)
        if cutoff_start and dt and dt < cutoff_start:
            continue
        if cutoff_end and dt and dt >= cutoff_end:
            continue
        if interview_type and iv.interview_type != interview_type:
            continue
        if role_id and iv.role_id != role_id:
            continue
        if company_id and iv.company_id != company_id:
            continue
        if difficulty and iv.difficulty != difficulty:
            continue
        if feedback_mode and iv.feedback_mode != feedback_mode:
            continue
        if skill:
            skill_lower = skill.lower()
            has_skill = any(skill_lower == s.lower() for s in (iv.target_skills or [])) or any(
                skill_lower == s.lower()
                for r in (iv.responses or [])
                for s in (r.skill_names or [])
            )
            if not has_skill:
                continue
        filtered.append(iv)

    completed = [iv for iv in filtered if iv.status in {"completed", "expired"}]
    scored = [iv for iv in completed if iv.overall_score is not None]
    scores = [float(iv.overall_score) for iv in scored]

    total_answered = 0
    total_evaluated = 0
    total_skipped = 0
    total_pending = 0
    total_unavailable = 0
    status_breakdown_by_iv = []
    dim_buckets: dict[str, list[float]] = defaultdict(list)
    diff_buckets: dict[str, list[float]] = defaultdict(list)
    cat_buckets: dict[str, list[float]] = defaultdict(list)
    skill_buckets: dict[str, list[dict]] = defaultdict(list)
    question_items = []
    scatter_points = []
    activity_by_day: Counter = Counter()
    comm_trend = []
    band_counts = {"strong": 0, "good": 0, "developing": 0, "needs_practice": 0, "not_evaluated": 0}

    for iv in completed:
        dt = _to_utc(iv.completed_at or iv.created_at)
        day_key = dt.strftime("%Y-%m-%d") if dt else None
        if day_key:
            activity_by_day[day_key] += 1

        iv_eval = iv_skip = iv_pend = iv_unav = 0
        for r in (iv.responses or []):
            if r.is_skipped:
                total_skipped += 1
                iv_skip += 1
                continue
            if r.user_answer:
                total_answered += 1
            if r.evaluation_status == "evaluated" and r.answer_score is not None:
                total_evaluated += 1
                iv_eval += 1
                sc = float(r.answer_score)
                pct = round(sc * 10.0, 1)
                if pct >= 85:
                    band_counts["strong"] += 1
                elif pct >= 70:
                    band_counts["good"] += 1
                elif pct >= 50:
                    band_counts["developing"] += 1
                else:
                    band_counts["needs_practice"] += 1
                diff_buckets[r.difficulty or "medium"].append(sc)
                cat_buckets[r.question_category or iv.interview_type].append(sc)
                for dk, dv in ((r.evaluation or {}).get("dimension_scores") or {}).items():
                    if dv is not None:
                        dim_buckets[dk].append(float(dv))
                for sk in (r.skill_names or []):
                    skill_buckets[sk].append({
                        "score": sc,
                        "date": day_key,
                        "question_text": r.question_text,
                        "interview_id": str(iv.id),
                        "response_id": str(r.id),
                        "missing_concepts": (r.evaluation or {}).get("missing_concepts") or [],
                    })
                duration_s = None
                if r.displayed_at and r.submitted_at:
                    d0, d1 = _to_utc(r.displayed_at), _to_utc(r.submitted_at)
                    if d0 and d1 and d1 >= d0:
                        duration_s = round((d1 - d0).total_seconds(), 1)
                if duration_s is not None and duration_s <= 1800:
                    scatter_points.append({
                        "label": f"Q{r.question_number}",
                        "duration_seconds": duration_s,
                        "score": round(sc, 2),
                        "interview_id": str(iv.id),
                    })
                question_items.append({
                    "id": str(r.id),
                    "interview_id": str(iv.id),
                    "interview_title": iv.title or iv.interview_type,
                    "question_number": r.question_number,
                    "question_text": r.question_text,
                    "category": r.question_category or iv.interview_type,
                    "difficulty": r.difficulty or "medium",
                    "skill_names": r.skill_names or [],
                    "score": round(sc, 2),
                    "percentage": pct,
                    "is_follow_up": r.is_follow_up,
                    "evaluation_status": r.evaluation_status,
                    "duration_seconds": duration_s,
                    "missing_concepts": (r.evaluation or {}).get("missing_concepts") or [],
                })
            elif r.evaluation_status in {"pending", "processing"}:
                total_pending += 1
                iv_pend += 1
            else:
                total_unavailable += 1
                iv_unav += 1
                band_counts["not_evaluated"] += 1

        status_breakdown_by_iv.append({
            "name": (iv.title or iv.interview_type)[:20],
            "interview_id": str(iv.id),
            "evaluated": iv_eval,
            "skipped": iv_skip,
            "pending": iv_pend,
            "unavailable": iv_unav,
        })
        comm_val = (iv.dimension_scores or {}).get("communication") or (iv.dimension_scores or {}).get("communication_clarity")
        tech_val = (iv.dimension_scores or {}).get("technical_correctness") or (iv.dimension_scores or {}).get("technical_understanding")
        if comm_val is not None or tech_val is not None:
            comm_trend.append({
                "date": day_key,
                "title": iv.title or iv.interview_type,
                "communication": round(float(comm_val), 2) if comm_val is not None else None,
                "technical": round(float(tech_val), 2) if tech_val is not None else None,
            })

    avg_score = round(sum(scores) / len(scores), 2) if scores else None
    best_score = round(max(scores), 2) if scores else None
    latest_score = round(scores[-1], 2) if scores else None
    improvement_pts = (
        round((scores[-1] - scores[0]) * 10.0, 1)
        if len(scores) >= 2
        else None
    )
    eval_coverage_pct = (
        round((total_evaluated / total_answered) * 100.0, 1)
        if total_answered > 0
        else 0.0
    )

    skill_summary = []
    for sk, entries in sorted(skill_buckets.items()):
        svals = [e["score"] for e in entries]
        skill_summary.append({
            "skill_name": sk,
            "score": round(sum(svals) / len(svals), 2),
            "percentage": round((sum(svals) / len(svals)) * 10.0, 1),
            "question_count": len(svals),
            "insufficient_evidence": len(svals) < 2,
            "recent_items": entries[-5:],
        })
    skill_summary.sort(key=lambda x: x["score"], reverse=True)
    strongest_skill = skill_summary[0] if skill_summary else None
    weakest_skill = skill_summary[-1] if skill_summary else None

    cur_streak, longest_streak = _compute_streaks(list(activity_by_day.keys()))
    weakness_data = await analyze_interview_weaknesses(db, user_id=user_id)

    trend = [
        {
            "id": str(iv.id),
            "title": iv.title or iv.interview_type,
            "date": (_to_utc(iv.completed_at or iv.created_at)).isoformat(),
            "score": iv.overall_score,
            "percentage": round(iv.overall_score * 10.0, 1) if iv.overall_score is not None else None,
            "interview_type": iv.interview_type,
            "difficulty": iv.difficulty,
            "feedback_mode": iv.feedback_mode,
            "rubric_version": iv.rubric_version,
            "role_title": role_map.get(iv.role_id),
            "company_name": company_map.get(iv.company_id),
            "time_spent_seconds": iv.time_spent_seconds,
            "evaluation_coverage_pct": iv.evaluation_coverage_pct,
            "dimension_scores": iv.dimension_scores or {},
        }
        for iv in completed
    ]

    sorted_qs = sorted(question_items, key=lambda x: x["score"], reverse=True)
    return {
        "has_data": len(completed) > 0,
        "overview": {
            "total_interviews": len(filtered),
            "completed_count": len(completed),
            "practice_count": sum(1 for iv in completed if iv.feedback_mode == "practice"),
            "simulation_count": sum(1 for iv in completed if iv.feedback_mode == "simulation"),
            "average_score": avg_score,
            "average_percentage": round(avg_score * 10.0, 1) if avg_score is not None else None,
            "best_score": best_score,
            "latest_score": latest_score,
            "improvement_percentage_points": improvement_pts,
            "total_questions_answered": total_answered,
            "total_evaluated_questions": total_evaluated,
            "total_skipped_questions": total_skipped,
            "total_practice_seconds": sum(iv.time_spent_seconds or 0 for iv in completed),
            "evaluation_coverage_pct": eval_coverage_pct,
            "strongest_skill": strongest_skill,
            "weakest_skill": weakest_skill,
            "current_streak_days": cur_streak,
            "longest_streak_days": longest_streak,
            "recommended_next_interview": (
                f"Targeted practice on {weakest_skill['skill_name']}"
                if weakest_skill
                else "Start a Technical or Role-Specific Mock Interview"
            ),
        },
        # Backward-compatible top-level keys used by older views
        "completed_count": len(completed),
        "average_score": avg_score,
        "best_score": best_score,
        "total_practice_seconds": sum(iv.time_spent_seconds or 0 for iv in completed),
        "trend": trend,
        "skill_breakdown": skill_summary,
        "dimension_averages": {
            k: round(sum(v) / len(v), 2) for k, v in dim_buckets.items()
        },
        "performance_distribution": [
            {"band": "Strong (85%+)", "count": band_counts["strong"], "color": "#10b981"},
            {"band": "Good (70-84%)", "count": band_counts["good"], "color": "#14b8a6"},
            {"band": "Developing (50-69%)", "count": band_counts["developing"], "color": "#f59e0b"},
            {"band": "Needs Practice (<50%)", "count": band_counts["needs_practice"], "color": "#ef4444"},
            {"band": "Not Evaluated", "count": band_counts["not_evaluated"], "color": "#94a3b8"},
        ],
        "difficulty_performance": [
            {"difficulty": d, "average_score": round(sum(v) / len(v), 2), "count": len(v)}
            for d, v in sorted(diff_buckets.items())
        ],
        "category_performance": [
            {"category": c, "average_score": round(sum(v) / len(v), 2), "count": len(v)}
            for c, v in sorted(cat_buckets.items())
        ],
        "status_breakdown": status_breakdown_by_iv[-10:],
        "activity_heatmap": [
            {"date": d, "count": cnt} for d, cnt in sorted(activity_by_day.items())
        ],
        "duration_vs_score": scatter_points[-60:],
        "communication_trend": comm_trend,
        "question_analysis": {
            "highest_scoring": sorted_qs[:8],
            "lowest_scoring": sorted_qs[-8:][::-1] if sorted_qs else [],
            "total_evaluated": len(sorted_qs),
        },
        "weaknesses": weakness_data,
        "filter_options": {
            "roles": [{"id": str(k), "title": v} for k, v in sorted(role_map.items(), key=lambda x: x[1])],
            "companies": [{"id": str(k), "name": v} for k, v in sorted(company_map.items(), key=lambda x: x[1])],
            "skills": sorted({s["skill_name"] for s in skill_summary}),
        },
    }
