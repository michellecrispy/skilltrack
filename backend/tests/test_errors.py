from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, ConfigDict, Field

from app.core.config import Settings
from app.core.errors import ApiError
from app.main import create_app


class Payload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    progress: int = Field(ge=0, le=100, strict=True)


def build_app() -> FastAPI:
    app = create_app(Settings(_env_file=None, session_secret="test"))

    @app.post("/_test/validate")
    def validate(payload: Payload) -> dict[str, int]:
        return {"progress": payload.progress}

    @app.get("/_test/conflict")
    def conflict() -> None:
        raise ApiError(409, message="Email already registered.")

    @app.get("/_test/rate-limited")
    def rate_limited() -> None:
        raise ApiError(429, headers={"Retry-After": "60"})

    @app.get("/_test/crash")
    def crash() -> None:
        raise RuntimeError("database password=hunter2 leaked?")

    return app


client = TestClient(build_app(), raise_server_exceptions=False)


def test_validation_error_envelope() -> None:
    response = client.post("/_test/validate", json={"progress": 150, "extra": 1})
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    assert error["message"] == "The request contains invalid fields."
    assert set(error["field_errors"]) == {"progress", "extra"}


def test_malformed_json_is_validation_error() -> None:
    response = client.post(
        "/_test/validate", content="{not json", headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 422
    assert "body" in response.json()["error"]["field_errors"]


def test_api_error_envelope() -> None:
    response = client.get("/_test/conflict")
    assert response.status_code == 409
    assert response.json() == {
        "error": {"code": "conflict", "message": "Email already registered."}
    }


def test_api_error_headers_are_preserved() -> None:
    response = client.get("/_test/rate-limited")
    assert response.status_code == 429
    assert response.headers["Retry-After"] == "60"
    assert response.json()["error"]["code"] == "rate_limited"


def test_unknown_route_returns_not_found_envelope() -> None:
    response = client.get("/does-not-exist")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_method_not_allowed_envelope() -> None:
    response = client.post("/health")
    assert response.status_code == 405
    assert response.json()["error"]["code"] == "method_not_allowed"


def test_unexpected_error_hides_internals() -> None:
    response = client.get("/_test/crash")
    assert response.status_code == 500
    assert response.json() == {
        "error": {"code": "internal_error", "message": "An unexpected error occurred."}
    }
    assert "hunter2" not in response.text


def test_cors_allows_configured_origin_only() -> None:
    allowed = client.options(
        "/health",
        headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET"},
    )
    assert allowed.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert allowed.headers["access-control-allow-credentials"] == "true"

    denied = client.get("/health", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in denied.headers
