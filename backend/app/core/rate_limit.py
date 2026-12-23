import os

import redis
from fastapi import HTTPException, status

from app.core.celery_app import celery_app

REDIS_URL = (
    os.getenv("REDIS_URL")
    or getattr(celery_app.conf, "broker_url", None)
    or "redis://localhost:6379/0"
)

redis_client = redis.Redis.from_url(REDIS_URL, decode_responses=True)


def check_rate_limit(
    key: str,
    limit: int = 10,
    window_seconds: int = 60,
) -> tuple[int, int]:
    """Fixed-window Redis rate limiter. Raises HTTP 429 when limit is exceeded."""
    redis_key = f"ratelimit:{key}"
    current_count = redis_client.incr(redis_key)
    if current_count == 1:
        redis_client.expire(redis_key, window_seconds)

    ttl = redis_client.ttl(redis_key)
    if ttl < 0:
        redis_client.expire(redis_key, window_seconds)
        ttl = window_seconds

    if current_count > limit:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Rate limit exceeded. Try again in {ttl} seconds.",
            headers={"Retry-After": str(ttl)},
        )

    remaining = max(limit - current_count, 0)
    return remaining, ttl