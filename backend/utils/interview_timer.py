"""Server-authoritative UTC timing utilities for mock interviews."""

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


def compute_deadline(started_at: datetime, duration_seconds: int) -> datetime:
    return ensure_utc(started_at) + timedelta(seconds=duration_seconds)


def compute_remaining_seconds(
    deadline_at: Optional[datetime],
    *,
    paused_at: Optional[datetime] = None,
    now: Optional[datetime] = None,
) -> Optional[int]:
    if deadline_at is None:
        return None
    ref = ensure_utc(paused_at) if paused_at is not None else (ensure_utc(now) or utc_now())
    delta = (ensure_utc(deadline_at) - ref).total_seconds()
    return max(0, int(delta))


def is_expired(
    deadline_at: Optional[datetime],
    *,
    paused_at: Optional[datetime] = None,
    now: Optional[datetime] = None,
) -> bool:
    if deadline_at is None or paused_at is not None:
        return False
    ref = ensure_utc(now) or utc_now()
    return ref >= ensure_utc(deadline_at)
