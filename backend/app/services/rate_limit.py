import time
from collections import deque
from typing import Deque, Dict

from fastapi import HTTPException, Request, status


class RateLimiter:
    def __init__(self, max_requests: int, window_seconds: int):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.hits: Dict[str, Deque[float]] = {}

    def check(self, key: str) -> None:
        now = time.time()
        window_start = now - self.window_seconds
        queue = self.hits.setdefault(key, deque())

        while queue and queue[0] < window_start:
            queue.popleft()

        if len(queue) >= self.max_requests:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Please try again later.",
            )

        queue.append(now)


def rate_limit_dependency(limiter: RateLimiter):
    async def dependency(request: Request):
        client_host = request.client.host if request.client else "global"
        limiter.check(client_host)

    return dependency
