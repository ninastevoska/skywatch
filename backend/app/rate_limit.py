"""Rate limiting for authentication endpoints."""

import hashlib

from fastapi import HTTPException, Request, status
from limits import RateLimitItemPerMinute
from limits.storage import MemoryStorage
from limits.strategies import MovingWindowRateLimiter


auth_rate_limit_storage = MemoryStorage()
limiter = MovingWindowRateLimiter(auth_rate_limit_storage)

LOGIN_EMAIL_LIMIT = RateLimitItemPerMinute(5)
LOGIN_IP_LIMIT = RateLimitItemPerMinute(20)
REGISTER_IP_LIMIT = RateLimitItemPerMinute(5)


def get_client_ip(request: Request) -> str:
    """Return the client IP address."""
    return request.client.host if request.client else "unknown"


def raise_rate_limit_error() -> None:
    """Reject requests that exceed the rate limit."""
    raise HTTPException(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        detail="Too many requests. Please try again later.",
        headers={"Retry-After": "60"},
    )


def limit_login_attempts(request: Request, email: str) -> None:
    """Limit login attempts by IP address and email."""

    ip = get_client_ip(request)

    email_hash = hashlib.sha256(
        email.lower().encode("utf-8")
    ).hexdigest()

    if not limiter.hit(LOGIN_IP_LIMIT, "login-ip", ip):
        raise_rate_limit_error()

    if not limiter.hit(LOGIN_EMAIL_LIMIT, "login-email", email_hash):
        raise_rate_limit_error()


def limit_registration_attempts(request: Request) -> None:
    """Limit registration attempts by IP address."""

    ip = get_client_ip(request)

    if not limiter.hit(REGISTER_IP_LIMIT, "register-ip", ip):
        raise_rate_limit_error()