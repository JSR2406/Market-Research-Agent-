"""Pytest bootstrap: make `backend.*` importable from the repo root."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Isolate in-memory rate-limit state between independent tests.
import pytest
from backend.core.rate_limit import _LIMITS, SimpleRateLimiter

@pytest.fixture(autouse=True)
def isolated_rate_limits(monkeypatch):
    for name, limiter in list(_LIMITS.items()):
        monkeypatch.setitem(_LIMITS, name, SimpleRateLimiter(limit=limiter.limit, window_seconds=limiter.window_seconds))
