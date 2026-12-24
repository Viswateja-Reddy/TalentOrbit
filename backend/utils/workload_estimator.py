"""Deterministic integer-minute workload estimation, calendar capacity, and progress math."""

from datetime import date, timedelta
from typing import Iterable, Optional

WEEKDAY_NAME_TO_INDEX: dict[str, int] = {
    "monday": 0,
    "tuesday": 1,
    "wednesday": 2,
    "thursday": 3,
    "friday": 4,
    "saturday": 5,
    "sunday": 6,
}

# Fraction of available capacity kept for revision/catch-up buffer by pace
PACE_BUFFER_FRACTION: dict[str, float] = {
    "relaxed": 0.25,
    "balanced": 0.12,
    "intensive": 0.05,
}


def compute_study_dates(
    *,
    start_date: date,
    end_date: date,
    study_days: Iterable[str],
) -> list[date]:
    """Return sorted eligible study dates within [start_date, end_date] inclusive."""
    if end_date < start_date:
        raise ValueError("end_date must not be before start_date.")
    day_indices = {
        WEEKDAY_NAME_TO_INDEX[d.strip().lower()]
        for d in study_days
        if d.strip().lower() in WEEKDAY_NAME_TO_INDEX
    }
    if not day_indices:
        raise ValueError("At least one valid study weekday must be selected.")

    dates: list[date] = []
    cursor = start_date
    while cursor <= end_date:
        if cursor.weekday() in day_indices:
            dates.append(cursor)
        cursor += timedelta(days=1)
    return dates


def compute_end_date_for_weeks(start_date: date, duration_weeks: int) -> date:
    """Compute inclusive end date for exactly ``duration_weeks`` 7-day windows."""
    if duration_weeks < 1 or duration_weeks > 52:
        raise ValueError("duration_weeks must be between 1 and 52.")
    return start_date + timedelta(days=duration_weeks * 7 - 1)


def compute_capacity_minutes(
    *,
    start_date: date,
    end_date: date,
    study_days: Iterable[str],
    daily_minutes: int,
    learning_pace: str = "balanced",
) -> dict[str, int]:
    """Calculate exact total, usable, and buffer minutes across eligible study dates."""
    if daily_minutes < 15 or daily_minutes > 600:
        raise ValueError("daily_minutes must be between 15 and 600.")
    dates = compute_study_dates(
        start_date=start_date,
        end_date=end_date,
        study_days=study_days,
    )
    total_minutes = len(dates) * daily_minutes
    buffer_ratio = PACE_BUFFER_FRACTION.get(learning_pace.lower(), 0.12)
    buffer_minutes = int(round(total_minutes * buffer_ratio))
    usable_minutes = max(0, total_minutes - buffer_minutes)
    return {
        "available_study_days": len(dates),
        "total_available_minutes": total_minutes,
        "buffer_minutes": buffer_minutes,
        "usable_minutes": usable_minutes,
    }


def estimate_skill_effort_minutes(
    *,
    base_minutes: int,
    user_proficiency: Optional[float],
    target_proficiency: float,
) -> int:
    """Estimate learning effort in integer minutes scaled by relative proficiency gap."""
    if target_proficiency <= 0.0:
        return 0
    if user_proficiency is None:
        rel_gap = 1.0
    else:
        rel_gap = max(0.0, 1.0 - min(float(user_proficiency) / float(target_proficiency), 1.0))
    if rel_gap <= 0.0:
        return 0
    scaled = int(round(base_minutes * max(0.25, rel_gap)))
    return max(30, scaled)


def compute_effort_weighted_progress(
    tasks: list[dict],
) -> dict[str, float | int]:
    """Compute effort-weighted progress over required tasks.

    Example: 30 (done) + 60 (done) + 90 (pending) + 120 (pending)
      -> total=300, completed=90, effort_progress=30.0%, task_count_progress=50.0%
    """
    required = [t for t in tasks if t.get("is_required", True)]
    if not required:
        return {
            "total_required_tasks": 0,
            "completed_required_tasks": 0,
            "skipped_tasks": sum(1 for t in tasks if t.get("status") == "skipped"),
            "total_planned_minutes": 0,
            "completed_planned_minutes": 0,
            "progress_percentage": 0.0,
            "task_count_percentage": 0.0,
            "actual_logged_minutes": sum(int(t.get("actual_minutes_spent") or 0) for t in tasks),
        }

    total_min = sum(int(t.get("duration_minutes") or 0) for t in required)
    done_tasks = [t for t in required if t.get("status") == "completed"]
    done_min = sum(int(t.get("duration_minutes") or 0) for t in done_tasks)
    progress = round(min(100.0, max(0.0, (100.0 * done_min / total_min) if total_min > 0 else 0.0)), 2)
    count_pct = round(min(100.0, max(0.0, 100.0 * len(done_tasks) / len(required))), 2)

    return {
        "total_required_tasks": len(required),
        "completed_required_tasks": len(done_tasks),
        "skipped_tasks": sum(1 for t in tasks if t.get("status") == "skipped"),
        "total_planned_minutes": total_min,
        "completed_planned_minutes": done_min,
        "progress_percentage": progress,
        "task_count_percentage": count_pct,
        "actual_logged_minutes": sum(int(t.get("actual_minutes_spent") or 0) for t in tasks),
    }
