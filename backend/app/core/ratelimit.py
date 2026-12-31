import time
from collections import defaultdict, deque

from fastapi import Request

from app.core.config import get_settings
from app.core.exceptions import RateLimited

# In-process sliding window. Adequate for a single instance and tests; production
# multi-instance deployments should back this with Redis (settings.redis_url).
_hits: dict[str, deque] = defaultdict(deque)


def reset() -> None:
    _hits.clear()


async def auth_rate_limit(request: Request) -> None:
    limit = get_settings().auth_rate_limit_per_minute
    key = f"{request.client.host if request.client else 'unknown'}:{request.url.path}"
    now = time.monotonic()
    q = _hits[key]
    while q and now - q[0] > 60:
        q.popleft()
    if len(q) >= limit:
        raise RateLimited("Too many requests, slow down")
    q.append(now)
