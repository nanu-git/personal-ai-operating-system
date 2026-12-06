import logging
import time
from collections import defaultdict, deque
from threading import Lock

from fastapi import HTTPException, Request

from core.config import settings

logger = logging.getLogger(__name__)


class RateLimiter:
    def __init__(self, limit: int, window_seconds: int):
        self.limit = limit
        self.window_seconds = window_seconds
        self.requests = defaultdict(deque)
        self.lock = Lock()
        self.max_tracked_clients = 10_000

    def __call__(self, request: Request):
        client_ip = (
            request.client.host
            if request.client
            else "unknown"
        )

        now = time.monotonic()

        with self.lock:
            timestamps = self.requests[client_ip]

            while timestamps and now - timestamps[0] >= self.window_seconds:
                timestamps.popleft()

            if len(timestamps) >= self.limit:
                retry_after = max(
                    1,
                    int(self.window_seconds - (now - timestamps[0]) + 0.999),
                )

                logger.warning(
                    "Rate limit exceeded | client_ip=%s | path=%s",
                    client_ip,
                    request.url.path,
                )

                raise HTTPException(
                    status_code=429,
                    detail="Rate limit exceeded. Please try again later.",
                    headers={"Retry-After": str(retry_after)},
                )

            timestamps.append(now)

            if len(self.requests) > self.max_tracked_clients:
                expired_clients = [
                    ip
                    for ip, entries in self.requests.items()
                    if not entries
                    or now - entries[-1] >= self.window_seconds
                ]

                for ip in expired_clients:
                    self.requests.pop(ip, None)

                while len(self.requests) > self.max_tracked_clients:
                    oldest_ip = next(iter(self.requests))
                    self.requests.pop(oldest_ip)

    def reset(self):
        """Clear stored request history."""
        with self.lock:
            self.requests.clear()


question_rate_limiter = RateLimiter(
    limit=settings.question_rate_limit,
    window_seconds=settings.rate_limit_window_seconds,
)

upload_rate_limiter = RateLimiter(
    limit=settings.upload_rate_limit,
    window_seconds=settings.rate_limit_window_seconds,
)