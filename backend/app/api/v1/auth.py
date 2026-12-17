"""Registration, login, logout, and current-user endpoints (API specification section 3)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.api.deps import (
    AppSettings,
    Authenticated,
    DbSession,
    Limiter,
    check_csrf,
    clear_session_cookie,
    client_ip,
    csrf_for,
    load_session,
    require_trusted_origin,
    session_lifetime,
    set_session_cookie,
)
from app.core.errors import DEFAULT_MESSAGES, ApiError, error_response
from app.schemas.auth import (
    AuthSession,
    LoginRequest,
    RegisterRequest,
    UserPublic,
    normalize_email,
)
from app.services import auth as auth_service

router = APIRouter(prefix="/auth", tags=["auth"])

TrustedOrigin = Annotated[None, Depends(require_trusted_origin)]


def _rate_limited(retry_after: int) -> ApiError:
    return ApiError(429, headers={"Retry-After": str(retry_after)})


@router.post("/register", status_code=status.HTTP_201_CREATED, response_model=UserPublic)
def register(
    body: RegisterRequest,
    request: Request,
    db: DbSession,
    settings: AppSettings,
    limiter: Limiter,
    _origin: TrustedOrigin,
) -> UserPublic:
    retry = limiter.hit(
        f"register:ip:{client_ip(request)}",
        settings.register_limit_per_ip,
        settings.rate_limit_window_seconds,
    )
    if retry is not None:
        raise _rate_limited(retry)
    user = auth_service.register_user(db, name=body.name, email=body.email, password=body.password)
    # Registration never starts a session; the user logs in separately.
    return UserPublic.model_validate(user)


@router.post("/login", response_model=AuthSession)
def login(
    body: LoginRequest,
    request: Request,
    response: Response,
    db: DbSession,
    settings: AppSettings,
    limiter: Limiter,
    _origin: TrustedOrigin,
) -> AuthSession:
    window = settings.rate_limit_window_seconds
    email_key = f"login:email:{normalize_email(body.email)}"
    retry = limiter.hit(f"login:ip:{client_ip(request)}", settings.login_limit_per_ip, window)
    if retry is None:
        # Unknown emails share this limit so the response never reveals whether an account exists.
        retry = limiter.retry_after(email_key, settings.login_failure_limit_per_email, window)
    if retry is not None:
        raise _rate_limited(retry)

    user = auth_service.authenticate(db, email=body.email, password=body.password)
    if user is None:
        limiter.record(email_key, window)
        raise ApiError(401, message=auth_service.INVALID_CREDENTIALS_MESSAGE)

    # A new token on every login rotates away any session fixation attempt.
    issued = auth_service.start_session(db, user, session_lifetime(settings))
    set_session_cookie(response, settings, issued.token)
    return AuthSession(
        user=UserPublic.model_validate(user), csrf_token=csrf_for(issued.record, settings)
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(request: Request, db: DbSession, settings: AppSettings) -> Response:
    session = load_session(request, db, settings)
    if session is None:
        # Nothing to revoke: clear the cookie anyway so the browser is signed out.
        response = error_response(401, "unauthorized", DEFAULT_MESSAGES["unauthorized"])
        clear_session_cookie(response, settings)
        return response
    # A valid session with a bad CSRF token or origin keeps the session (403, no revocation).
    check_csrf(request, session, settings)
    auth_service.revoke_session(db, session.record)
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    clear_session_cookie(response, settings)
    return response


@router.get("/me", response_model=AuthSession)
def me(session: Authenticated, settings: AppSettings) -> AuthSession:
    return AuthSession(
        user=UserPublic.model_validate(session.user), csrf_token=csrf_for(session.record, settings)
    )
