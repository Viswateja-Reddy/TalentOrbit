"""Exponential skill freshness & recency weighting (Phase 11).

Heuristics only (not claims about human forgetting).
Age = 0 -> 1.0, Age = 1 half-life -> 0.5, Age = 2 half-lives -> 0.25.
"""

from datetime import datetime, timezone
from typing import Optional

CATEGORY_HALF_LIFE_DAYS: dict[str, int] = {
    "programming": 180,
    "programming languages": 180,
    "frameworks": 120,
    "frameworks and libraries": 120,
    "web development": 120,
    "frontend": 120,
    "backend": 150,
    "databases": 180,
    "core cs": 240,
    "core computer science": 240,
    "cloud": 120,
    "cloud and devops": 120,
    "devops": 120,
    "tools": 120,
    "development tools": 120,
    "behavioral": 180,
    "soft skills": 180,
}
DEFAULT_HALF_LIFE_DAYS = 180


def get_half_life_days(category: Optional[str]) -> int:
    key = (category or "").strip().lower()
    for pat, days in CATEGORY_HALF_LIFE_DAYS.items():
        if pat in key:
            return days
    return DEFAULT_HALF_LIFE_DAYS


def compute_recency_weight(days_since: float, half_life_days: int = DEFAULT_HALF_LIFE_DAYS) -> float:
    if days_since <= 0:
        return 1.0
    hl = max(1, int(half_life_days))
    return round(float(2.0 ** (-float(days_since) / float(hl))), 6)


def classify_freshness(days_since: Optional[int], half_life_days: int = DEFAULT_HALF_LIFE_DAYS) -> str:
    if days_since is None:
        return "never_demonstrated"
    if days_since <= 14:
        return "recently_practiced"
    if days_since <= max(30, int(half_life_days * 0.5)):
        return "active"
    if days_since <= half_life_days:
        return "revision_suggested"
    if days_since <= half_life_days * 2:
        return "revision_recommended"
    return "stale_evidence"


def days_between(then: Optional[datetime], now: Optional[datetime] = None) -> Optional[int]:
    if then is None:
        return None
    ref = now or datetime.now(timezone.utc)
    t_utc = then.replace(tzinfo=timezone.utc) if then.tzinfo is None else then.astimezone(timezone.utc)
    r_utc = ref.replace(tzinfo=timezone.utc) if ref.tzinfo is None else ref.astimezone(timezone.utc)
    return max(0, (r_utc - t_utc).days)
