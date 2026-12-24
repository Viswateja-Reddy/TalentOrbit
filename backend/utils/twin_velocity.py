"""Learning velocity & trend classification utilities (Phase 11)."""

from typing import Optional


def compute_learning_velocity(
    previous_score: Optional[float],
    current_score: Optional[float],
    elapsed_days: float,
) -> Optional[float]:
    """Return weekly velocity in percentage points/week: (delta / days) * 7.

    Example: 50% -> 65% in 21 days = +5.0 pp/week.
    """
    if previous_score is None or current_score is None or elapsed_days <= 0:
        return None
    delta = float(current_score) - float(previous_score)
    return round((delta / float(elapsed_days)) * 7.0, 2)


def classify_trend(
    points: list[float],
    velocity_per_week: Optional[float] = None,
) -> str:
    """Classify proficiency trend conservatively (requires >= 2 demonstrated points)."""
    if len(points) < 2:
        return "recently_established" if len(points) == 1 else "insufficient_history"
    delta = float(points[-1]) - float(points[0])
    if delta >= 4.0 or (velocity_per_week is not None and velocity_per_week >= 1.5):
        return "improving"
    if delta <= -4.0 or (velocity_per_week is not None and velocity_per_week <= -1.5):
        return "declining"
    return "stable"
