"""Shared request dependencies: authentication, CSRF and origin checks, rate limiting."""

from dataclasses import dataclass
from datetime import timedelta
from typing import Annotated

from fastapi import Depends, Request, Response
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.errors import ApiError
from app.core.rate_limit import RateLimiter
from app.core.security import csrf_token_for, csrf_token_matches
from app.db.session import get_db
from app.db.user import User, UserSession
from app.services import auth as auth_service

CSRF_HEADER = "X-CSRF-Token"

DbSession = Annotated[Session, Depends(get_db)]


def settings_dep(request: Request) -> Settings:
    return getattr(request.app.state, "settings", None) or get_settings()


AppSettings = Annotated[Settings, Depends(settings_dep)]


def rate_limiter(request: Request) -> RateLimiter:
    return request.app.state.rate_limiter


Limiter = Annotated[RateLimiter, Depends(rate_limiter)]


def session_lifetime(settings: Settings) -> timedelta:
    return timedelta(days=settings.session_lifetime_days)


def client_ip(request: Request) -> str:
    # Forwarded headers are deliberately ignored until a trusted reverse proxy is configured.
    return request.client.host if request.client else "unknown"


def set_session_cookie(response: Response, settings: Settings, token: str) -> None:
    response.set_cookie(
        settings.session_cookie_name,
        token,
        max_age=settings.session_lifetime_days * 24 * 60 * 60,
        path=settings.session_cookie_path,
        secure=settings.session_cookie_secure,
        httponly=True,
        samesite="lax",
    )


def clear_session_cookie(response: Response, settings: Settings) -> None:
    response.delete_cookie(
        settings.session_cookie_name,
        path=settings.session_cookie_path,
        secure=settings.session_cookie_secure,
        httponly=True,
        samesite="lax",
    )


def csrf_for(record: UserSession, settings: Settings) -> str:
    return csrf_token_for(record.token_hash, settings.session_secret.get_secret_value())


def require_trusted_origin(request: Request, settings: AppSettings) -> None:
    """Reject unsafe requests whose `Origin` is missing or not in the configured allowlist."""
    origin = request.headers.get("origin")
    if not origin or origin.rstrip("/") not in settings.frontend_origins:
        raise ApiError(403, message="The request origin is not allowed.")


@dataclass(frozen=True)
class CurrentSession:
    user: User
    record: UserSession


def load_session(request: Request, db: Session, settings: Settings) -> CurrentSession | None:
    record = auth_service.resolve_session(db, request.cookies.get(settings.session_cookie_name))
    return None if record is None else CurrentSession(user=record.user, record=record)


def check_csrf(request: Request, session: CurrentSession, settings: Settings) -> None:
    """Unsafe cookie-authenticated requests need a trusted Origin and the session's CSRF token."""
    require_trusted_origin(request, settings)
    if not csrf_token_matches(request.headers.get(CSRF_HEADER), csrf_for(session.record, settings)):
        raise ApiError(403, message="The CSRF token is missing or invalid.")


def _refresh(
    request: Request, response: Response, db: Session, settings: Settings, session: CurrentSession
) -> None:
    auth_service.touch_session(db, session.record, session_lifetime(settings))
    token = request.cookies[settings.session_cookie_name]
    set_session_cookie(response, settings, token)


def authenticated(
    request: Request, response: Response, db: DbSession, settings: AppSettings
) -> CurrentSession:
    """Safe-method dependency: 401 without a live session, otherwise refresh the session."""
    session = load_session(request, db, settings)
    if session is None:
        raise ApiError(401)
    _refresh(request, response, db, settings, session)
    return session


def authenticated_write(
    request: Request, response: Response, db: DbSession, settings: AppSettings
) -> CurrentSession:
    """Unsafe-method dependency: 401 without a session, 403 on a failed CSRF or origin check.
    The session is refreshed only after both checks pass."""
    session = load_session(request, db, settings)
    if session is None:
        raise ApiError(401)
    check_csrf(request, session, settings)
    _refresh(request, response, db, settings, session)
    return session


Authenticated = Annotated[CurrentSession, Depends(authenticated)]
AuthenticatedWrite = Annotated[CurrentSession, Depends(authenticated_write)]
