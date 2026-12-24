"""Deterministic Career Twin proficiency & confidence scoring (Phase 11).

All scores use a bounded 0–100 scale internally, rounding only for presentation.
Never produces NaN or Infinity. Never treats null/missing evidence as zero.
"""

import math
from typing import Optional

SCORING_VERSION = "twin_scoring_v1"

# Configurable initial engineering heuristics (NOT validated psychometric weights)
SOURCE_WEIGHTS: dict[str, float] = {
    "self_reported": 0.15,
    "assessment": 0.40,
    "interview": 0.35,
    "project": 0.10,
}

CONFIDENCE_WEIGHTS: dict[str, float] = {
    "volume": 0.30,
    "diversity": 0.20,
    "recency": 0.20,
    "coverage": 0.20,
    "quality": 0.10,
}


def clamp_score(value: Optional[float]) -> Optional[float]:
    if value is None:
        return None
    f = float(value)
    if math.isnan(f) or math.isinf(f):
        return None
    return max(0.0, min(100.0, f))


def compute_weighted_source_average(items: list[dict]) -> Optional[float]:
    """Compute source_score = SUM(score * effective_weight) / SUM(effective_weight).

    Each item expects ``score`` (0–100) and optional weights:
    ``reliability_weight``, ``recency_weight``, ``quality_weight``, ``independence_weight`` (all 0–1).
    """
    num = 0.0
    den = 0.0
    for it in items:
        sc = clamp_score(it.get("score"))
        if sc is None:
            continue
        rw = max(0.0, min(1.0, float(it.get("reliability_weight", 1.0))))
        rec = max(0.0, min(1.0, float(it.get("recency_weight", 1.0))))
        qw = max(0.0, min(1.0, float(it.get("quality_weight", 1.0))))
        ind = max(0.0, min(1.0, float(it.get("independence_weight", 1.0))))
        eff = rw * rec * qw * ind
        if eff <= 0.0:
            continue
        num += sc * eff
        den += eff
    if den <= 0.0:
        return None
    return round(max(0.0, min(100.0, num / den)), 2)


def compute_proficiency_triple(
    *,
    self_reported_score: Optional[float] = None,
    assessment_score: Optional[float] = None,
    interview_score: Optional[float] = None,
    project_score: Optional[float] = None,
    weights: Optional[dict[str, float]] = None,
) -> dict:
    """Compute (self_reported, demonstrated, estimated) + full deterministic explanation.

    Worked example (80 self, 70 assessment, 60 interview, no project):
    - demonstrated = (70*0.40 + 60*0.35) / (0.40 + 0.35) = 65.33%
    - estimated    = (80*0.15 + 70*0.40 + 60*0.35) / (0.15 + 0.40 + 0.35) = 67.78%
    """
    w = weights or SOURCE_WEIGHTS
    available = {
        "self_reported": clamp_score(self_reported_score),
        "assessment": clamp_score(assessment_score),
        "interview": clamp_score(interview_score),
        "project": clamp_score(project_score),
    }

    # Demonstrated excludes self_reported strictly
    demo_num = 0.0
    demo_den = 0.0
    for src in ("assessment", "interview", "project"):
        val = available[src]
        if val is not None and w.get(src, 0.0) > 0.0:
            demo_num += val * w[src]
            demo_den += w[src]
    demonstrated = round(demo_num / demo_den, 2) if demo_den > 0.0 else None

    # Combined / estimated uses all available sources normalized
    est_num = 0.0
    est_den = 0.0
    contributions: dict[str, dict] = {}
    for src in ("self_reported", "assessment", "interview", "project"):
        val = available[src]
        if val is not None and w.get(src, 0.0) > 0.0:
            est_num += val * w[src]
            est_den += w[src]
    estimated = round(est_num / est_den, 2) if est_den > 0.0 else None

    for src in ("self_reported", "assessment", "interview", "project"):
        val = available[src]
        base_w = w.get(src, 0.0)
        norm_w = round(base_w / est_den, 4) if (val is not None and est_den > 0.0) else 0.0
        contributions[src] = {
            "score": round(val, 2) if val is not None else None,
            "configured_weight": base_w,
            "normalized_weight": norm_w,
            "weighted_contribution": round(val * norm_w, 2) if val is not None else None,
        }

    return {
        "self_reported_score": round(available["self_reported"], 2) if available["self_reported"] is not None else None,
        "demonstrated_score": demonstrated,
        "estimated_score": estimated,
        "scoring_version": SCORING_VERSION,
        "contributions": contributions,
        "available_weight_sum": round(est_den, 4),
        "is_demonstrated": demonstrated is not None,
    }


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


def compute_evidence_confidence(
    *,
    independent_evidence_count: int,
    source_diversity_count: int,
    avg_recency_weight: float,
    avg_topic_coverage: float,
    avg_quality_weight: float,
    has_demonstrated_evidence: bool,
) -> dict:
    """Calculate separate evidence-strength confidence score (0–100)."""
    if not has_demonstrated_evidence or independent_evidence_count <= 0:
        return {
            "confidence_score": 10.0 if independent_evidence_count == 0 else 15.0,
            "confidence_band": "very_low",
            "status_label": "Unverified — no demonstrated evidence",
            "factors": {
                "volume": 0.0,
                "diversity": 0.0,
                "recency": 0.0,
                "coverage": 0.0,
                "quality": 0.0,
            },
            "reason": "Complete at least one scored assessment or evaluated interview question to verify proficiency.",
        }

    # Diminishing returns curve for volume (saturates ~6 independent items)
    volume_f = min(1.0, 1.0 - math.exp(-independent_evidence_count / 2.2))
    # Source diversity out of 3 demonstrated sources (assessment, interview, project)
    diversity_f = min(1.0, source_diversity_count / 3.0)
    recency_f = max(0.0, min(1.0, float(avg_recency_weight)))
    coverage_f = max(0.0, min(1.0, float(avg_topic_coverage)))
    quality_f = max(0.0, min(1.0, float(avg_quality_weight)))

    raw = 100.0 * (
        volume_f * CONFIDENCE_WEIGHTS["volume"]
        + diversity_f * CONFIDENCE_WEIGHTS["diversity"]
        + recency_f * CONFIDENCE_WEIGHTS["recency"]
        + coverage_f * CONFIDENCE_WEIGHTS["coverage"]
        + quality_f * CONFIDENCE_WEIGHTS["quality"]
    )
    score = round(max(0.0, min(100.0, raw)), 2)
    band = classify_confidence_band(score)
    return {
        "confidence_score": score,
        "confidence_band": band,
        "status_label": f"{band.replace('_', ' ').title()} evidence confidence",
        "factors": {
            "volume": round(volume_f, 3),
            "diversity": round(diversity_f, 3),
            "recency": round(recency_f, 3),
            "coverage": round(coverage_f, 3),
            "quality": round(quality_f, 3),
        },
        "reason": (
            f"Based on {independent_evidence_count} independent evidence item(s) across "
            f"{source_diversity_count} demonstrated source(s)."
        ),
    }


def detect_ambiguous_combined_skill(name: str) -> list[str]:
    """Detect combined manual skill entries like 'SQL, React, Java, DSA'."""
    if not name or ("," not in name and ";" not in name and "/" not in name):
        return []
    # Preserve legitimate slashes like CI/CD, HTML/CSS, TCP/IP
    safe_slash = {"ci/cd", "tcp/ip", "i/o", "ui/ux", "a/b"}
    if name.strip().lower() in safe_slash:
        return []
    raw_parts = [p.strip() for p in name.replace(";", ",").split(",") if p.strip()]
    if len(raw_parts) >= 2:
        return raw_parts
    return []
