"""
In-Memory Thread-Safe TTL Cache
================================
Provides cached response storage for expensive operations such as AI DFA creation.
"""

from __future__ import annotations

import threading
import time
from typing import Any, Optional


class TTLCache:
    """Thread-safe in-memory cache with time-to-live expiration."""

    def __init__(self, default_ttl: int = 3600) -> None:
        self.default_ttl = default_ttl
        self._cache: dict[str, tuple[Any, float]] = {}
        self._lock = threading.Lock()

    def get(self, key: str) -> Optional[Any]:
        with self._lock:
            if key in self._cache:
                val, expiry = self._cache[key]
                if time.time() < expiry:
                    return val
                del self._cache[key]
            return None

    def set(self, key: str, val: Any, ttl: Optional[int] = None) -> None:
        with self._lock:
            effective_ttl = ttl if ttl is not None else self.default_ttl
            self._cache[key] = (val, time.time() + effective_ttl)

    def delete(self, key: str) -> bool:
        with self._lock:
            return bool(self._cache.pop(key, None))

    def clear(self) -> None:
        with self._lock:
            self._cache.clear()

    def __len__(self) -> int:
        with self._lock:
            now = time.time()
            return sum(1 for _, expiry in self._cache.values() if now < expiry)
