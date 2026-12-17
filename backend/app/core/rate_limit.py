"""In-process rolling-window rate limiter for authentication endpoints.

Suitable for one backend process (local development and the single-instance MVP). A deployment
with several workers or instances needs a shared store; see the API specification section 10.
"""

import math
import threading
import time
from collections import deque
from collections.abc import Callable


class RateLimiter:
    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._lock = threading.Lock()
        self._hits: dict[str, deque[float]] = {}

    def _prune(self, key: str, window: float, now: float) -> deque[float]:
        hits = self._hits.setdefault(key, deque())
        while hits and hits[0] <= now - window:
            hits.popleft()
        return hits

    def retry_after(self, key: str, limit: int, window: float) -> int | None:
        """Seconds until another attempt is allowed, or None if the key is under its limit."""
        with self._lock:
            now = self._clock()
            hits = self._prune(key, window, now)
            if len(hits) < limit:
                return None
            return max(1, math.ceil(hits[0] + window - now))

    def hit(self, key: str, limit: int, window: float) -> int | None:
        """Atomically check and record one attempt. Returns retry-after seconds when blocked;
        a blocked attempt is not recorded."""
        with self._lock:
            now = self._clock()
            hits = self._prune(key, window, now)
            if len(hits) >= limit:
                return max(1, math.ceil(hits[0] + window - now))
            hits.append(now)
            return None

    def record(self, key: str, window: float) -> None:
        with self._lock:
            now = self._clock()
            self._prune(key, window, now).append(now)

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()
