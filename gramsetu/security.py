from __future__ import annotations

import logging
import time
from collections import deque

logger = logging.getLogger("gramsetu")


class RateLimiter:
    """In-memory per-IP sliding-window rate limiter with bounded bucket map."""

    def __init__(self, limit: int, window_seconds: int = 60, max_keys: int = 10_000) -> None:
        self.limit = limit
        self.window = window_seconds
        self.max_keys = max_keys
        self._hits: dict[str, deque[float]] = {}

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        cutoff = now - self.window
        if key not in self._hits and len(self._hits) >= self.max_keys:
            oldest = next(iter(self._hits))
            self._hits.pop(oldest, None)
        bucket = self._hits.setdefault(key, deque())
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()
        if len(bucket) >= self.limit:
            return False
        bucket.append(now)
        return True

