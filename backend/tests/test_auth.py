"""Registration, login, logout, `/auth/me`, sessions, CSRF, origin checks, and rate limits."""

from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.core.security import hash_session_token
from app.db import types
from app.db.user import User, UserSession
from tests.conftest import TRUSTED_ORIGIN

REGISTER = "/api/v1/auth/register"
LOGIN = "/api/v1/auth/login"
LOGOUT = "/api/v1/auth/logout"
ME = "/api/v1/auth/me"
COOKIE = "skilltrack_session"
PASSWORD = "correct horse battery"


def register(client: TestClient, email: str = "ayu@example.com", **overrides: str):
    body = {"name": "Ayu", "email": email, "password": PASSWORD, **overrides}
    return client.post(REGISTER, json=body)


def login(client: TestClient, email: str = "ayu@example.com", password: str = PASSWORD):
    return client.post(LOGIN, json={"email": email, "password": password})


def logged_in(client: TestClient) -> str:
    """Register and log in; return the CSRF token."""
    assert register(client).status_code == 201
    response = login(client)
    assert response.status_code == 200
    return response.json()["csrf_token"]


def set_cookie_header(response) -> str:
    return response.headers.get("set-cookie", "")


# Registration ---------------------------------------------------------------------------------


def test_register_creates_account_without_session(
    client: TestClient, db_factory: sessionmaker[Session]
) -> None:
    response = register(client, email="  Ayu@Example.com ", name="  Ayu  ")
    assert response.status_code == 201
    body = response.json()
    assert set(body) == {"id", "name", "email"}
    assert body["name"] == "Ayu"
    assert body["email"] == "Ayu@example.com"
    assert "set-cookie" not in response.headers

    with db_factory() as db:
        user = db.scalars(select(User)).one()
        assert user.normalized_email == "ayu@example.com"
        assert user.password_hash.startswith("$argon2id$")
        assert PASSWORD not in user.password_hash
        assert db.scalar(select(func.count()).select_from(UserSession)) == 0


def test_register_rejects_duplicate_normalized_email(client: TestClient) -> None:
    assert register(client).status_code == 201
    response = register(client, email=" AYU@example.COM")
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "conflict"


@pytest.mark.parametrize(
    ("overrides", "field"),
    [
        ({"password": "short7!"}, "password"),
        ({"password": "x" * 129}, "password"),
        ({"email": "not-an-email"}, "email"),
        ({"name": "   "}, "name"),
        ({"name": "n" * 121}, "name"),
    ],
)
def test_register_validation(client: TestClient, overrides: dict[str, str], field: str) -> None:
    response = register(client, **overrides)
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    assert field in error["field_errors"]
    assert overrides.get("password", "\0") not in response.text


def test_register_rejects_unknown_fields(client: TestClient) -> None:
    response = client.post(
        REGISTER,
        json={"name": "Ayu", "email": "a@example.com", "password": PASSWORD, "is_admin": True},
    )
    assert response.status_code == 422
    assert "is_admin" in response.json()["error"]["field_errors"]


def test_register_password_boundaries_and_no_trimming(client: TestClient) -> None:
    assert register(client, email="max@example.com", password="é" * 128).status_code == 201
    spaced = "  padded secret  "
    assert register(client, email="pad@example.com", password=spaced).status_code == 201
    assert login(client, "pad@example.com", spaced).status_code == 200
    assert login(client, "pad@example.com", spaced.strip()).status_code == 401


@pytest.mark.parametrize("origin", [None, "https://evil.example"])
def test_register_requires_trusted_origin(client: TestClient, origin: str | None) -> None:
    headers = {"Origin": origin} if origin else {}
    if origin is None:
        client.headers.pop("Origin")
    response = client.post(
        REGISTER,
        json={"name": "Ayu", "email": "a@example.com", "password": PASSWORD},
        headers=headers,
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "forbidden"


def test_register_rate_limit_per_ip(client: TestClient) -> None:
    for index in range(5):
        assert register(client, email=f"user{index}@example.com").status_code == 201
    response = register(client, email="sixth@example.com")
    assert response.status_code == 429
    assert response.json()["error"]["code"] == "rate_limited"
    assert int(response.headers["retry-after"]) > 0


# Login ----------------------------------------------------------------------------------------


def test_login_sets_secure_session_cookie_and_returns_csrf(
    client: TestClient, db_factory: sessionmaker[Session]
) -> None:
    register(client)
    response = login(client, email="  AYU@example.com")
    assert response.status_code == 200
    body = response.json()
    assert body["user"]["email"] == "ayu@example.com"
    assert set(body["user"]) == {"id", "name", "email"}
    assert len(body["csrf_token"]) >= 32

    cookie = set_cookie_header(response)
    assert cookie.startswith(f"{COOKIE}=")
    assert "HttpOnly" in cookie
    assert "SameSite=lax" in cookie
    assert "Path=/api/v1" in cookie
    assert f"Max-Age={7 * 24 * 3600}" in cookie

    token = client.cookies.get(COOKIE)
    assert body["csrf_token"] != token
    with db_factory() as db:
        record = db.scalars(select(UserSession)).one()
        assert record.token_hash == hash_session_token(token)
        assert record.token_hash != token
        assert record.expires_at - record.last_seen_at == timedelta(days=7)


def test_login_cookie_is_secure_when_configured(api, settings) -> None:
    settings.session_cookie_secure = True
    with TestClient(api, headers={"Origin": TRUSTED_ORIGIN}) as client:
        register(client)
        assert "Secure" in set_cookie_header(login(client))


def test_login_failures_are_generic(client: TestClient) -> None:
    register(client)
    wrong_password = login(client, password="wrong password")
    unknown_email = login(client, email="nobody@example.com")
    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json()
    assert "set-cookie" not in wrong_password.headers


def test_login_rotates_session_token(client: TestClient) -> None:
    register(client)
    login(client)
    first = client.cookies.get(COOKIE)
    login(client)
    assert client.cookies.get(COOKIE) != first


def test_login_requires_trusted_origin(client: TestClient) -> None:
    register(client)
    response = client.post(
        LOGIN, json={"email": "ayu@example.com", "password": PASSWORD}, headers={"Origin": "null"}
    )
    assert response.status_code == 403


def test_login_email_failure_limit_blocks_even_correct_password(client: TestClient) -> None:
    register(client)
    for _ in range(5):
        assert login(client, password="wrong password").status_code == 401
    blocked = login(client)
    assert blocked.status_code == 429
    assert "retry-after" in blocked.headers


def test_login_email_limit_counts_unknown_emails(client: TestClient) -> None:
    for _ in range(5):
        assert login(client, email="ghost@example.com").status_code == 401
    assert login(client, email="GHOST@example.com").status_code == 429


def test_login_ip_limit(client: TestClient) -> None:
    register(client)
    for _ in range(10):
        assert login(client).status_code == 200
    assert login(client).status_code == 429


def test_rate_limit_window_expires(client: TestClient, api) -> None:
    clock = {"now": 1000.0}
    api.state.rate_limiter._clock = lambda: clock["now"]
    for _ in range(5):
        login(client, email="ghost@example.com")
    assert login(client, email="ghost@example.com").status_code == 429
    clock["now"] += 15 * 60 + 1
    assert login(client, email="ghost@example.com").status_code == 401


# Current user and session lifetime ------------------------------------------------------------


def test_me_requires_session(client: TestClient) -> None:
    response = client.get(ME)
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"


def test_me_returns_user_and_same_csrf(client: TestClient) -> None:
    csrf = logged_in(client)
    response = client.get(ME)
    assert response.status_code == 200
    assert response.json()["user"]["name"] == "Ayu"
    assert response.json()["csrf_token"] == csrf


def test_authenticated_use_refreshes_expiry(
    client: TestClient, db_factory: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch
) -> None:
    logged_in(client)
    later = types.utcnow() + timedelta(days=6)
    monkeypatch.setattr(types, "utcnow", lambda: later)
    response = client.get(ME)
    assert response.status_code == 200
    assert f"Max-Age={7 * 24 * 3600}" in set_cookie_header(response)
    with db_factory() as db:
        record = db.scalars(select(UserSession)).one()
        assert record.last_seen_at == later
        assert record.expires_at == later + timedelta(days=7)


def test_expired_session_is_rejected_and_removed(
    client: TestClient, db_factory: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch
) -> None:
    logged_in(client)
    later = types.utcnow() + timedelta(days=7, seconds=1)
    monkeypatch.setattr(types, "utcnow", lambda: later)
    assert client.get(ME).status_code == 401
    with db_factory() as db:
        assert db.scalar(select(func.count()).select_from(UserSession)) == 0


def test_forged_cookie_is_rejected(client: TestClient) -> None:
    logged_in(client)
    client.cookies.clear()
    client.cookies.set(COOKIE, "forged-token", path="/api/v1")
    assert client.get(ME).status_code == 401


# Logout ---------------------------------------------------------------------------------------


def test_logout_revokes_only_current_session(
    api, client: TestClient, db_factory: sessionmaker[Session]
) -> None:
    csrf = logged_in(client)
    with TestClient(api, headers={"Origin": TRUSTED_ORIGIN}) as other_device:
        login(other_device)
        response = client.post(LOGOUT, headers={"X-CSRF-Token": csrf})
        assert response.status_code == 204
        assert f'{COOKIE}=""' in set_cookie_header(response)
        assert "Max-Age=0" in set_cookie_header(response)
        assert client.get(ME).status_code == 401
        assert other_device.get(ME).status_code == 200
    with db_factory() as db:
        assert db.scalar(select(func.count()).select_from(UserSession)) == 1


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"X-CSRF-Token": "wrong"},
        {"X-CSRF-Token": "<valid>", "Origin": "https://evil.example"},
    ],
)
def test_logout_csrf_or_origin_failure_keeps_session(
    client: TestClient, headers: dict[str, str]
) -> None:
    csrf = logged_in(client)
    headers = {key: csrf if value == "<valid>" else value for key, value in headers.items()}
    response = client.post(LOGOUT, headers=headers)
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "forbidden"
    assert client.get(ME).status_code == 200


def test_csrf_token_of_another_session_is_rejected(api, client: TestClient) -> None:
    logged_in(client)
    with TestClient(api, headers={"Origin": TRUSTED_ORIGIN}) as other:
        other_csrf = login(other).json()["csrf_token"]
    assert client.post(LOGOUT, headers={"X-CSRF-Token": other_csrf}).status_code == 403


def test_logout_without_session_clears_cookie(client: TestClient) -> None:
    client.cookies.set(COOKIE, "stale", path="/api/v1")
    response = client.post(LOGOUT, headers={"X-CSRF-Token": "anything"})
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"
    assert "Max-Age=0" in set_cookie_header(response)


# Data integrity -------------------------------------------------------------------------------


def test_deleting_user_cascades_to_sessions(
    client: TestClient, db_factory: sessionmaker[Session]
) -> None:
    logged_in(client)
    with db_factory() as db:
        db.delete(db.scalars(select(User)).one())
        db.commit()
        assert db.scalar(select(func.count()).select_from(UserSession)) == 0


def test_cors_allows_credentials_only_for_trusted_origin(client: TestClient) -> None:
    preflight = {"Access-Control-Request-Method": "POST"}
    trusted = client.options(LOGIN, headers=preflight)
    assert trusted.headers["access-control-allow-origin"] == TRUSTED_ORIGIN
    assert trusted.headers["access-control-allow-credentials"] == "true"
    untrusted = client.options(LOGIN, headers={**preflight, "Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in untrusted.headers
