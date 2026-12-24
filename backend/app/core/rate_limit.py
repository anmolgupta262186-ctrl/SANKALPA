"""Bounded in-process sliding-window rate limiter (zero external dependencies)."""

from __future__ import annotations

import math
import threading
import time
from collections import defaultdict, deque


class SlidingWindowRateLimiter:
    """Lightweight thread-safe per-key sliding-window rate limiter with bounded memory."""

    def __init__(
        self,
        *,
        max_requests: int,
        window_seconds: int,
        max_keys: int = 4096,
    ) -> None:
        self._max_requests = max_requests
        self._window_seconds = window_seconds
        self._max_keys = max(1, max_keys)
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def _prune_bucket(self, bucket: deque[float], cutoff: float) -> None:
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()

    def _evict_expired_or_oldest(self, now: float) -> None:
        cutoff = now - self._window_seconds
        empty_keys = [k for k, dq in self._hits.items() if not dq or dq[-1] <= cutoff]
        for k in empty_keys:
            del self._hits[k]
        while len(self._hits) >= self._max_keys:
            oldest_key = min(
                self._hits.keys(),
                key=lambda k: self._hits[k][-1] if self._hits[k] else float("-inf"),
            )
            del self._hits[oldest_key]

    def _retry_after(self, bucket: deque[float], now: float) -> int:
        if not bucket:
            return 1
        remaining = self._window_seconds - (now - bucket[0])
        return max(1, math.ceil(remaining))

    def allow(self, key: str) -> bool:
        allowed, _retry_after = self.check_and_record(key)
        return allowed

    def check_and_record(self, key: str) -> tuple[bool, int]:
        """Atomically check limit and record a hit. Returns (allowed, retry_after_seconds)."""
        now = time.monotonic()
        cutoff = now - self._window_seconds
        with self._lock:
            if key not in self._hits and len(self._hits) >= self._max_keys:
                self._evict_expired_or_oldest(now)
            bucket = self._hits[key]
            self._prune_bucket(bucket, cutoff)
            if len(bucket) >= self._max_requests:
                return False, self._retry_after(bucket, now)
            bucket.append(now)
            return True, 0

    def is_blocked(self, key: str) -> tuple[bool, int]:
        """Check whether key is currently at or over limit without recording a hit."""
        now = time.monotonic()
        cutoff = now - self._window_seconds
        with self._lock:
            bucket = self._hits.get(key)
            if bucket is None:
                return False, 0
            self._prune_bucket(bucket, cutoff)
            if not bucket:
                del self._hits[key]
                return False, 0
            if len(bucket) >= self._max_requests:
                return True, self._retry_after(bucket, now)
            return False, 0

    def record(self, key: str) -> None:
        """Record a hit for key (e.g., failed authentication attempt)."""
        now = time.monotonic()
        cutoff = now - self._window_seconds
        with self._lock:
            if key not in self._hits and len(self._hits) >= self._max_keys:
                self._evict_expired_or_oldest(now)
            bucket = self._hits[key]
            self._prune_bucket(bucket, cutoff)
            bucket.append(now)

    def clear(self, key: str) -> None:
        """Remove tracked hits for key (e.g., after successful authentication)."""
        with self._lock:
            self._hits.pop(key, None)

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()
