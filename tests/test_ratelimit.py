import pytest

from app.api.ratelimit import RateLimitExceeded, RateLimiter
from app.config import Settings


def test_calls_within_the_limit_are_allowed():
    limiter = RateLimiter(Settings(rate_limit_per_minute=3))
    for _ in range(3):
        limiter.check("u1")  # should not raise


def test_calls_beyond_the_limit_are_rejected():
    limiter = RateLimiter(Settings(rate_limit_per_minute=2))
    limiter.check("u1")
    limiter.check("u1")
    with pytest.raises(RateLimitExceeded):
        limiter.check("u1")


def test_limit_is_tracked_per_user():
    limiter = RateLimiter(Settings(rate_limit_per_minute=1))
    limiter.check("u1")
    limiter.check("u2")  # different user, independent budget, should not raise


def test_old_calls_fall_out_of_the_window(monkeypatch):
    limiter = RateLimiter(Settings(rate_limit_per_minute=1))
    now = [1000.0]
    monkeypatch.setattr("app.api.ratelimit.time.monotonic", lambda: now[0])
    limiter.check("u1")
    with pytest.raises(RateLimitExceeded):
        limiter.check("u1")
    now[0] += 61
    limiter.check("u1")  # the first call is now outside the 60s window
