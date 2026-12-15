import pytest
from pydantic import ValidationError

from app.core.config import PLACEHOLDER_SESSION_SECRET, Settings

STRONG_SECRET = "x" * 48


def make_settings(monkeypatch: pytest.MonkeyPatch, **env: str) -> Settings:
    for key in ("APP_ENV", "DATABASE_URL", "FRONTEND_ORIGIN", "SESSION_SECRET"):
        monkeypatch.delenv(key, raising=False)
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    return Settings(_env_file=None)


def test_reads_values_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = make_settings(
        monkeypatch,
        DATABASE_URL="sqlite:///./other.db",
        FRONTEND_ORIGIN="http://localhost:5173, https://app.example.com/",
        SESSION_SECRET="dev-secret",
    )
    assert settings.database_url == "sqlite:///./other.db"
    assert settings.frontend_origins == ["http://localhost:5173", "https://app.example.com"]
    assert settings.session_secret.get_secret_value() == "dev-secret"
    assert settings.app_env == "development"


def test_reads_values_from_env_file(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    for key in ("APP_ENV", "DATABASE_URL", "FRONTEND_ORIGIN", "SESSION_SECRET"):
        monkeypatch.delenv(key, raising=False)
    env_file = tmp_path / ".env"
    env_file.write_text("DATABASE_URL=sqlite:///./from-file.db\nSESSION_SECRET=file-secret\n")
    settings = Settings(_env_file=env_file)
    assert settings.database_url == "sqlite:///./from-file.db"
    assert settings.frontend_origins == ["http://localhost:5173"]


def test_session_secret_is_required(monkeypatch: pytest.MonkeyPatch) -> None:
    with pytest.raises(ValidationError):
        make_settings(monkeypatch)


def test_secret_is_masked_in_repr(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = make_settings(monkeypatch, SESSION_SECRET="very-private")
    assert "very-private" not in repr(settings)


def test_wildcard_origin_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    with pytest.raises(ValidationError):
        make_settings(monkeypatch, SESSION_SECRET="s", FRONTEND_ORIGIN="*")


@pytest.mark.parametrize("secret", [PLACEHOLDER_SESSION_SECRET, "too-short"])
def test_production_rejects_weak_secret(monkeypatch: pytest.MonkeyPatch, secret: str) -> None:
    with pytest.raises(ValidationError):
        make_settings(
            monkeypatch, APP_ENV="production", SESSION_SECRET=secret, SESSION_COOKIE_SECURE="true"
        )


def test_production_requires_secure_cookie(monkeypatch: pytest.MonkeyPatch) -> None:
    with pytest.raises(ValidationError):
        make_settings(monkeypatch, APP_ENV="production", SESSION_SECRET=STRONG_SECRET)


def test_valid_production_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = make_settings(
        monkeypatch,
        APP_ENV="production",
        SESSION_SECRET=STRONG_SECRET,
        SESSION_COOKIE_SECURE="true",
    )
    assert settings.session_cookie_secure is True


def test_validation_errors_do_not_echo_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    with pytest.raises(ValidationError) as excinfo:
        make_settings(monkeypatch, APP_ENV="production", SESSION_SECRET="short-leaky-value")
    assert "short-leaky-value" not in str(excinfo.value)
