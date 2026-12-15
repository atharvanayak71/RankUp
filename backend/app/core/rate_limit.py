"""In-memory sliding-window rate limiter for auth and sensitive endpoints.

Trade-off: counters live in-process (per Render web worker) and reset on restart
or spin-down, which is acceptable on a single free-tier instance. Upgrade path:
replace the backing store with Redis (INCR/ZSET) or PostgreSQL when scaling out.
"""

from collections import deque
import math
import threading
import time

from fastapi import Request, status

from app.core.config import get_settings
from app.core.errors import AppError


class SlidingWindowRateLimiter:
    """Thread-safe sliding-window rate limiter keyed by bucket string."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._buckets: dict[str, deque[float]] = {}
        self._ops = 0

    def reset(self) -> None:
        with self._lock:
            self._buckets.clear()
            self._ops = 0

    def check(self, key: str, *, limit: int, window_seconds: int) -> None:
        """Record an attempt under `key` or raise 429 RATE_LIMITED with Retry-After."""
        now = time.monotonic()
        cutoff = now - window_seconds

        with self._lock:
            dq = self._buckets.get(key)
            if dq is None:
                dq = deque()
                self._buckets[key] = dq

            while dq and dq[0] <= cutoff:
                dq.popleft()

            if len(dq) >= limit:
                retry_after = max(1, math.ceil(dq[0] + window_seconds - now))
                raise AppError(
                    code="RATE_LIMITED",
                    message="Too many requests. Please try again later.",
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    headers={"Retry-After": str(retry_after)},
                )

            dq.append(now)
            self._ops += 1
            if self._ops % 512 == 0:
                self._prune_expired(now)

    def _prune_expired(self, now: float) -> None:
        # Remove completely idle buckets older than 1 hour to keep memory bounded.
        stale_cutoff = now - 3600
        stale_keys = [
            bucket_key
            for bucket_key, dq in self._buckets.items()
            if not dq or dq[-1] <= stale_cutoff
        ]
        for bucket_key in stale_keys:
            del self._buckets[bucket_key]


_limiter = SlidingWindowRateLimiter()


def get_rate_limiter() -> SlidingWindowRateLimiter:
    return _limiter


def reset_rate_limiter() -> None:
    _limiter.reset()


def get_client_ip(request: Request) -> str:
    """Return client IP from socket, or X-Forwarded-For only if TRUST_PROXY_HEADERS=true."""
    settings = get_settings()
    if settings.TRUST_PROXY_HEADERS:
        forwarded_for = request.headers.get("x-forwarded-for", "")
        if forwarded_for:
            first_ip = forwarded_for.split(",", 1)[0].strip()
            if first_ip:
                return first_ip
    if request.client and request.client.host:
        return request.client.host
    return "unknown"
