"""Account and session operations. Routes stay thin; persistence rules live here."""

from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.core.security import (
    hash_password,
    hash_session_token,
    new_session_token,
    verify_password,
)
from app.db import types
from app.db.user import User, UserSession
from app.schemas.auth import normalize_email

DUPLICATE_EMAIL_MESSAGE = "An account with this email already exists."
INVALID_CREDENTIALS_MESSAGE = "Email or password is incorrect."


@dataclass(frozen=True)
class IssuedSession:
    """A newly created session; `token` is the raw cookie value and is never stored."""

    token: str
    record: UserSession


def register_user(db: Session, *, name: str, email: str, password: str) -> User:
    normalized = normalize_email(email)
    if db.scalar(select(User.id).where(User.normalized_email == normalized)) is not None:
        raise ApiError(409, message=DUPLICATE_EMAIL_MESSAGE)

    user = User(
        name=name,
        email=email.strip(),
        normalized_email=normalized,
        password_hash=hash_password(password),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        # The unique constraint is authoritative when two registrations race.
        db.rollback()
        raise ApiError(409, message=DUPLICATE_EMAIL_MESSAGE) from None
    return user


def authenticate(db: Session, *, email: str, password: str) -> User | None:
    user = db.scalar(select(User).where(User.normalized_email == normalize_email(email)))
    if not verify_password(user.password_hash if user else None, password):
        return None
    return user


def start_session(db: Session, user: User, lifetime: timedelta) -> IssuedSession:
    now = types.utcnow()
    token = new_session_token()
    record = UserSession(
        user_id=user.id,
        token_hash=hash_session_token(token),
        created_at=now,
        last_seen_at=now,
        expires_at=now + lifetime,
    )
    db.add(record)
    db.commit()
    return IssuedSession(token=token, record=record)


def resolve_session(db: Session, token: str | None) -> UserSession | None:
    """Return the live session for a raw cookie token. Expired sessions are deleted."""
    if not token:
        return None
    record = db.scalar(
        select(UserSession).where(UserSession.token_hash == hash_session_token(token))
    )
    if record is None:
        return None
    if record.expires_at <= types.utcnow():
        db.delete(record)
        db.commit()
        return None
    return record


def touch_session(db: Session, record: UserSession, lifetime: timedelta) -> datetime:
    """Refresh the inactivity window after a successful authenticated request."""
    now = types.utcnow()
    record.last_seen_at = now
    record.expires_at = now + lifetime
    db.commit()
    return record.expires_at


def revoke_session(db: Session, record: UserSession) -> None:
    db.execute(delete(UserSession).where(UserSession.id == record.id))
    db.commit()
