"""Bounded process-local sliding-window rate limiter for auth endpoints.

Note: This limiter is process-local and intended for single-worker local
development. Multi-worker production deployments should use a shared store
(such as Redis or an API gateway rate limiter).
"""

from collections import deque
import threading
import time

from fastapi import HTTPException, Request, status

from core.config import settings

MAX_TRACKED_KEYS = 10_000


class InMemoryRateLimiter:
    """Thread-safe bounded sliding-window rate limiter."""

    def __init__(self, max_requests: int, window_seconds: int, max_keys: int = MAX_TRACKED_KEYS):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.max_keys = max_keys
        self._buckets: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def check(self, key: str) -> tuple[bool, int]:
        """Record a request for ``key`` and return ``(allowed, retry_after_seconds)``."""
        now = time.monotonic()
        cutoff = now - self.window_seconds

        with self._lock:
            # Bound memory growth by evicting oldest keys when full
            if key not in self._buckets and len(self._buckets) >= self.max_keys:
                stale_keys = [k for k, q in self._buckets.items() if not q or q[-1] <= cutoff]
                for stale in stale_keys:
                    del self._buckets[stale]
                if len(self._buckets) >= self.max_keys:
                    oldest_key = next(iter(self._buckets))
                    del self._buckets[oldest_key]

            bucket = self._buckets.setdefault(key, deque())
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()

            if len(bucket) >= self.max_requests:
                retry_after = max(1, int(self.window_seconds - (now - bucket[0])) + 1)
                return False, retry_after

            bucket.append(now)
            return True, 0

    def reset(self) -> None:
        with self._lock:
            self._buckets.clear()


auth_rate_limiter = InMemoryRateLimiter(
    max_requests=settings.AUTH_RATE_LIMIT_MAX_REQUESTS,
    window_seconds=settings.AUTH_RATE_LIMIT_WINDOW_SECONDS,
)


def enforce_auth_rate_limit(bucket_name: str):
    """Return a FastAPI dependency that throttles requests per client IP and bucket.

    Uses ``request.client.host`` directly without trusting arbitrary forwarded IP headers.
    """

    async def _dependency(request: Request) -> None:
        if not settings.AUTH_RATE_LIMIT_ENABLED:
            return
        client_host = request.client.host if request.client else "unknown"
        key = f"{bucket_name}:{client_host}"
        allowed, retry_after = auth_rate_limiter.check(key)
        if not allowed:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many authentication requests. Please try again later.",
                headers={"Retry-After": str(retry_after)},
            )

    return _dependency
