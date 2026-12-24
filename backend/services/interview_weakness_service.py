"""Cross-interview weakness detection with transparent prioritization (Phase 10.3, Improvement 9).

Thresholds (documented in docs/INTERVIEW_SCORING.md):
- < 2 evaluated questions: ``insufficient_evidence`` (never classifies as persistent weakness)
- Average score < 4.5/10 OR >= 3 recurring mistakes: ``critical``
- Average score < 6.0/10: ``high``
- Average score < 7.5/10: ``medium``
- Average score >= 7.5/10: ``low`` (strength)
"""

from collections import Counter
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from models.interview import Interview


def classify_weakness_priority(avg_score: float, evaluated_count: int, recurring_mistake_count: int) -> str:
    if evaluated_count < 2:
        return "insufficient_evidence"
    if avg_score < 4.5 or (avg_score < 6.0 and recurring_mistake_count >= 3):
        return "critical"
    if avg_score < 6.0:
        return "high"
    if avg_score < 7.5:
        return "medium"
    return "low"


async def analyze_interview_weaknesses(db: AsyncSession, *, user_id: uuid.UUID) -> dict:
    interviews = (
        await db.execute(
            select(Interview)
            .options(selectinload(Interview.responses))
            .where(
                Interview.user_id == user_id,
                Interview.status.in_(["completed", "expired"]),
            )
            .order_by(Interview.completed_at.asc().nulls_last(), Interview.created_at.asc())
        )
    ).scalars().all()

    skill_scores: dict[str, list[float]] = {}
    skill_missing: dict[str, Counter] = {}
    skill_mistakes: dict[str, Counter] = {}
    skill_skipped: Counter = Counter()
    all_missing: Counter = Counter()
    all_mistakes: Counter = Counter()

    for iv in interviews:
        for r in (iv.responses or []):
            skills = r.skill_names or []
            if r.is_skipped:
                for sk in skills:
                    skill_skipped[sk] += 1
                continue
            if r.evaluation_status != "evaluated" or r.answer_score is None:
                continue
            ev = r.evaluation or {}
            missing = ev.get("missing_concepts") or []
            mistakes = (ev.get("incorrect_concepts") or []) + (ev.get("misconceptions") or [])
            for m in missing:
                all_missing[m] += 1
            for ms in mistakes:
                all_mistakes[ms] += 1
            for sk in skills:
                if not sk:
                    continue
                skill_scores.setdefault(sk, []).append(float(r.answer_score))
                mc = skill_missing.setdefault(sk, Counter())
                msc = skill_mistakes.setdefault(sk, Counter())
                for m in missing:
                    mc[m] += 1
                for ms in mistakes:
                    msc[ms] += 1

    priority_rank = {"critical": 0, "high": 1, "medium": 2, "low": 3, "insufficient_evidence": 4}
    items = []
    for sk, scores in skill_scores.items():
        n = len(scores)
        avg = round(sum(scores) / n, 2)
        trend_delta = None
        if n >= 2:
            mid = max(1, n // 2)
            first_avg = sum(scores[:mid]) / len(scores[:mid])
            second_avg = sum(scores[mid:]) / len(scores[mid:])
            trend_delta = round(second_avg - first_avg, 2)
        recurring_miss = [m for m, c in skill_missing.get(sk, Counter()).most_common(5) if c >= 1]
        recurring_err = [m for m, c in skill_mistakes.get(sk, Counter()).most_common(5) if c >= 1]
        priority = classify_weakness_priority(avg, n, sum(skill_mistakes.get(sk, Counter()).values()))
        action = (
            "Practice fundamentals and retake a targeted interview"
            if priority in {"critical", "high"}
            else "Review missing concepts and attempt medium/hard questions"
            if priority == "medium"
            else "Collect more evaluated answers before classifying"
            if priority == "insufficient_evidence"
            else "Maintain mastery with occasional hard-difficulty practice"
        )
        items.append({
            "skill_name": sk,
            "average_score": avg,
            "percentage_score": round(avg * 10.0, 1),
            "evaluated_count": n,
            "skipped_count": int(skill_skipped.get(sk, 0)),
            "trend_delta": trend_delta,
            "trend_direction": (
                "improving" if (trend_delta is not None and trend_delta > 0.4)
                else "declining" if (trend_delta is not None and trend_delta < -0.4)
                else "stable" if trend_delta is not None
                else "insufficient_data"
            ),
            "recurring_missing_concepts": recurring_miss,
            "recurring_mistakes": recurring_err,
            "priority": priority,
            "recommended_action": action,
        })

    items.sort(key=lambda x: (priority_rank.get(x["priority"], 9), x["average_score"]))
    return {
        "thresholds": {
            "insufficient_evidence": "< 2 evaluated questions",
            "critical": "avg < 4.5/10 (or < 6.0 with >= 3 mistakes)",
            "high": "avg < 6.0/10",
            "medium": "avg < 7.5/10",
            "low": "avg >= 7.5/10",
        },
        "weaknesses": items,
        "frequently_missed_concepts": [
            {"concept": c, "count": cnt} for c, cnt in all_missing.most_common(12)
        ],
        "repeated_mistakes": [
            {"mistake": m, "count": cnt} for m, cnt in all_mistakes.most_common(12)
        ],
    }
