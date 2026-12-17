"""Request and response bodies for `/api/v1/auth` (API specification sections 3 and 10)."""

import uuid
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field, StringConstraints

from app.db.user import EMAIL_MAX_LENGTH, NAME_MAX_LENGTH

PASSWORD_MIN_LENGTH = 8
PASSWORD_MAX_LENGTH = 128


def normalize_email(email: str) -> str:
    """Normalized form used for uniqueness and lookups: trimmed and case-folded."""
    return email.strip().lower()


def _non_blank(value: str) -> str:
    if not value:
        raise ValueError("Must not be empty.")
    return value


Name = Annotated[
    str,
    StringConstraints(strip_whitespace=True, max_length=NAME_MAX_LENGTH),
    AfterValidator(_non_blank),
]
# EmailStr trims surrounding whitespace before validating the address syntax.
Email = Annotated[EmailStr, Field(max_length=EMAIL_MAX_LENGTH)]


class StrictRequest(BaseModel):
    # Unknown fields are rejected (API specification section 10).
    model_config = ConfigDict(extra="forbid")


class RegisterRequest(StrictRequest):
    name: Name
    email: Email
    # Passwords are never trimmed or normalized; length counts Unicode characters.
    password: Annotated[
        str,
        StringConstraints(
            strip_whitespace=False, min_length=PASSWORD_MIN_LENGTH, max_length=PASSWORD_MAX_LENGTH
        ),
    ]


class LoginRequest(StrictRequest):
    # Login does not validate email syntax or password length, so every failure stays a
    # generic 401 instead of revealing which rule applied.
    email: Annotated[str, StringConstraints(min_length=1, max_length=EMAIL_MAX_LENGTH)]
    password: Annotated[str, StringConstraints(min_length=1, max_length=1024)]


class UserPublic(BaseModel):
    id: uuid.UUID
    name: str
    email: str

    model_config = ConfigDict(from_attributes=True)


class AuthSession(BaseModel):
    user: UserPublic
    csrf_token: str
