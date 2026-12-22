"""Tests for the initial SkyWatch API endpoints."""

from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app

from sqlalchemy.exc import SQLAlchemyError

from app.api import health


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

def test_database_health_available(monkeypatch):
    monkeypatch.setattr(
        health,
        "check_database_connection",
        lambda: True,
    )

    response = client.get(
        f"{settings.api_prefix}/health/database"
    )

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "database": "available",
    }


def test_database_health_unavailable(monkeypatch):
    monkeypatch.setattr(
        health,
        "check_database_connection",
        lambda: False,
    )

    response = client.get(
        f"{settings.api_prefix}/health/database"
    )

    assert response.status_code == 503
    assert response.json() == {
        "detail": "Database unavailable",
    }


def test_database_health_connection_error(monkeypatch):
    def raise_database_error():
        raise SQLAlchemyError("Connection failed")

    monkeypatch.setattr(
        health,
        "check_database_connection",
        raise_database_error,
    )

    response = client.get(
        f"{settings.api_prefix}/health/database"
    )

    assert response.status_code == 503
    assert response.json() == {
        "detail": "Database unavailable",
    }