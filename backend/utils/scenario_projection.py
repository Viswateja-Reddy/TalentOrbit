"""Deterministic, isolated Career Scenario Simulation & Strategy Engine (Phase 12).

NEVER mutates authoritative learner records, Career Twin state, or evidence.
All projections are explicitly labeled as heuristic, conditional assumptions.
"""

import math
from typing import Optional

from utils.readiness_scoring import compute_role_skill_readiness

LEARNING_STRATEGIES: dict[str, dict] = {
    "balanced": {
        "name": "Balanced Preparation",
        "description": "Distribute time evenly across foundational learning, hands-on practice, assessments, interviews, and revision.",
        "allocation": {"foundations": 25, "practice": 25, "projects": 15, "assessments": 15, "interviews": 10, "revision": 10},
    },
    "weakness_first": {
        "name": "Weakness-First",
        "description": "Prioritize demonstrated weaknesses and largest skill gaps before broadening coverage.",
        "allocation": {"foundations": 35, "practice": 30, "projects": 10, "assessments": 10, "interviews": 5, "revision": 10},
    },
    "high_impact": {
        "name": "High-Impact Skills",
        "description": "Target skills offering the highest modeled readiness increase per study hour.",
        "allocation": {"foundations": 20, "practice": 30, "projects": 15, "assessments": 15, "interviews": 10, "revision": 10},
    },
    "prerequisite_first": {
        "name": "Prerequisite-First",
        "description": "Build foundational concepts that unlock multiple downstream role requirements.",
        "allocation": {"foundations": 45, "practice": 20, "projects": 10, "assessments": 10, "interviews": 5, "revision": 10},
    },
    "evidence_focused": {
        "name": "Assessment & Interview Focused",
        "description": "Prioritize independent verification through practice assessments and evaluated mock interviews.",
        "allocation": {"foundations": 10, "practice": 15, "projects": 10, "assessments": 30, "interviews": 25, "revision": 10},
    },
    "deadline_focused": {
        "name": "Deadline-Focused Preparation",
        "description": "Maximize feasible high-priority coverage within an approaching deadline.",
        "allocation": {"foundations": 15, "practice": 30, "projects": 5, "assessments": 20, "interviews": 20, "revision": 10},
    },
}


def compute_study_capacity(
    duration_weeks: int,
    study_days_per_week: int,
    daily_minutes: int,
    pace_buffer_ratio: float = 0.15,
) -> dict:
    """Exact study-capacity calculation (e.g., 12 wks × 5 days × 120 min = 7,200 min = 120 hrs)."""
    w = max(0, int(duration_weeks))
    d = max(0, min(7, int(study_days_per_week)))
    m = max(0, min(480, int(daily_minutes)))
    buf = max(0.0, min(0.4, float(pace_buffer_ratio)))
    total_minutes = w * d * m
    total_hours = round(total_minutes / 60.0, 2)
    usable_hours = round(total_hours * (1.0 - buf), 2)
    return {
        "duration_weeks": w,
        "study_days_per_week": d,
        "daily_minutes": m,
        "total_minutes": total_minutes,
        "total_hours": total_hours,
        "usable_hours": usable_hours,
        "pace_buffer_ratio": buf,
    }


def project_skill_gain(
    current_proficiency: float,
    target_proficiency: float,
    allocated_hours: float,
    learning_rate_k: float = 0.08,
) -> float:
    """Heuristic diminishing-returns model: P(h) = P0 + (Ptarget - P0) * (1 - exp(-k * h)).

    Zero hours strictly yields current_proficiency (no unsupported learning gains).
    """
    p0 = max(0.0, min(100.0, float(current_proficiency)))
    pt = max(p0, min(100.0, float(target_proficiency)))
    h = max(0.0, float(allocated_hours))
    if h == 0.0 or pt <= p0:
        return round(p0, 2)
    k = max(0.001, min(0.5, float(learning_rate_k)))
    val = p0 + (pt - p0) * (1.0 - math.exp(-k * h))
    return round(max(0.0, min(100.0, val)), 2)


def validate_custom_allocation(allocation: dict[str, float]) -> dict[str, float]:
    keys = ["foundations", "practice", "projects", "assessments", "interviews", "revision"]
    cleaned = {k: max(0.0, float(allocation.get(k, 0.0))) for k in keys}
    total = round(sum(cleaned.values()), 2)
    if abs(total - 100.0) > 0.01:
        raise ValueError(f"Custom strategy allocation must sum to 100% (got {total}%).")
    return cleaned


def compute_skill_sensitivity(requirements: list[dict]) -> list[dict]:
    """Calculate exact counterfactual readiness deltas for +5pp, +10pp, and reaching target."""
    base_res = compute_role_skill_readiness(requirements)
    base_score = base_res["score"] or 0.0
    impacts = []

    for idx, req in enumerate(requirements):
        cur = float(req.get("current_proficiency") or 0.0)
        target = float(req.get("target_proficiency") or 70.0)

        def _delta_for(new_val: float) -> float:
            copied = [dict(r) for r in requirements]
            copied[idx]["current_proficiency"] = max(0.0, min(100.0, new_val))
            sim = compute_role_skill_readiness(copied)["score"] or 0.0
            return round(sim - base_score, 2)

        d5 = _delta_for(cur + 5.0)
        d10 = _delta_for(cur + 10.0)
        d_target = _delta_for(max(cur, target))
        gap = max(0.0, target - cur)
        est_hours = round(max(1.0, gap * 0.45), 1) if gap > 0 else 0.0
        eff = round(d_target / est_hours, 3) if est_hours > 0 else 0.0

        impacts.append({
            "skill_id": str(req.get("skill_id") or req.get("skill_name")),
            "skill_name": req.get("skill_name"),
            "current_proficiency": round(cur, 2),
            "target_proficiency": round(target, 2),
            "importance_weight": float(req.get("importance_weight") or 0.5),
            "gap": round(gap, 2),
            "delta_plus_5": d5,
            "delta_plus_10": d10,
            "delta_to_target": d_target,
            "estimated_hours": est_hours,
            "impact_per_hour": eff,
        })

    impacts.sort(key=lambda x: x["delta_to_target"], reverse=True)
    return impacts


def simulate_strategy_outcome(
    *,
    requirements: list[dict],
    strategy_id: str,
    usable_hours: float,
    custom_allocation: Optional[dict[str, float]] = None,
    learning_rate_k: float = 0.08,
) -> dict:
    """Project conditional readiness under an isolated copy of requirements."""
    if strategy_id == "custom":
        alloc = validate_custom_allocation(custom_allocation or {})
        meta = {"name": "Custom Strategy", "description": "User-defined time allocation."}
    else:
        meta = LEARNING_STRATEGIES.get(strategy_id, LEARNING_STRATEGIES["balanced"])
        alloc = meta["allocation"]

    base_res = compute_role_skill_readiness(requirements)
    base_score = base_res["score"] or 0.0

    # Effective learning hours weighted toward skill-building components
    skill_time_ratio = (alloc["foundations"] + alloc["practice"] + alloc["projects"] + alloc["revision"] * 0.5) / 100.0
    eff_skill_hours = max(0.0, float(usable_hours) * skill_time_ratio)

    # Order/weight skills according to strategy
    work = [dict(r) for r in requirements]
    weights = []
    for r in work:
        cur = float(r.get("current_proficiency") or 0.0)
        tgt = float(r.get("target_proficiency") or 70.0)
        gap = max(0.0, tgt - cur)
        imp = max(0.1, float(r.get("importance_weight") or 0.5))
        if gap <= 0:
            weights.append(0.0)
        elif strategy_id == "weakness_first":
            weights.append(gap ** 1.3)
        elif strategy_id in {"high_impact", "deadline_focused"}:
            weights.append(gap * imp * imp)
        elif strategy_id == "prerequisite_first":
            weights.append(imp * (1.2 if gap > 20 else 1.0))
        else:
            weights.append(gap * imp)

    w_sum = sum(weights)
    projected_reqs = []
    skills_addressed = 0
    for r, w in zip(work, weights):
        cur = float(r.get("current_proficiency") or 0.0)
        tgt = float(r.get("target_proficiency") or 70.0)
        alloc_h = (eff_skill_hours * (w / w_sum)) if w_sum > 0 else 0.0
        new_p = project_skill_gain(cur, tgt, alloc_h, learning_rate_k=learning_rate_k)
        if new_p > cur:
            skills_addressed += 1
        projected_reqs.append({**r, "current_proficiency": new_p})

    proj_res = compute_role_skill_readiness(projected_reqs)
    proj_score = proj_res["score"] or 0.0

    # Conditional assumption band (conservative 0.65× rate, optimistic 1.35× rate)
    def _band_score(mult: float) -> float:
        adj = []
        for r, w in zip(work, weights):
            cur = float(r.get("current_proficiency") or 0.0)
            tgt = float(r.get("target_proficiency") or 70.0)
            alloc_h = (eff_skill_hours * (w / w_sum)) if w_sum > 0 else 0.0
            adj.append({**r, "current_proficiency": project_skill_gain(cur, tgt, alloc_h * mult, learning_rate_k)})
        return compute_role_skill_readiness(adj)["score"] or 0.0

    return {
        "strategy_id": strategy_id,
        "strategy_name": meta["name"],
        "description": meta["description"],
        "allocation": alloc,
        "usable_hours": round(usable_hours, 2),
        "effective_skill_hours": round(eff_skill_hours, 2),
        "baseline_score": base_score,
        "projected_score": proj_score,
        "conservative_score": _band_score(0.65),
        "optimistic_score": _band_score(1.35),
        "projected_improvement_pts": round(proj_score - base_score, 2),
        "skills_addressed": skills_addressed,
        "remaining_missing_skills": proj_res["missing_skills"],
        "feasibility": (
            "high" if usable_hours >= 60 else "moderate" if usable_hours >= 25 else "tight"
        ),
        "assumption_note": "Conditional heuristic projection assuming consistent study and subsequent verification.",
    }
