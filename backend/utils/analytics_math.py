"""Deterministic, pure mathematical utilities for Phase 13 Analytics.

All formulas safely handle ``None``, genuine zeros, empty arrays, zero
denominators, single observations, negative changes, and constant inputs.
"""

from datetime import date, timedelta
import math
from typing import Optional


def safe_pct(numerator: float, denominator: float, *, clamp: bool = True) -> Optional[float]:
    """Compute percentage safely; returns ``None`` when denominator <= 0."""
    if denominator is None or numerator is None:
        return None
    d = float(denominator)
    if d <= 0.0 or math.isnan(d) or math.isinf(d):
        return None
    n = float(numerator)
    if math.isnan(n) or math.isinf(n):
        return None
    val = (n / d) * 100.0
    if clamp:
        val = max(0.0, min(100.0, val))
    return round(val, 2)


def compute_assessment_accuracies(attempts: list[dict]) -> dict:
    """Distinguish weighted question-level accuracy from unweighted test average.

    Worked example:
        Test A: 8 / 10 (80.0%)
        Test B: 15 / 20 (75.0%)
        Weighted question-level accuracy = 23 / 30 * 100 = 76.67%
        Unweighted average test accuracy = (80 + 75) / 2 = 77.50%
    """
    total_correct = 0.0
    total_questions = 0.0
    test_pcts: list[float] = []
    for att in attempts:
        c = att.get("correct")
        t = att.get("total")
        if c is None or t is None or float(t) <= 0:
            continue
        c_f = max(0.0, min(float(t), float(c)))
        t_f = float(t)
        total_correct += c_f
        total_questions += t_f
        test_pcts.append((c_f / t_f) * 100.0)

    weighted = safe_pct(total_correct, total_questions)
    unweighted = round(sum(test_pcts) / len(test_pcts), 2) if test_pcts else None
    return {
        "weighted_question_accuracy_pct": weighted,
        "unweighted_average_test_accuracy_pct": unweighted,
        "total_correct": int(total_correct),
        "total_questions": int(total_questions),
        "sample_tests": len(test_pcts),
    }


def compute_period_delta(previous: Optional[float], current: Optional[float]) -> dict:
    """Compute absolute percentage-point change and relative % improvement separately.

    Worked example:
        Previous = 60%, Current = 75%
        absolute_change_pts = +15.0
        relative_improvement_pct = +25.0
    """
    if previous is None or current is None:
        return {
            "previous": previous,
            "current": current,
            "absolute_change": None,
            "relative_change_pct": None,
            "direction": "insufficient_data",
        }
    p = float(previous)
    c = float(current)
    abs_delta = round(c - p, 2)
    rel_pct = round(((c - p) / abs(p)) * 100.0, 2) if p != 0.0 else None
    direction = "up" if abs_delta > 0 else "down" if abs_delta < 0 else "flat"
    return {
        "previous": round(p, 2),
        "current": round(c, 2),
        "absolute_change": abs_delta,
        "relative_change_pct": rel_pct,
        "direction": direction,
    }


def compute_scheduled_adherence(completed_scheduled_days: int, scheduled_days: int) -> Optional[float]:
    """Scheduled-day adherence % (planned rest days excluded from denominator).

    Worked example:
        8 completed / 10 scheduled = 80.0%
    """
    return safe_pct(max(0, int(completed_scheduled_days)), max(0, int(scheduled_days)))


def compute_effort_weighted_progress(completed_minutes: float, total_minutes: float) -> Optional[float]:
    """Effort-weighted roadmap completion %.

    Worked example:
        (30 + 60) / 300 * 100 = 30.0%
    """
    return safe_pct(max(0.0, float(completed_minutes)), max(0.0, float(total_minutes)))


def compute_goal_progress(
    starting_value: float,
    target_value: float,
    current_value: float,
    *,
    lower_is_better: bool = False,
) -> float:
    """Goal progress % handling zero start and lower-is-better metrics safely.

    Worked example:
        start=40, target=80, current=60 -> (60 - 40) / (80 - 40) * 100 = 50.0%
    """
    s = float(starting_value)
    t = float(target_value)
    c = float(current_value)
    if lower_is_better:
        if s <= t:
            return 100.0 if c <= t else 0.0
        pct = ((s - c) / (s - t)) * 100.0
    else:
        if t <= s:
            return 100.0 if c >= t else 0.0
        pct = ((c - s) / (t - s)) * 100.0
    return round(max(0.0, min(100.0, pct)), 2)


def compute_evaluated_average(scores: list[Optional[float]]) -> dict:
    """Exclude unavailable/None evaluations instead of converting them to zero.

    Worked example:
        [80, None, 60] -> average = 70.0%, coverage = 66.67%
    """
    total = len(scores)
    valid = [float(s) for s in scores if s is not None and not math.isnan(float(s)) and not math.isinf(float(s))]
    avg = round(sum(valid) / len(valid), 2) if valid else None
    cov = safe_pct(len(valid), total) if total > 0 else 0.0
    return {
        "average_score": avg,
        "evaluated_count": len(valid),
        "total_count": total,
        "coverage_pct": cov,
    }


def compute_streaks(active_dates: set[date], *, today: Optional[date] = None) -> dict:
    """Compute current streak and longest streak from canonical local dates."""
    if not active_dates:
        return {"current_streak": 0, "longest_streak": 0, "active_days": 0}
    sorted_days = sorted(active_dates)
    longest = 1
    run = 1
    for i in range(1, len(sorted_days)):
        if sorted_days[i] == sorted_days[i - 1] + timedelta(days=1):
            run += 1
            if run > longest:
                longest = run
        else:
            run = 1

    ref = today or sorted_days[-1]
    cur = 0
    cursor = ref if ref in active_dates else (ref - timedelta(days=1))
    while cursor in active_dates:
        cur += 1
        cursor -= timedelta(days=1)

    return {
        "current_streak": cur,
        "longest_streak": longest,
        "active_days": len(active_dates),
    }


def compute_safe_pearson(xs: list[float], ys: list[float], *, min_samples: int = 5) -> dict:
    """Return Pearson r only when paired observations >= min_samples and variance > 0."""
    pairs = [(float(x), float(y)) for x, y in zip(xs, ys) if x is not None and y is not None]
    n = len(pairs)
    if n < min_samples:
        return {
            "correlation": None,
            "sample_size": n,
            "status": "insufficient_samples",
            "note": f"Need at least {min_samples} paired observations (have {n}).",
        }
    mx = sum(p[0] for p in pairs) / n
    my = sum(p[1] for p in pairs) / n
    num = sum((x - mx) * (y - my) for x, y in pairs)
    dx = math.sqrt(sum((x - mx) ** 2 for x, _ in pairs))
    dy = math.sqrt(sum((y - my) ** 2 for _, y in pairs))
    if dx == 0.0 or dy == 0.0:
        return {
            "correlation": None,
            "sample_size": n,
            "status": "constant_values",
            "note": "Values do not vary enough to calculate correlation.",
        }
    r = max(-1.0, min(1.0, num / (dx * dy)))
    return {
        "correlation": round(r, 4),
        "sample_size": n,
        "status": "computed",
        "note": "Statistical association only — correlation does not prove causation.",
    }


def compute_conservative_projection(
    current_score: Optional[float],
    weekly_velocity: Optional[float],
    *,
    horizon_weeks: int = 8,
    min_observations: int = 2,
    observation_count: int = 0,
) -> dict:
    """Bounded diminishing-returns projection (0..100) with conservative/expected/optimistic bands."""
    if current_score is None or observation_count < min_observations or weekly_velocity is None:
        return {
            "available": False,
            "reason": f"Requires at least {min_observations} historical observations (have {observation_count}).",
            "horizon_weeks": horizon_weeks,
            "points": [],
        }

    base = max(0.0, min(100.0, float(current_score)))
    vel = max(-10.0, min(15.0, float(weekly_velocity)))
    points = []
    for w in range(1, horizon_weeks + 1):
        # Apply gentle diminishing returns toward 100
        headroom = max(0.0, 100.0 - base)
        def _step(mult: float) -> float:
            if vel <= 0:
                return round(max(0.0, min(100.0, base + vel * mult * (1.0 - math.exp(-0.25 * w)) * 2.0)), 2)
            gain = headroom * (1.0 - math.exp(-((vel * mult) / max(10.0, headroom)) * w))
            return round(max(0.0, min(100.0, base + gain)), 2)

        points.append({
            "week": w,
            "conservative": _step(0.6),
            "expected": _step(1.0),
            "optimistic": _step(1.35),
        })
    return {
        "available": True,
        "baseline_score": round(base, 2),
        "weekly_velocity": round(vel, 2),
        "observation_count": observation_count,
        "horizon_weeks": horizon_weeks,
        "points": points,
        "assumption_note": "Conservative heuristic projection with diminishing returns — not a hiring probability or guarantee.",
    }
