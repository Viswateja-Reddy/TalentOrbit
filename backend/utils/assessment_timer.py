"""Server-authoritative UTC timing utilities for timed assessments."""

from datetime import datetime, timedelta, timezone
from typing import Optional


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def ensure_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def compute_expiry(started_at: datetime, time_limit_seconds: int) -> datetime:
    return ensure_utc(started_at) + timedelta(seconds=time_limit_seconds)


def compute_remaining_seconds(
    expires_at: Optional[datetime],
    now: Optional[datetime] = None,
) -> Optional[int]:
    if expires_at is None:
        return None
    ref = ensure_utc(now) or utc_now()
    delta = (ensure_utc(expires_at) - ref).total_seconds()
    return max(0, int(delta))


def is_expired(
    expires_at: Optional[datetime],
    now: Optional[datetime] = None,
) -> bool:
    if expires_at is None:
        return False
    ref = ensure_utc(now) or utc_now()
    return ref >= ensure_utc(expires_at)


def compute_time_spent_seconds(
    started_at: Optional[datetime],
    ended_at: datetime,
    time_limit_seconds: Optional[int] = None,
) -> int:
    if started_at is None:
        return 0
    elapsed = max(0, int((ensure_utc(ended_at) - ensure_utc(started_at)).total_seconds()))
    if time_limit_seconds is not None:
        return min(elapsed, time_limit_seconds)
    return elapsed
