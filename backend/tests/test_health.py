"""Tests for the initial SkyWatch API endpoints."""

from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app


client = TestClient(app)
settings = get_settings()


def test_health_check():
    response = client.get(f"{settings.api_prefix}/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": settings.app_name,
        "version": settings.app_version,
        "environment": settings.app_env,
    }


def test_root_endpoint():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {
        "service": settings.app_name,
        "version": settings.app_version,
        "documentation": "/docs",
    }


def test_openapi_schema():
    response = client.get("/openapi.json")

    assert response.status_code == 200

    schema = response.json()

    assert schema["info"]["title"] == settings.app_name
    assert schema["info"]["version"] == settings.app_version
    assert f"{settings.api_prefix}/health" in schema["paths"]


def test_swagger_documentation():
    response = client.get("/docs")

    assert response.status_code == 200


def test_cors_allowed_origin():
    origin = settings.cors_origins[0]

    response = client.get(
        f"{settings.api_prefix}/health",
        headers={"Origin": origin},
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == origin


def test_unknown_endpoint():
    response = client.get("/nonexistent")

    assert response.status_code == 404
