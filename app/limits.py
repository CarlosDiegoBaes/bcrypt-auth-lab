from __future__ import annotations

import math
import time
from collections import deque
from collections.abc import Callable
from threading import Lock

PRUNE_ABOVE = 10_000


class AttemptLimiter:
    def __init__(
        self, limit: int, window_seconds: float, clock: Callable[[], float] = time.monotonic
    ) -> None:
        self._limit = limit
        self._window = window_seconds
        self._clock = clock
        self._attempts: dict[str, deque[float]] = {}
        self._lock = Lock()

    def reserve(self, key: str) -> int | None:
        with self._lock:
            now = self._clock()
            if len(self._attempts) > PRUNE_ABOVE:
                self._prune(now)
            attempts = self._attempts.setdefault(key, deque())
            self._expire(attempts, now)
            if len(attempts) >= self._limit:
                return max(1, math.ceil(attempts[0] + self._window - now))
            attempts.append(now)
            return None

    def clear(self, key: str) -> None:
        with self._lock:
            self._attempts.pop(key, None)

    def _expire(self, attempts: deque[float], now: float) -> None:
        while attempts and attempts[0] + self._window <= now:
            attempts.popleft()

    def _prune(self, now: float) -> None:
        for key, attempts in list(self._attempts.items()):
            self._expire(attempts, now)
            if not attempts:
                del self._attempts[key]
