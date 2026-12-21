import logging

from fastapi.testclient import TestClient

import main
from database import get_db


def test_request_logging_records_method_path_and_status(client, caplog):
    with caplog.at_level(logging.INFO):
        response = client.get("/health")

    assert response.status_code == 200
    assert "GET /health -> 200" in caplog.text


def test_unhandled_exception_returns_safe_500_json(caplog):
    class CrashingSession:
        def execute(self, _statement):
            raise RuntimeError("Unexpected bug")

    def override_crashing_db():
        yield CrashingSession()

    main.app.dependency_overrides[get_db] = override_crashing_db
    try:
        with TestClient(main.app, raise_server_exceptions=False) as test_client:
            with caplog.at_level(logging.ERROR):
                response = test_client.get("/health")
    finally:
        main.app.dependency_overrides.clear()

    assert response.status_code == 500
    assert response.json() == {"detail": "Internal server error"}
    assert "Unexpected bug" not in response.text
    assert "Unhandled error during GET /health" in caplog.text


def test_cors_allows_configured_frontend_origin(client):
    response = client.options(
        "/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "Authorization,Content-Type",
        },
    )

    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_cors_blocks_unlisted_origin(client):
    response = client.options(
        "/health",
        headers={
            "Origin": "https://evil.example",
            "Access-Control-Request-Method": "GET",
        },
    )

    assert "access-control-allow-origin" not in response.headers