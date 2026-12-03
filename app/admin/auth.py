"""Session cookie, signed flash message, and CSRF authentication manager for the Admin panel."""

from dataclasses import dataclass
import hmac
import secrets
from typing import FrozenSet, Optional, Tuple
from urllib.parse import urlparse

from fastapi import Request, Response
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from app.core.config import Settings


@dataclass(frozen=True)
class AdminSession:
    """Verified admin session payload extracted from a signed HttpOnly cookie."""

    username: str
    csrf_token: str


class AdminAuthenticator:
    """Handles timing-safe admin login, signed HttpOnly cookies, flash messages, and CSRF."""

    SESSION_SALT = "heydoctor-admin-session-v1"
    LOGIN_CSRF_COOKIE = "heydoctor_admin_login_csrf"
    FLASH_COOKIE = "heydoctor_admin_flash"
    FLASH_MAX_AGE_SECONDS = 60
    ALLOWED_FLASH_LEVELS: FrozenSet[str] = frozenset({"success", "info", "warning", "error"})

    def __init__(self, settings: Settings) -> None:
        """Initialize the authenticator with runtime admin settings."""
        self.settings = settings
        self._serializer = URLSafeTimedSerializer(
            secret_key=settings.SECRET_KEY,
            salt=self.SESSION_SALT,
        )

    def verify_credentials(self, *, username: str, password: str) -> bool:
        """Verify submitted admin credentials using constant-time comparison."""
        user_ok = hmac.compare_digest(username.strip(), self.settings.ADMIN_USERNAME)
        pass_ok = hmac.compare_digest(password, self.settings.ADMIN_PASSWORD)
        return user_ok and pass_ok

    def create_session_cookie(self, response: Response, *, username: str) -> AdminSession:
        """Issue a signed HttpOnly session cookie with a fresh CSRF token."""
        session = AdminSession(username=username, csrf_token=secrets.token_urlsafe(32))
        signed_value = self._serializer.dumps(
            {"u": session.username, "c": session.csrf_token}
        )
        response.set_cookie(
            key=self.settings.ADMIN_SESSION_COOKIE_NAME,
            value=signed_value,
            max_age=self.settings.ADMIN_SESSION_MAX_AGE_SECONDS,
            httponly=True,
            samesite="lax",
            secure=self.settings.ADMIN_SESSION_COOKIE_SECURE,
            path="/",
        )
        return session

    def get_session(self, request: Request) -> Optional[AdminSession]:
        """Extract and verify the active `AdminSession` from request cookies."""
        raw_cookie = request.cookies.get(self.settings.ADMIN_SESSION_COOKIE_NAME)
        if not raw_cookie:
            return None
        try:
            payload = self._serializer.loads(
                raw_cookie,
                max_age=self.settings.ADMIN_SESSION_MAX_AGE_SECONDS,
            )
            username = payload.get("u")
            csrf_token = payload.get("c")
            if not username or not csrf_token:
                return None
            return AdminSession(username=str(username), csrf_token=str(csrf_token))
        except (BadSignature, SignatureExpired, TypeError, ValueError):
            return None

    def clear_session_cookie(self, response: Response) -> None:
        """Delete the admin session cookie cleanly on logout."""
        response.delete_cookie(
            key=self.settings.ADMIN_SESSION_COOKIE_NAME,
            path="/",
            httponly=True,
            samesite="lax",
            secure=self.settings.ADMIN_SESSION_COOKIE_SECURE,
        )

    def set_flash_cookie(self, response: Response, *, message: str, level: str = "success") -> None:
        """Store a tamper-proof one-time flash message in a signed HttpOnly cookie."""
        safe_level = level if level in self.ALLOWED_FLASH_LEVELS else "info"
        signed = self._serializer.dumps({"fm": str(message)[:500], "fl": safe_level})
        response.set_cookie(
            key=self.FLASH_COOKIE,
            value=signed,
            max_age=self.FLASH_MAX_AGE_SECONDS,
            httponly=True,
            samesite="lax",
            secure=self.settings.ADMIN_SESSION_COOKIE_SECURE,
            path="/admin",
        )

    def read_flash_cookie(self, request: Request) -> Tuple[Optional[str], str]:
        """Verify and return `(message, level)` from signed flash cookie, ignoring spoofed input."""
        raw_cookie = request.cookies.get(self.FLASH_COOKIE)
        if not raw_cookie:
            return None, "success"
        try:
            payload = self._serializer.loads(raw_cookie, max_age=self.FLASH_MAX_AGE_SECONDS)
            message = payload.get("fm")
            level = str(payload.get("fl") or "success")
            safe_level = level if level in self.ALLOWED_FLASH_LEVELS else "info"
            if isinstance(message, str) and message:
                return message, safe_level
        except (BadSignature, SignatureExpired, TypeError, ValueError):
            pass
        return None, "success"

    def clear_flash_cookie(self, response: Response) -> None:
        """Delete the one-time signed flash message cookie after rendering."""
        response.delete_cookie(
            key=self.FLASH_COOKIE,
            path="/admin",
            httponly=True,
            samesite="lax",
            secure=self.settings.ADMIN_SESSION_COOKIE_SECURE,
        )

    def verify_csrf(self, session: AdminSession, submitted_token: Optional[str]) -> bool:
        """Validate a submitted CSRF form token against the active session token."""
        if not submitted_token:
            return False
        return hmac.compare_digest(session.csrf_token, submitted_token)

    def issue_login_csrf(self, response: Response) -> str:
        """Create a short-lived signed double-submit CSRF token for the login form."""
        token = secrets.token_urlsafe(24)
        signed = self._serializer.dumps({"lc": token})
        response.set_cookie(
            key=self.LOGIN_CSRF_COOKIE,
            value=signed,
            max_age=900,
            httponly=True,
            samesite="lax",
            secure=self.settings.ADMIN_SESSION_COOKIE_SECURE,
            path="/admin",
        )
        return token

    def verify_login_csrf(self, request: Request, submitted_token: Optional[str]) -> bool:
        """Validate the login form CSRF token against its signed cookie."""
        if not submitted_token:
            return False
        raw_cookie = request.cookies.get(self.LOGIN_CSRF_COOKIE)
        if not raw_cookie:
            return False
        try:
            payload = self._serializer.loads(raw_cookie, max_age=900)
            expected = payload.get("lc")
            return bool(expected and hmac.compare_digest(str(expected), submitted_token))
        except (BadSignature, SignatureExpired, TypeError, ValueError):
            return False

    @staticmethod
    def sanitize_next_url(next_url: Optional[str], *, default: str = "/admin/") -> str:
        """Restrict post-login redirects strictly to local `/admin` paths (blocks open redirects)."""
        if not next_url:
            return default
        candidate = next_url.strip()
        if "\\" in candidate or "\r" in candidate or "\n" in candidate:
            return default
        parsed = urlparse(candidate)
        if parsed.scheme or parsed.netloc or candidate.startswith("//"):
            return default
        if candidate != "/admin" and not candidate.startswith("/admin/"):
            return default
        return candidate
