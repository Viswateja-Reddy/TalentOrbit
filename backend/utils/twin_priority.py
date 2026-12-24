"""Personalized Career Twin improvement priority engine (Phase 11).

Weights:
- role_importance: 30%
- skill_gap_severity: 30%
- recurring_weakness: 15%
- revision_urgency: 15%
- evidence_uncertainty: 10%
"""

from typing import Optional

PRIORITY_WEIGHTS: dict[str, float] = {
    "role_importance": 0.30,
    "skill_gap_severity": 0.30,
    "recurring_weakness": 0.15,
    "revision_urgency": 0.15,
    "evidence_uncertainty": 0.10,
}


def compute_improvement_priority(
    *,
    role_importance: float,
    demonstrated_score: Optional[float],
    estimated_score: Optional[float],
    confidence_score: float,
    freshness_status: str,
    target_proficiency: float = 75.0,
    recurring_weakness_factor: float = 0.0,
) -> dict:
    """Return normalized 0–100 priority score, band, and actionable next step."""
    ri = max(0.0, min(1.0, float(role_importance)))
    ref_score = demonstrated_score if demonstrated_score is not None else estimated_score
    if ref_score is None:
        gap_sev = 0.5
    else:
        gap_sev = max(0.0, min(1.0, (target_proficiency - float(ref_score)) / max(1.0, target_proficiency)))
    rw = max(0.0, min(1.0, float(recurring_weakness_factor)))
    rev_urg = {
        "recently_practiced": 0.0,
        "active": 0.15,
        "revision_suggested": 0.45,
        "revision_recommended": 0.75,
        "stale_evidence": 1.0,
        "never_demonstrated": 0.35,
    }.get(freshness_status, 0.3)
    uncertainty = max(0.0, min(1.0, 1.0 - (float(confidence_score) / 100.0)))

    score = round(
        100.0 * (
            ri * PRIORITY_WEIGHTS["role_importance"]
            + gap_sev * PRIORITY_WEIGHTS["skill_gap_severity"]
            + rw * PRIORITY_WEIGHTS["recurring_weakness"]
            + rev_urg * PRIORITY_WEIGHTS["revision_urgency"]
            + uncertainty * PRIORITY_WEIGHTS["evidence_uncertainty"]
        ),
        2,
    )
    band = (
        "critical" if score >= 70.0
        else "high" if score >= 50.0
        else "medium" if score >= 30.0
        else "low"
    )

    if demonstrated_score is None:
        if estimated_score is not None and estimated_score >= 70.0:
            action = "Verify your self-rated proficiency with an independent practice assessment."
        else:
            action = "Complete a practice assessment or mock interview to establish demonstrated proficiency."
    elif demonstrated_score >= 75.0 and confidence_score < 40.0:
        action = "Strong early evidence — collect additional independent attempts to boost confidence."
    elif freshness_status in {"revision_recommended", "stale_evidence"}:
        action = "Revise core concepts and refresh evidence with a short quiz or mock question."
    elif demonstrated_score < 55.0:
        action = "Prioritize structured study, hands-on practice, and targeted mock interview review."
    else:
        action = "Keep practicing medium/hard scenarios to reach target mastery."

    return {
        "priority_score": score,
        "priority_band": band,
        "recommended_action": action,
    }
