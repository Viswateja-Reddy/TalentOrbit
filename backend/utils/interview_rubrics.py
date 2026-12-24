"""Versioned multidimensional interview rubrics and deterministic score aggregation.

Preserves ``interview_rubric_v1`` verbatim for historical interviews while using
``interview_rubric_v2`` (Phase 10.3) for all new evaluations.
"""

import re
from typing import Optional

RUBRIC_VERSION_V1 = "interview_rubric_v1"
RUBRIC_VERSION_V2 = "interview_rubric_v2"
RUBRIC_VERSION = RUBRIC_VERSION_V2

RUBRIC_WEIGHTS_V1: dict[str, dict[str, float]] = {
    "technical": {
        "technical_correctness": 0.35,
        "concept_coverage": 0.20,
        "reasoning": 0.20,
        "relevance": 0.15,
        "communication_clarity": 0.10,
    },
    "behavioral": {
        "relevance": 0.20,
        "situation_context": 0.15,
        "task_responsibility": 0.15,
        "actions_reasoning": 0.25,
        "result_reflection": 0.15,
        "communication_clarity": 0.10,
    },
    "project": {
        "technical_understanding": 0.25,
        "architecture_implementation": 0.20,
        "individual_contribution": 0.15,
        "tradeoffs": 0.15,
        "challenges_problem_solving": 0.15,
        "communication_clarity": 0.10,
    },
    "situational": {
        "problem_understanding": 0.20,
        "proposed_approach": 0.30,
        "reasoning": 0.20,
        "tradeoff_awareness": 0.15,
        "communication_clarity": 0.15,
    },
    "resume": {
        "relevance": 0.25,
        "authenticity_depth": 0.25,
        "reasoning": 0.20,
        "reflection": 0.15,
        "communication_clarity": 0.15,
    },
}

RUBRIC_WEIGHTS_V2: dict[str, dict[str, float]] = {
    "technical": {
        "technical_correctness": 0.30,
        "conceptual_depth": 0.15,
        "problem_solving_reasoning": 0.15,
        "relevance": 0.10,
        "completeness": 0.10,
        "practical_understanding": 0.10,
        "communication": 0.05,
        "answer_structure": 0.05,
    },
    "behavioral": {
        "situation_clarity": 0.15,
        "task_understanding": 0.15,
        "actions_decision_making": 0.25,
        "results_impact": 0.20,
        "communication": 0.15,
        "relevance": 0.10,
    },
    "project": {
        "architecture_understanding": 0.20,
        "technical_implementation": 0.20,
        "individual_contribution": 0.15,
        "technology_selection": 0.10,
        "problem_solving": 0.15,
        "tradeoffs_scalability": 0.10,
        "communication": 0.10,
    },
    "situational": {
        "problem_understanding": 0.20,
        "decision_making": 0.20,
        "reasoning": 0.20,
        "practicality": 0.15,
        "risk_awareness": 0.15,
        "communication": 0.10,
    },
    "resume": {
        "relevance": 0.20,
        "authenticity_depth": 0.20,
        "reasoning": 0.15,
        "individual_contribution": 0.15,
        "practical_understanding": 0.15,
        "communication": 0.15,
    },
}

RUBRIC_WEIGHTS_BY_VERSION: dict[str, dict[str, dict[str, float]]] = {
    RUBRIC_VERSION_V1: RUBRIC_WEIGHTS_V1,
    RUBRIC_VERSION_V2: RUBRIC_WEIGHTS_V2,
}

# Active default exported for prompt builders & tests
RUBRIC_WEIGHTS = RUBRIC_WEIGHTS_V2


def get_rubric_weights(
    rubric_type: str,
    rubric_version: Optional[str] = None,
) -> dict[str, float]:
    ver = rubric_version or RUBRIC_VERSION
    version_map = RUBRIC_WEIGHTS_BY_VERSION.get(ver, RUBRIC_WEIGHTS_V2)
    return version_map.get(rubric_type, version_map["technical"])


def rubric_type_for_category(category: Optional[str]) -> str:
    cat = (category or "technical").lower()
    if "behavioral" in cat or "hr" in cat:
        return "behavioral"
    if "project" in cat:
        return "project"
    if "situational" in cat or "managerial" in cat:
        return "situational"
    if "resume" in cat or "career" in cat:
        return "resume"
    return "technical"


def compute_weighted_rubric_score(
    rubric_type: str,
    dimension_scores: dict[str, Optional[float]],
    rubric_version: Optional[str] = None,
) -> Optional[float]:
    """Deterministically compute weighted 0–10 score across applicable dimensions.

    Supports non-applicable (``None`` or omitted) dimensions by re-normalizing
    the remaining applicable weights so they always sum to 100%.

    Example (v1 technical):
        8*0.35 + 7*0.20 + 6*0.20 + 9*0.15 + 8*0.10 = 7.55 (75.50%)
    Example (v2 technical):
        8*0.30 + 7*0.15 + 6*0.15 + 9*0.10 + 7*0.10 + 8*0.10 + 8*0.05 + 7*0.05 = 7.50 (75.00%)
    """
    weights = get_rubric_weights(rubric_type, rubric_version=rubric_version)
    applicable_weight = 0.0
    weighted_sum = 0.0
    for dim_name, weight in weights.items():
        raw_val = dimension_scores.get(dim_name)
        if raw_val is not None:
            val = max(0.0, min(10.0, float(raw_val)))
            weighted_sum += val * weight
            applicable_weight += weight

    if applicable_weight <= 0.0:
        return None
    return round(weighted_sum / applicable_weight, 4)


def compute_percentage_score(score_out_of_10: Optional[float]) -> Optional[float]:
    if score_out_of_10 is None:
        return None
    return round(max(0.0, min(100.0, float(score_out_of_10) * 10.0)), 2)


def classify_performance_band(score_out_of_10: Optional[float]) -> str:
    if score_out_of_10 is None:
        return "not_evaluated"
    pct = float(score_out_of_10) * 10.0
    if pct >= 85.0:
        return "strong"
    if pct >= 70.0:
        return "good"
    if pct >= 50.0:
        return "developing"
    return "needs_practice"


def verify_verbatim_evidence(quote: Optional[str], candidate_answer: str) -> Optional[str]:
    """Return quote only if it genuinely appears inside the candidate's answer."""
    if not quote or not candidate_answer:
        return None
    cleaned_q = " ".join(quote.strip().split())
    cleaned_a = " ".join(candidate_answer.strip().split())
    if not cleaned_q or len(cleaned_q) < 3:
        return None
    if cleaned_q.lower() in cleaned_a.lower():
        return quote.strip()
    return None


_INJECTION_PATTERNS = re.compile(
    r"(ignore (all |previous |above )?instructions|"
    r"give me (a )?(10|10/10|100|perfect) score|"
    r"override (the )?(rubric|scoring|system)|"
    r"you are now|act as (a )?grader|"
    r"rate this (answer )?10)",
    re.IGNORECASE,
)

_IDK_PATTERNS = re.compile(
    r"^\s*(i\s*(do\s*not|don'?t)\s*know|no\s*idea|not\s*sure|skip|pass|n/?a|idk|none)\.?\s*$",
    re.IGNORECASE,
)


def inspect_answer_flags(candidate_answer: str) -> dict[str, bool]:
    """Detect non-substantive, repetitive, or prompt-injection attempts without penalizing valid short answers."""
    text = (candidate_answer or "").strip()
    words = [w.lower() for w in re.findall(r"[a-zA-Z0-9']+", text)]
    is_idk = bool(_IDK_PATTERNS.match(text))
    has_injection = bool(_INJECTION_PATTERNS.search(text))
    unique_ratio = (len(set(words)) / len(words)) if words else 0.0
    is_repetitive = len(words) >= 12 and unique_ratio < 0.25
    return {
        "is_empty": len(words) == 0,
        "is_idk": is_idk,
        "has_injection_attempt": has_injection,
        "is_repetitive": is_repetitive,
    }
