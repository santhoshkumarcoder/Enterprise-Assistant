"""In-memory per-user rate limiter (spec 15: apply a per-user rate limit).

Single-process only: counts reset if the process restarts and are not
shared across workers. Good enough until the API needs to scale out.
"""
import time
from collections import defaultdict, deque

from ..config import Settings

WINDOW_SECONDS = 60


class RateLimitExceeded(Exception):
    pass


class RateLimiter:
    def __init__(self, settings: Settings):
        self._limit = settings.rate_limit_per_minute
        self._calls: dict[str, deque] = defaultdict(deque)

    def check(self, user_id: str) -> None:
        now = time.monotonic()
        calls = self._calls[user_id]
        while calls and now - calls[0] > WINDOW_SECONDS:
            calls.popleft()
        if len(calls) >= self._limit:
            raise RateLimitExceeded("Rate limit exceeded. Try again shortly.")
        calls.append(now)
