"""HTTP security headers and sliding-window rate-limiting middlewares."""

from collections import deque
import threading
import time
from typing import Deque, Dict, FrozenSet, Tuple

from fastapi import Request, status
from fastapi.responses import JSONResponse, Response
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.types import ASGIApp


class SlidingWindowRateLimiter:
    """Thread-safe in-memory per-client sliding-window request rate limiter."""

    def __init__(
        self,
        *,
        max_requests: int,
        window_seconds: int,
        max_keys: int = 10_000,
    ) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._max_keys = max_keys
        self._lock = threading.Lock()
        self._buckets: Dict[str, Deque[float]] = {}

    def check(self, key: str) -> Tuple[bool, int]:
        """Record an attempt for `key` and return `(allowed, retry_after_seconds)`."""
        now = time.monotonic()
        cutoff = now - self.window_seconds

        with self._lock:
            if len(self._buckets) >= self._max_keys and key not in self._buckets:
                self._evict_stale_locked(cutoff)

            bucket = self._buckets.setdefault(key, deque())
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()

            if len(bucket) >= self.max_requests:
                retry_after = max(1, int(self.window_seconds - (now - bucket[0])) + 1)
                return False, retry_after

            bucket.append(now)
            return True, 0

    def _evict_stale_locked(self, cutoff: float) -> None:
        stale_keys = [k for k, dq in self._buckets.items() if not dq or dq[-1] <= cutoff]
        for k in stale_keys:
            del self._buckets[k]
        if len(self._buckets) >= self._max_keys:
            first_key = next(iter(self._buckets), None)
            if first_key is not None:
                del self._buckets[first_key]


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Protects credential, registration, and admin login endpoints from brute-force & CPU DoS."""

    PROTECTED_POST_PATHS: FrozenSet[str] = frozenset(
        {
            "/api/v1/auth/members/sessions",
            "/api/v1/auth/enterprises/sessions",
            "/api/v1/members",
            "/api/v1/enterprises",
            "/admin/login",
        }
    )

    def __init__(
        self,
        app: ASGIApp,
        *,
        max_requests: int = 20,
        window_seconds: int = 60,
        enabled: bool = True,
        trust_proxy_headers: bool = False,
    ) -> None:
        super().__init__(app)
        self.enabled = enabled
        self.trust_proxy_headers = trust_proxy_headers
        self.limiter = SlidingWindowRateLimiter(
            max_requests=max_requests,
            window_seconds=window_seconds,
        )

    def _client_ip(self, request: Request) -> str:
        """Resolve client IP without trusting spoofable headers unless explicitly enabled."""
        if self.trust_proxy_headers:
            forwarded = request.headers.get("x-forwarded-for", "")
            if forwarded:
                first_hop = forwarded.split(",")[0].strip()
                if first_hop:
                    return first_hop
            real_ip = request.headers.get("x-real-ip", "").strip()
            if real_ip:
                return real_ip
        return request.client.host if request.client and request.client.host else "unknown"

    async def dispatch(
        self,
        request: Request,
        call_next: RequestResponseEndpoint,
    ) -> Response:
        if not self.enabled:
            return await call_next(request)

        path = request.url.path.rstrip("/") or "/"
        if request.method == "POST" and path in self.PROTECTED_POST_PATHS:
            bucket_key = f"{self._client_ip(request)}:{path}"
            allowed, retry_after = self.limiter.check(bucket_key)
            if not allowed:
                return JSONResponse(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    content={"detail": "Too many requests. Please try again later."},
                    headers={"Retry-After": str(retry_after)},
                )

        return await call_next(request)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Applies defense-in-depth HTTP security and cache-control headers on every response."""

    API_CSP = "default-src 'none'; frame-ancestors 'none'; base-uri 'none'"
    ADMIN_CSP = (
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline'; "
        "style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data:; "
        "font-src 'self'; "
        "frame-ancestors 'none'; "
        "base-uri 'self'; "
        "form-action 'self'"
    )

    def __init__(self, app: ASGIApp, *, enable_hsts: bool = False) -> None:
        super().__init__(app)
        self.enable_hsts = enable_hsts

    async def dispatch(
        self,
        request: Request,
        call_next: RequestResponseEndpoint,
    ) -> Response:
        response = await call_next(request)
        path = request.url.path

        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Permissions-Policy",
            "camera=(), microphone=(), geolocation=(self)",
        )
        response.headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")

        if path.startswith("/api/"):
            response.headers.setdefault("Content-Security-Policy", self.API_CSP)
        elif path.startswith("/admin") and not path.startswith("/admin/static"):
            response.headers.setdefault("Content-Security-Policy", self.ADMIN_CSP)

        is_sensitive_path = (
            path.startswith("/api/v1/auth/")
            or path.startswith("/api/v1/reservations")
            or path.startswith("/api/v1/admin/")
            or (path.startswith("/admin") and not path.startswith("/admin/static"))
        )
        if is_sensitive_path:
            response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
            response.headers["Pragma"] = "no-cache"

        if self.enable_hsts or request.url.scheme == "https":
            response.headers.setdefault(
                "Strict-Transport-Security",
                "max-age=31536000; includeSubDomains",
            )

        return response
