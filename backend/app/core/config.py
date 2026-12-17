"""Centralized application settings loaded from environment variables and `.env`."""

from functools import lru_cache
from typing import Annotated, Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

PLACEHOLDER_SESSION_SECRET = "replace-with-a-long-random-secret"
MIN_PRODUCTION_SECRET_LENGTH = 32


class Settings(BaseSettings):
    """Backend configuration.

    Values are read from process environment variables first, then from a local `.env`
    file in the backend working directory. Field names map to upper-case variables,
    for example `database_url` -> `DATABASE_URL`.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        # Never echo raw input (which may include SESSION_SECRET) in validation errors.
        hide_input_in_errors=True,
    )

    app_name: str = "SkillTrack API"
    app_env: Literal["development", "test", "production"] = "development"
    database_url: str = "sqlite:///./skilltrack.db"
    database_echo: bool = False
    frontend_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:5173"],
        validation_alias="FRONTEND_ORIGIN",
    )
    session_secret: SecretStr
    session_cookie_secure: bool = False
    session_cookie_name: str = "skilltrack_session"
    # Narrow cookie path: the session cookie is only sent to the versioned API.
    session_cookie_path: str = "/api/v1"
    session_lifetime_days: int = Field(default=7, ge=1)

    # Maximum accepted request body; larger requests get 413 `payload_too_large`.
    max_request_body_bytes: int = Field(default=16 * 1024, ge=1024)

    # Authentication rate limits (attempts per rolling window). See API spec section 10.
    rate_limit_window_seconds: int = Field(default=15 * 60, ge=1)
    register_limit_per_ip: int = Field(default=5, ge=1)
    login_limit_per_ip: int = Field(default=10, ge=1)
    login_failure_limit_per_email: int = Field(default=5, ge=1)

    @field_validator("frontend_origins", mode="before")
    @classmethod
    def split_origins(cls, value: object) -> object:
        """Accept a comma-separated list such as `http://a,http://b`."""
        if isinstance(value, str):
            return [origin.strip().rstrip("/") for origin in value.split(",") if origin.strip()]
        return value

    @field_validator("frontend_origins")
    @classmethod
    def reject_wildcard_origin(cls, value: list[str]) -> list[str]:
        if "*" in value:
            raise ValueError("Wildcard origins are not allowed with credentialed requests.")
        return value

    @field_validator("session_secret")
    @classmethod
    def require_non_empty_secret(cls, value: SecretStr) -> SecretStr:
        if not value.get_secret_value().strip():
            raise ValueError("SESSION_SECRET must not be empty.")
        return value

    @model_validator(mode="after")
    def enforce_production_safety(self) -> "Settings":
        if self.app_env != "production":
            return self
        secret = self.session_secret.get_secret_value()
        if secret == PLACEHOLDER_SESSION_SECRET or len(secret) < MIN_PRODUCTION_SECRET_LENGTH:
            raise ValueError(
                "SESSION_SECRET must be a unique value of at least "
                f"{MIN_PRODUCTION_SECRET_LENGTH} characters in production."
            )
        if not self.session_cookie_secure:
            raise ValueError("SESSION_COOKIE_SECURE must be true in production.")
        return self

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")


@lru_cache
def get_settings() -> Settings:
    """Return the cached settings instance used by the application."""
    return Settings()
