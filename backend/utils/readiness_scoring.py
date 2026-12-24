"""Deterministic, versioned Career Readiness scoring engine (Phase 12).

All weights are configurable initial engineering heuristics — NOT validated
hiring probabilities or employment guarantees.
Never produces values outside [0, 100], NaN, or Infinity.
"""

import math
from typing import Optional

READINESS_VERSION = "readiness_v1"

READINESS_COMPONENT_WEIGHTS: dict[str, float] = {
    "skills": 0.45,
    "assessments": 0.20,
    "interviews": 0.15,
    "roadmap": 0.10,
    "projects": 0.05,
    "consistency": 0.05,
}

PREPARATION_WEIGHTS: dict[str, float] = {
    "roadmap_effort": 0.35,
    "topic_coverage": 0.20,
    "milestones": 0.15,
    "assessment_coverage": 0.15,
    "interview_coverage": 0.15,
}

IMPORTANCE_FALLBACK: dict[str, float] = {
    "critical": 1.00,
    "high": 0.75,
    "medium": 0.50,
    "supporting": 0.25,
}


def clamp_pct(value: Optional[float]) -> Optional[float]:
    if value is None:
        return None
    f = float(value)
    if math.isnan(f) or math.isinf(f):
        return None
    return max(0.0, min(100.0, f))


def classify_confidence_band(score: float) -> str:
    s = max(0.0, min(100.0, float(score)))
    if s >= 90.0:
        return "very_high"
    if s >= 75.0:
        return "high"
    if s >= 50.0:
        return "moderate"
    if s >= 25.0:
        return "low"
    return "very_low"


def classify_readiness_band(
    score: Optional[float],
    confidence_score: float,
    has_sufficient_evidence: bool = True,
) -> str:
    if score is None or not has_sufficient_evidence or confidence_score < 20.0:
        return "insufficient_evidence"
    s = max(0.0, min(100.0, float(score)))
    if s >= 85.0:
        return "strong_preparation"
    if s >= 70.0:
        return "well_prepared"
    if s >= 50.0:
        return "progressing"
    if s >= 25.0:
        return "developing"
    return "foundation_required"


def compute_role_skill_readiness(requirements: list[dict]) -> dict:
    """Calculate weighted target-role skill attainment with target saturation.

    Each item expects: ``skill_id``, ``skill_name``, ``target_proficiency`` (>0),
    ``importance_weight`` (>0), and ``current_proficiency`` (0–100 or None).

    Worked example:
        Python: 70/80 * 1.0 = 0.875
        SQL:    60/75 * 0.8 = 0.640
        Docker: 20/50 * 0.5 = 0.200
        Total = 1.715 / 2.3 * 100 = 74.57%
    """
    if not requirements:
        return {
            "score": None,
            "evaluated_only_score": None,
            "total_weight": 0.0,
            "verified_weight": 0.0,
            "coverage_pct": 0.0,
            "skills_meeting_target": 0,
            "total_required_skills": 0,
            "missing_skills": [],
            "skill_details": [],
        }

    seen_ids: set[str] = set()
    total_weight = 0.0
    verified_weight = 0.0
    weighted_sum_full = 0.0
    weighted_sum_eval = 0.0
    meeting_target = 0
    missing_skills: list[str] = []
    details: list[dict] = []

    for req in requirements:
        sid = str(req.get("skill_id") or req.get("skill_name"))
        if sid in seen_ids:
            continue
        seen_ids.add(sid)

        target = float(req.get("target_proficiency") or 70.0)
        if target <= 0.0:
            target = 70.0
        weight = float(req.get("importance_weight") or 0.5)
        if weight <= 0.0:
            continue

        raw_cur = clamp_pct(req.get("current_proficiency"))
        is_verified = raw_cur is not None
        attainment = min(raw_cur / target, 1.0) if is_verified else 0.0
        weighted_contrib = attainment * weight

        total_weight += weight
        weighted_sum_full += weighted_contrib
        if is_verified:
            verified_weight += weight
            weighted_sum_eval += weighted_contrib
            if raw_cur >= target:
                meeting_target += 1
        else:
            missing_skills.append(req.get("skill_name") or sid)

        details.append({
            "skill_id": sid,
            "skill_name": req.get("skill_name") or sid,
            "category": req.get("category") or "General",
            "current_proficiency": round(raw_cur, 2) if raw_cur is not None else None,
            "target_proficiency": round(target, 2),
            "importance_weight": round(weight, 3),
            "attainment": round(attainment, 4),
            "weighted_contribution": round(weighted_contrib, 4),
            "gap": round(max(0.0, target - (raw_cur or 0.0)), 2),
            "meets_target": bool(is_verified and raw_cur >= target),
            "is_verified": is_verified,
        })

    if total_weight <= 0.0:
        return {
            "score": None,
            "evaluated_only_score": None,
            "total_weight": 0.0,
            "verified_weight": 0.0,
            "coverage_pct": 0.0,
            "skills_meeting_target": 0,
            "total_required_skills": 0,
            "missing_skills": [],
            "skill_details": [],
        }

    full_score = round(max(0.0, min(100.0, (weighted_sum_full / total_weight) * 100.0)), 2)
    eval_only = (
        round(max(0.0, min(100.0, (weighted_sum_eval / verified_weight) * 100.0)), 2)
        if verified_weight > 0.0
        else None
    )
    coverage_pct = round((verified_weight / total_weight) * 100.0, 2)

    return {
        "score": full_score,
        "evaluated_only_score": eval_only,
        "total_weight": round(total_weight, 4),
        "verified_weight": round(verified_weight, 4),
        "coverage_pct": coverage_pct,
        "skills_meeting_target": meeting_target,
        "total_required_skills": len(details),
        "missing_skills": missing_skills,
        "skill_details": details,
    }


def compute_weighted_readiness(
    component_scores: dict[str, Optional[float]],
    component_meta: Optional[dict[str, dict]] = None,
    weights: Optional[dict[str, float]] = None,
) -> dict:
    """Aggregate weighted readiness across eligible non-overlapping components.

    Worked example (all available):
        75*0.45 + 80*0.20 + 70*0.15 + 60*0.10 + 85*0.05 + 90*0.05 = 75.00%
    """
    w = weights or READINESS_COMPONENT_WEIGHTS
    meta = component_meta or {}
    avail_weight = 0.0
    weighted_sum = 0.0

    for comp, cfg_w in w.items():
        val = clamp_pct(component_scores.get(comp))
        if val is not None and cfg_w > 0.0:
            weighted_sum += val * cfg_w
            avail_weight += cfg_w

    observed_score = (
        round(max(0.0, min(100.0, weighted_sum / avail_weight)), 2)
        if avail_weight > 0.0
        else None
    )
    supported_contrib = round(max(0.0, min(100.0, weighted_sum)), 2)

    breakdown: list[dict] = []
    for comp, cfg_w in w.items():
        val = clamp_pct(component_scores.get(comp))
        m = meta.get(comp) or {}
        is_eligible = val is not None and cfg_w > 0.0
        eff_w = round(cfg_w / avail_weight, 4) if (is_eligible and avail_weight > 0.0) else 0.0
        breakdown.append({
            "component": comp,
            "score": round(val, 2) if val is not None else None,
            "configured_weight": cfg_w,
            "effective_weight": eff_w,
            "weighted_contribution": round(val * eff_w, 2) if is_eligible else None,
            "full_scale_contribution": round(val * cfg_w, 2) if is_eligible else 0.0,
            "eligible": is_eligible,
            "evidence_count": int(m.get("evidence_count") or 0),
            "exclusion_reason": None if is_eligible else (m.get("exclusion_reason") or "No eligible independent evidence"),
            "explanation": m.get("explanation") or "",
        })

    return {
        "observed_readiness_score": observed_score,
        "evidence_supported_contribution": supported_contrib,
        "available_weight_sum": round(avail_weight, 4),
        "evidence_coverage_pct": round(avail_weight * 100.0, 2),
        "components": breakdown,
        "calculation_version": READINESS_VERSION,
    }


def compute_preparation_progress(
    *,
    roadmap_effort_pct: Optional[float] = None,
    topic_coverage_pct: Optional[float] = None,
    milestone_pct: Optional[float] = None,
    assessment_coverage_pct: Optional[float] = None,
    interview_coverage_pct: Optional[float] = None,
) -> dict:
    """Compute separate preparation progress (0–100) — distinct from demonstrated readiness."""
    inputs = {
        "roadmap_effort": clamp_pct(roadmap_effort_pct),
        "topic_coverage": clamp_pct(topic_coverage_pct),
        "milestones": clamp_pct(milestone_pct),
        "assessment_coverage": clamp_pct(assessment_coverage_pct),
        "interview_coverage": clamp_pct(interview_coverage_pct),
    }
    num = 0.0
    den = 0.0
    for k, w in PREPARATION_WEIGHTS.items():
        if inputs[k] is not None:
            num += inputs[k] * w
            den += w
    score = round(max(0.0, min(100.0, num / den)), 2) if den > 0.0 else 0.0
    return {
        "preparation_progress_score": score,
        "has_roadmap": roadmap_effort_pct is not None,
        "available_weight_sum": round(den, 4),
        "components": inputs,
    }


def compute_readiness_confidence(
    *,
    skill_coverage_pct: float,
    independent_evidence_count: int,
    avg_freshness_score: float,
    source_diversity_count: int,
    reliability_score: float,
) -> dict:
    """Calculate separate Readiness Confidence score (0–100)."""
    cov_f = max(0.0, min(1.0, float(skill_coverage_pct) / 100.0))
    vol_f = min(1.0, 1.0 - math.exp(-max(0, independent_evidence_count) / 4.0)) if independent_evidence_count > 0 else 0.0
    fresh_f = max(0.0, min(1.0, float(avg_freshness_score) / 100.0))
    div_f = min(1.0, max(0, source_diversity_count) / 4.0)
    rel_f = max(0.0, min(1.0, float(reliability_score) / 100.0))

    raw = 100.0 * (cov_f * 0.35 + vol_f * 0.20 + fresh_f * 0.15 + div_f * 0.15 + rel_f * 0.15)
    score = round(max(0.0, min(100.0, raw)), 2)
    return {
        "confidence_score": score,
        "confidence_band": classify_confidence_band(score),
        "factors": {
            "skill_coverage": round(cov_f, 3),
            "independent_volume": round(vol_f, 3),
            "freshness": round(fresh_f, 3),
            "source_diversity": round(div_f, 3),
            "reliability": round(rel_f, 3),
        },
    }


def compute_transition_overlap(
    current_reqs: list[dict],
    target_reqs: list[dict],
    user_skill_map: dict[str, float],
) -> dict:
    """Compute weighted skill overlap and transferable attainment between two roles."""
    cur_ids = {str(r["skill_id"]) for r in current_reqs}
    total_target_w = 0.0
    shared_w = 0.0
    shared_skills = []
    additional_skills = []

    for r in target_reqs:
        sid = str(r["skill_id"])
        w = max(0.0, float(r.get("importance_weight") or 0.5))
        total_target_w += w
        cur_prof = clamp_pct(user_skill_map.get(sid))
        if sid in cur_ids:
            shared_w += w
            shared_skills.append({
                "skill_id": sid,
                "skill_name": r["skill_name"],
                "importance_weight": w,
                "current_proficiency": cur_prof,
                "target_proficiency": float(r.get("target_proficiency") or 70.0),
            })
        else:
            additional_skills.append({
                "skill_id": sid,
                "skill_name": r["skill_name"],
                "importance_weight": w,
                "current_proficiency": cur_prof,
                "target_proficiency": float(r.get("target_proficiency") or 70.0),
            })

    overlap_pct = round((shared_w / total_target_w) * 100.0, 2) if total_target_w > 0.0 else 0.0
    return {
        "weighted_overlap_pct": overlap_pct,
        "shared_skills": shared_skills,
        "additional_skills": additional_skills,
        "shared_count": len(shared_skills),
        "additional_count": len(additional_skills),
    }
