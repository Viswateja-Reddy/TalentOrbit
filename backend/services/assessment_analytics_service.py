"""Assessment overview, history filtering, and real performance analytics service."""

from datetime import datetime
from typing import Optional
import uuid

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from models.practice_test import PracticeTest
from models.skill_gap import SkillGapAnalysis
from schemas.assessment import AssessmentHistoryResponse, AssessmentSummaryItem
from utils.assessment_timer import utc_now


def _to_summary_item(t: PracticeTest) -> AssessmentSummaryItem:
    return AssessmentSummaryItem(
        id=t.id,
        title=t.title or t.topic,
        assessment_mode=t.assessment_mode,
        status=t.status,
        difficulty=t.difficulty,
        target_role=t.config_snapshot.get("target_role") if t.config_snapshot else None,
        target_company=t.config_snapshot.get("target_company") if t.config_snapshot else None,
        selected_skills=list(t.selected_skills or []),
        total_questions=t.total_questions,
        attempted_questions=t.attempted_questions,
        correct_answers=t.correct_answers,
        incorrect_answers=t.incorrect_answers,
        unanswered_questions=t.unanswered_questions,
        score=t.score,
        attempt_accuracy=t.attempt_accuracy,
        earned_marks=t.earned_marks,
        max_marks=t.max_marks,
        is_timed=t.is_timed,
        time_limit_seconds=t.time_limit_seconds,
        time_spent_seconds=t.time_spent_seconds,
        generation_source=t.generation_source,
        counts_for_evidence=t.counts_for_evidence,
        started_at=t.started_at,
        expires_at=t.expires_at,
        submitted_at=t.submitted_at,
        created_at=t.created_at,
    )


async def get_overview(db: AsyncSession, *, user_id: uuid.UUID) -> dict:
    stmt = (
        select(PracticeTest)
        .where(PracticeTest.user_id == user_id)
        .order_by(desc(PracticeTest.created_at))
    )
    all_tests = list((await db.execute(stmt)).scalars().all())
    completed = [t for t in all_tests if t.status in {"submitted", "expired"} and t.score is not None]
    in_progress = [t for t in all_tests if t.status in {"in_progress", "ready"}]

    avg_score = round(sum(t.score for t in completed) / len(completed), 2) if completed else None
    best_score = round(max(t.score for t in completed), 2) if completed else None
    total_answered = sum(t.attempted_questions or 0 for t in completed)

    return {
        "completed_count": len(completed),
        "average_score": avg_score,
        "best_score": best_score,
        "questions_answered": total_answered,
        "in_progress": [_to_summary_item(t).model_dump() for t in in_progress[:5]],
        "recent_results": [_to_summary_item(t).model_dump() for t in completed[:5]],
        "server_time_utc": utc_now().isoformat(),
    }


async def get_recommendations(db: AsyncSession, *, user_id: uuid.UUID) -> list[dict]:
    recs: list[dict] = []
    # 1. From latest completed assessments' weakest skills
    recent = list(
        (
            await db.execute(
                select(PracticeTest)
                .where(
                    PracticeTest.user_id == user_id,
                    PracticeTest.status.in_(["submitted", "expired"]),
                )
                .order_by(desc(PracticeTest.submitted_at))
                .limit(5)
            )
        ).scalars().all()
    )
    seen_skills: set[str] = set()
    for t in recent:
        for sk in (t.per_skill_performance or []):
            name = sk.get("skill_name")
            if name and name not in seen_skills and float(sk.get("score_percentage", 100)) < 70.0:
                seen_skills.add(name)
                recs.append(
                    {
                        "type": "weak_skill",
                        "skill": name,
                        "message": f"Your recent {name} assessment score ({sk['score_percentage']}%) suggests targeted practice.",
                        "recommended_mode": "skill",
                    }
                )
                if len(recs) >= 3:
                    break
        if len(recs) >= 3:
            break

    # 2. From latest skill gap analysis if available
    latest_gap = (
        await db.execute(
            select(SkillGapAnalysis)
            .where(SkillGapAnalysis.user_id == user_id)
            .order_by(desc(SkillGapAnalysis.created_at))
            .limit(1)
        )
    ).scalar_one_or_none()
    if latest_gap is not None:
        missing = [m.get("name") for m in (latest_gap.missing_skills or []) if m.get("name")]
        if missing:
            recs.append(
                {
                    "type": "skill_gap",
                    "analysis_id": str(latest_gap.id),
                    "skill": missing[0],
                    "message": f"Practice priority gap skills from your latest analysis (including {missing[0]}).",
                    "recommended_mode": "skill_gap",
                }
            )
    return recs[:5]


async def get_history(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
    page: int = 1,
    page_size: int = 10,
    search: Optional[str] = None,
    mode: Optional[str] = None,
    difficulty: Optional[str] = None,
    status_filter: Optional[str] = None,
    skill: Optional[str] = None,
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
) -> AssessmentHistoryResponse:
    stmt = (
        select(PracticeTest)
        .where(PracticeTest.user_id == user_id)
        .order_by(desc(PracticeTest.created_at))
    )
    if mode:
        stmt = stmt.where(PracticeTest.assessment_mode == mode)
    if difficulty:
        stmt = stmt.where(PracticeTest.difficulty == difficulty)
    if status_filter:
        stmt = stmt.where(PracticeTest.status == status_filter)
    if date_from:
        stmt = stmt.where(PracticeTest.created_at >= date_from)
    if date_to:
        stmt = stmt.where(PracticeTest.created_at <= date_to)

    rows = list((await db.execute(stmt)).scalars().all())
    if search:
        s_lc = search.strip().lower()
        rows = [r for r in rows if s_lc in (r.title or r.topic or "").lower()]
    if skill:
        sk_lc = skill.strip().lower()
        rows = [r for r in rows if any(sk_lc == s.lower() for s in (r.selected_skills or []))]

    total = len(rows)
    start = (page - 1) * page_size
    page_rows = rows[start : start + page_size]
    return AssessmentHistoryResponse(
        items=[_to_summary_item(r) for r in page_rows],
        total=total,
        page=page,
        page_size=page_size,
        has_more=(start + page_size) < total,
    )


async def get_analytics(db: AsyncSession, *, user_id: uuid.UUID) -> dict:
    stmt = (
        select(PracticeTest)
        .where(
            PracticeTest.user_id == user_id,
            PracticeTest.status.in_(["submitted", "expired"]),
        )
        .order_by(PracticeTest.submitted_at.asc())
    )
    completed = list((await db.execute(stmt)).scalars().all())
    if not completed:
        return {
            "has_data": False,
            "completed_count": 0,
            "average_score": None,
            "weighted_overall_accuracy": None,
            "best_score": None,
            "total_questions_answered": 0,
            "total_correct": 0,
            "total_time_spent_seconds": 0,
            "recent_change_pct": None,
            "trend": [],
            "skill_breakdown": [],
            "difficulty_breakdown": {},
            "weak_topics": [],
        }

    total_q = sum(t.total_questions for t in completed)
    total_attempted = sum(t.attempted_questions or 0 for t in completed)
    total_correct = sum(t.correct_answers or 0 for t in completed)
    total_time = sum(t.time_spent_seconds or 0 for t in completed)
    scores = [float(t.score or 0.0) for t in completed]

    avg_score = round(sum(scores) / len(scores), 2)
    weighted_acc = round(total_correct / total_q * 100.0, 2) if total_q > 0 else None
    best_score = round(max(scores), 2)
    recent_change = (
        round(scores[-1] - scores[-2], 2) if len(scores) >= 2 else None
    )

    skill_agg: dict[str, dict] = {}
    topic_agg: dict[tuple[str, str], dict] = {}
    diff_agg: dict[str, dict] = {}
    trend: list[dict] = []

    for t in completed:
        trend.append(
            {
                "id": str(t.id),
                "title": t.title or t.topic,
                "date": (t.submitted_at or t.created_at).isoformat(),
                "score": round(float(t.score or 0.0), 2),
                "total_questions": t.total_questions,
                "difficulty": t.difficulty,
                "mode": t.assessment_mode,
            }
        )
        for sk in (t.per_skill_performance or []):
            name = sk.get("skill_name") or "General"
            b = skill_agg.setdefault(name, {"skill_name": name, "assigned": 0, "correct": 0, "attempted": 0})
            b["assigned"] += int(sk.get("assigned", 0))
            b["correct"] += int(sk.get("correct", 0))
            b["attempted"] += int(sk.get("attempted", 0))

        for tp in (t.per_topic_performance or []):
            key = (tp.get("skill_name") or "General", tp.get("topic") or "General")
            b = topic_agg.setdefault(key, {"skill_name": key[0], "topic": key[1], "assigned": 0, "correct": 0})
            b["assigned"] += int(tp.get("assigned", 0))
            b["correct"] += int(tp.get("correct", 0))

        for d, vals in (t.difficulty_performance or {}).items():
            b = diff_agg.setdefault(d, {"assigned": 0, "correct": 0, "attempted": 0})
            b["assigned"] += int(vals.get("assigned", 0))
            b["correct"] += int(vals.get("correct", 0))
            b["attempted"] += int(vals.get("attempted", 0))

    skills_out = [
        {
            **b,
            "score_percentage": round(b["correct"] / b["assigned"] * 100.0, 2) if b["assigned"] > 0 else 0.0,
        }
        for b in skill_agg.values()
    ]
    skills_out.sort(key=lambda x: (-x["score_percentage"], x["skill_name"]))

    weak_topics = [
        {
            **b,
            "score_percentage": round(b["correct"] / b["assigned"] * 100.0, 2) if b["assigned"] > 0 else 0.0,
        }
        for b in topic_agg.values()
        if b["assigned"] > 0 and (b["correct"] / b["assigned"]) < 0.7
    ]
    weak_topics.sort(key=lambda x: (x["score_percentage"], x["topic"]))

    diff_out = {
        d: {
            **vals,
            "score_percentage": round(vals["correct"] / vals["assigned"] * 100.0, 2) if vals["assigned"] > 0 else 0.0,
        }
        for d, vals in diff_agg.items()
    }

    return {
        "has_data": True,
        "completed_count": len(completed),
        "average_score": avg_score,
        "weighted_overall_accuracy": weighted_acc,
        "best_score": best_score,
        "total_questions_answered": total_attempted,
        "total_correct": total_correct,
        "total_time_spent_seconds": total_time,
        "recent_change_pct": recent_change,
        "trend": trend,
        "skill_breakdown": skills_out,
        "difficulty_breakdown": diff_out,
        "weak_topics": weak_topics[:10],
    }
