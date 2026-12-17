"""Request body size limit (API specification section 10: 16 KiB, 413 `payload_too_large`)."""

from fastapi.testclient import TestClient

REGISTER = "/api/v1/auth/register"
LIMIT = 16 * 1024


def test_oversized_body_returns_413_envelope(client: TestClient) -> None:
    body = '{"name": "' + "a" * LIMIT + '"}'
    response = client.post(REGISTER, content=body, headers={"Content-Type": "application/json"})
    assert response.status_code == 413
    assert response.json() == {
        "error": {"code": "payload_too_large", "message": "The request body is too large."}
    }


def test_chunked_body_without_length_is_limited(client: TestClient) -> None:
    def chunks():
        for _ in range(20):
            yield b"x" * 1024

    response = client.post(REGISTER, content=chunks(), headers={"Content-Type": "application/json"})
    assert response.status_code == 413


def test_body_at_limit_is_processed(client: TestClient) -> None:
    body = '{"pad": "' + "a" * (LIMIT - 11) + '"}'
    assert len(body.encode()) == LIMIT
    response = client.post(REGISTER, content=body, headers={"Content-Type": "application/json"})
    # Reaches validation (unknown and missing fields) rather than the size limit.
    assert response.status_code == 422


def test_413_response_keeps_cors_headers(client: TestClient) -> None:
    response = client.post(REGISTER, content="x" * (LIMIT + 1))
    assert response.status_code == 413
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
