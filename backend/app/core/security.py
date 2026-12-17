"""Password hashing, opaque session tokens, and session-bound CSRF tokens."""

import hashlib
import hmac
import secrets

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

# argon2-cffi defaults to Argon2id with the RFC 9106 low-memory profile.
_password_hasher = PasswordHasher()

# Verified when the email is unknown, so both login failure paths take similar time.
_DUMMY_HASH = _password_hasher.hash("skilltrack-timing-equalizer")

SESSION_TOKEN_BYTES = 32


def hash_password(password: str) -> str:
    return _password_hasher.hash(password)


def verify_password(password_hash: str | None, password: str) -> bool:
    """Return True only for a matching password. Always does one Argon2 verification."""
    try:
        return _password_hasher.verify(password_hash or _DUMMY_HASH, password) and bool(
            password_hash
        )
    except (VerificationError, InvalidHashError):
        return False


def new_session_token() -> str:
    """A cryptographically random opaque token for the session cookie."""
    return secrets.token_urlsafe(SESSION_TOKEN_BYTES)


def hash_session_token(token: str) -> str:
    """One-way hash stored in `user_sessions.token_hash`. The token already has 256 bits of
    entropy, so a fast hash is sufficient and lets lookups use the unique index."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def csrf_token_for(session_token_hash: str, secret: str) -> str:
    """Derive the CSRF token bound to one session.

    It is unpredictable without SESSION_SECRET, differs from the session token, and is not
    stored: the server recomputes it from the session it already looked up.
    """
    return hmac.new(
        secret.encode("utf-8"), b"csrf:" + session_token_hash.encode("ascii"), hashlib.sha256
    ).hexdigest()


def csrf_token_matches(presented: str | None, expected: str) -> bool:
    if not presented:
        return False
    return hmac.compare_digest(presented.encode("utf-8"), expected.encode("utf-8"))
