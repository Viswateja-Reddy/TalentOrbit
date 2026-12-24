"""Real-time assessment inventory & availability service."""

from typing import Optional

from services.assessment_question_bank_service import filter_question_bank
from utils.assessment_selector import compute_difficulty_quotas, compute_feasible_distribution


def compute_inventory_availability(
    *,
    skills: Optional[list[str]] = None,
    topics: Optional[list[str]] = None,
    role_title: Optional[str] = None,
    difficulty: str = "mixed",
    requested_count: int = 10,
    seen_ids: Optional[set[str]] = None,
    prior_accuracy: Optional[float] = None,
    self_rating: Optional[float] = None,
) -> dict:
    """Compute exact matching question inventory without exposing answer keys."""
    pool = filter_question_bank(skills=skills, topics=topics, role_title=role_title)
    seen = seen_ids or set()

    by_diff = {"easy": 0, "medium": 0, "hard": 0}
    unseen_total = 0
    previously_attempted = 0
    for q in pool:
        d = q.get("difficulty", "medium")
        by_diff[d] = by_diff.get(d, 0) + 1
        if q.get("id") in seen:
            previously_attempted += 1
        else:
            unseen_total += 1

    if difficulty in {"easy", "medium", "hard"}:
        max_supported = by_diff.get(difficulty, 0)
    else:
        max_supported = len(pool)

    planned = min(requested_count, max_supported)
    ideal_quotas = compute_difficulty_quotas(
        planned,
        difficulty,
        prior_accuracy=prior_accuracy,
        self_rating=self_rating,
    ) if planned > 0 else {"easy": 0, "medium": 0, "hard": 0}
    feasible_dist, quota_adjusted = compute_feasible_distribution(
        target_count=planned,
        ideal_quotas=ideal_quotas,
        available_by_diff=by_diff,
        strict_difficulty=(difficulty in {"easy", "medium", "hard"}),
    )

    return {
        "total_matching": len(pool),
        "available_easy": by_diff["easy"],
        "available_medium": by_diff["medium"],
        "available_hard": by_diff["hard"],
        "available_unseen": unseen_total,
        "previously_attempted": previously_attempted,
        "max_supported_count": max_supported,
        "planned_count": planned,
        "insufficient_inventory": max_supported < requested_count,
        "ideal_distribution": ideal_quotas,
        "feasible_distribution": feasible_dist,
        "quota_adjusted": quota_adjusted,
    }
