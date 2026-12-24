"""Pure deterministic scoring engine for Phase 9 assessments.

The LLM is NEVER used for scoring, marks calculation, or correctness evaluation.
"""

from typing import Optional

SCORING_POLICY_VERSION = "standard_v1"


def performance_band(score_pct: float) -> str:
    if score_pct >= 85.0:
        return "Strong performance"
    if score_pct >= 70.0:
        return "Good performance"
    if score_pct >= 50.0:
        return "Developing"
    return "Needs practice"


def evidence_note_for_count(total_assigned: int) -> str:
    if total_assigned < 5:
        return "Limited evidence — complete more questions for a reliable estimate."
    if total_assigned < 10:
        return "Preliminary estimate based on 5–9 questions."
    if total_assigned < 20:
        return "Moderate evidence based on 10–19 questions."
    return "Stronger evidence based on 20+ questions."


def evaluate_assessment(
    questions: list,
    *,
    negative_marking_enabled: bool = False,
    negative_mark_penalty: float = 0.25,
) -> dict:
    """Evaluate persisted PracticeTestQuestion rows deterministically."""
    total = len(questions)
    correct = 0
    incorrect = 0
    unanswered = 0
    earned_raw = 0.0
    penalty = float(negative_mark_penalty) if negative_marking_enabled else 0.0

    skill_buckets: dict[str, dict] = {}
    topic_buckets: dict[tuple[str, str], dict] = {}
    diff_buckets: dict[str, dict] = {}
    question_results: list[dict] = []

    for q in questions:
        sel = (q.selected_option_id or "").strip().lower() or None
        ans = (q.correct_option_id or "").strip().lower()
        diff = (q.difficulty or "medium").lower()
        sk_name = q.skill_name or "General"
        tp_name = q.topic or "General"

        sb = skill_buckets.setdefault(
            sk_name,
            {
                "skill_name": sk_name,
                "skill_id": str(q.skill_id) if getattr(q, "skill_id", None) else None,
                "assigned": 0,
                "attempted": 0,
                "correct": 0,
                "incorrect": 0,
                "unanswered": 0,
                "difficulty_distribution": {"easy": 0, "medium": 0, "hard": 0},
            },
        )
        tb = topic_buckets.setdefault(
            (sk_name, tp_name),
            {"topic": tp_name, "skill_name": sk_name, "assigned": 0, "attempted": 0, "correct": 0},
        )
        db = diff_buckets.setdefault(
            diff, {"assigned": 0, "attempted": 0, "correct": 0, "incorrect": 0, "unanswered": 0}
        )

        sb["assigned"] += 1
        sb["difficulty_distribution"][diff] = sb["difficulty_distribution"].get(diff, 0) + 1
        tb["assigned"] += 1
        db["assigned"] += 1

        if sel is None or q.answer_status == "cleared":
            unanswered += 1
            sb["unanswered"] += 1
            db["unanswered"] += 1
            is_ok: Optional[bool] = None
        elif sel == ans:
            correct += 1
            earned_raw += 1.0
            sb["attempted"] += 1
            sb["correct"] += 1
            tb["attempted"] += 1
            tb["correct"] += 1
            db["attempted"] += 1
            db["correct"] += 1
            is_ok = True
        else:
            incorrect += 1
            earned_raw -= penalty
            sb["attempted"] += 1
            sb["incorrect"] += 1
            tb["attempted"] += 1
            db["attempted"] += 1
            db["incorrect"] += 1
            is_ok = False

        question_results.append({"id": q.id, "is_correct": is_ok})

    attempted = correct + incorrect
    max_marks = float(total)
    # Bound displayed percentage safely to [0.0, 100.0] while preserving raw earned_marks
    raw_pct = (earned_raw / max_marks * 100.0) if max_marks > 0 else 0.0
    score_pct = round(max(0.0, min(100.0, raw_pct)), 2)
    attempt_rate = round((attempted / max_marks * 100.0), 2) if max_marks > 0 else 0.0
    attempt_accuracy = round((correct / attempted * 100.0), 2) if attempted > 0 else None

    per_skill: list[dict] = []
    for sb in skill_buckets.values():
        s_pct = round((sb["correct"] / sb["assigned"] * 100.0), 2) if sb["assigned"] > 0 else 0.0
        s_acc = round((sb["correct"] / sb["attempted"] * 100.0), 2) if sb["attempted"] > 0 else None
        per_skill.append(
            {
                **sb,
                "score_percentage": s_pct,
                "attempted_accuracy": s_acc,
                "performance_band": performance_band(s_pct),
                "evidence_note": evidence_note_for_count(sb["assigned"]),
            }
        )
    per_skill.sort(key=lambda x: (-x["score_percentage"], x["skill_name"]))

    per_topic: list[dict] = []
    for tb in topic_buckets.values():
        t_pct = round((tb["correct"] / tb["assigned"] * 100.0), 2) if tb["assigned"] > 0 else 0.0
        per_topic.append({**tb, "score_percentage": t_pct})
    per_topic.sort(key=lambda x: (x["score_percentage"], x["topic"]))

    diff_perf: dict[str, dict] = {}
    for d, vals in diff_buckets.items():
        d_pct = round((vals["correct"] / vals["assigned"] * 100.0), 2) if vals["assigned"] > 0 else 0.0
        diff_perf[d] = {**vals, "score_percentage": d_pct}

    return {
        "total_questions": total,
        "attempted_questions": attempted,
        "correct_answers": correct,
        "incorrect_answers": incorrect,
        "unanswered_questions": unanswered,
        "earned_marks": round(earned_raw, 4),
        "max_marks": max_marks,
        "score": score_pct,
        "attempt_rate": attempt_rate,
        "attempt_accuracy": attempt_accuracy,
        "scoring_policy": "negative_marking_v1" if negative_marking_enabled else SCORING_POLICY_VERSION,
        "per_skill_performance": per_skill,
        "per_topic_performance": per_topic,
        "difficulty_performance": diff_perf,
        "question_results": question_results,
    }
