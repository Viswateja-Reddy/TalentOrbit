"""Deterministic skill gap scoring and prioritization math (independent of LLMs).

All internal proficiency values stay in [0.0, 1.0].
Overall alignment percentage formula:
    100 * sum(W_i * min(U_i / R_i, 1.0)) / sum(W_i)
Missing, unrated, and needs_review skills receive 0 recorded credit while remaining
explicitly distinguishable from confirmed zero proficiency (`recorded_zero`).
"""

from typing import Optional

from schemas.skill_gap import PriorityGroup, SkillEvaluationItem, SkillGapSummaryCounts


def compute_skill_metrics(
    *,
    user_proficiency: Optional[float],
    target_proficiency: float,
    weight: float,
) -> tuple[float, float, float, float]:
    """Return ``(absolute_gap, fulfillment, relative_gap, weighted_gap)``."""
    if target_proficiency <= 0.0 or target_proficiency > 1.0:
        raise ValueError("target_proficiency must be in (0.0, 1.0].")
    if weight <= 0.0:
        raise ValueError("weight must be strictly positive.")

    if user_proficiency is None:
        return (
            round(target_proficiency, 4),
            0.0,
            1.0,
            round(weight * 1.0, 4),
        )

    clamped_u = max(0.0, min(1.0, float(user_proficiency)))
    abs_gap = max(0.0, target_proficiency - clamped_u)
    fulfillment = min(clamped_u / target_proficiency, 1.0)
    rel_gap = 1.0 - fulfillment
    weighted_gap = weight * rel_gap
    return (
        round(abs_gap, 4),
        round(fulfillment, 6),
        round(rel_gap, 6),
        round(weighted_gap, 4),
    )


def classify_priority_group(item: SkillEvaluationItem) -> PriorityGroup:
    """Assign mutually exclusive, transparent priority group."""
    if item.status == "sufficient":
        return "Already Satisfied"
    if item.status in ("unrated", "needs_review"):
        return "Needs Review"
    score = item.priority_score
    if score >= 1.0 or (item.requirement_type == "required" and item.status in ("missing", "recorded_zero")):
        return "High Priority"
    if score >= 0.4:
        return "Medium Priority"
    return "Low Priority"


def compute_weighted_alignment(items: list[SkillEvaluationItem]) -> Optional[float]:
    """Compute weighted Skill Alignment Percentage over scorable requirements.

    Returns ``None`` if there are no scorable requirements (never returns misleading 0% or 100%).
    """
    scorable = [
        it
        for it in items
        if it.requirement_type in ("required", "recommended")
        and it.importance_weight is not None
        and it.importance_weight > 0.0
        and it.target_proficiency is not None
        and it.target_proficiency > 0.0
    ]
    if not scorable:
        return None

    total_weight = sum(float(it.importance_weight) for it in scorable)
    if total_weight <= 0.0:
        return None

    weighted_sum = sum(
        float(it.importance_weight) * float(it.fulfillment or 0.0)
        for it in scorable
    )
    return round(100.0 * weighted_sum / total_weight, 2)


def compute_evidence_coverage(items: list[SkillEvaluationItem]) -> Optional[float]:
    """Percentage of scorable skills with a confirmed recorded numeric proficiency."""
    scorable = [
        it
        for it in items
        if it.requirement_type in ("required", "recommended")
        and it.importance_weight is not None
        and it.importance_weight > 0.0
    ]
    if not scorable:
        return None
    rated = sum(
        1
        for it in scorable
        if it.status in ("sufficient", "needs_improvement", "recorded_zero")
    )
    return round(100.0 * rated / len(scorable), 2)


def summarize_skills(items: list[SkillEvaluationItem]) -> SkillGapSummaryCounts:
    scorable = [it for it in items if it.requirement_type in ("required", "recommended")]
    return SkillGapSummaryCounts(
        total_scorable_skills=len(scorable),
        total_required_skills=sum(1 for it in scorable if it.requirement_type == "required"),
        total_recommended_skills=sum(1 for it in scorable if it.requirement_type == "recommended"),
        sufficient_skills=sum(1 for it in scorable if it.status == "sufficient"),
        underdeveloped_skills=sum(1 for it in scorable if it.status == "needs_improvement"),
        missing_skills=sum(1 for it in scorable if it.status == "missing"),
        recorded_zero_skills=sum(1 for it in scorable if it.status == "recorded_zero"),
        unrated_skills=sum(1 for it in scorable if it.status == "unrated"),
        needs_review_skills=sum(1 for it in scorable if it.status == "needs_review"),
        additional_skills=sum(1 for it in items if it.requirement_type == "additional"),
    )


def build_category_radar(items: list[SkillEvaluationItem]) -> list[dict]:
    """Compute weighted current vs target percentages per skill category for radar chart."""
    buckets: dict[str, dict[str, float]] = {}
    for it in items:
        if it.requirement_type not in ("required", "recommended"):
            continue
        if not it.target_proficiency or not it.importance_weight:
            continue
        cat = it.category or "General"
        b = buckets.setdefault(cat, {"w": 0.0, "cur": 0.0, "tgt": 0.0})
        w = float(it.importance_weight)
        b["w"] += w
        b["cur"] += w * (float(it.user_proficiency) if it.user_proficiency is not None else 0.0)
        b["tgt"] += w * float(it.target_proficiency)

    rows = []
    for cat, b in sorted(buckets.items()):
        if b["w"] <= 0:
            continue
        rows.append(
            {
                "category": cat,
                "current": round(100.0 * b["cur"] / b["w"], 1),
                "target": round(100.0 * b["tgt"] / b["w"], 1),
            }
        )
    return rows


def rank_priorities(items: list[SkillEvaluationItem]) -> list[SkillEvaluationItem]:
    """Deterministically rank actionable improvement skills."""
    actionable = [
        it
        for it in items
        if it.requirement_type in ("required", "recommended")
        and it.status in ("missing", "recorded_zero", "needs_improvement")
    ]
    actionable.sort(
        key=lambda it: (
            -float(it.priority_score),
            0 if it.requirement_type == "required" else 1,
            it.name.lower(),
        )
    )
    return actionable
