"""Tests for user observation preferences."""

from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import engine, get_db
from app.main import app
from app.models import UserPreferences
from app.rate_limit import auth_rate_limit_storage


PREFERENCES_URL = "/api/v1/users/me/preferences"

TRUSTED_ORIGIN = "http://localhost:5173"

EMPTY_PREFERENCES = {
    "location": None,
    "transport_mode": None,
    "max_travel_minutes": None,
    "experience_level": None,
    "equipment": [],
}

PREFERENCES = {
    "location": {
        "name": "Maribor",
        "coordinates": {
            "latitude": 46.55583,
            "longitude": 15.64593,
        },
    },
    "transport_mode": "driving-car",
    "max_travel_minutes": 30,
    "experience_level": "beginner",
    "equipment": ["binoculars", "camera"],
}


@pytest.fixture
def db():
    with engine.connect() as connection:
        transaction = connection.begin()

        try:
            with Session(
                bind=connection,
                join_transaction_mode="create_savepoint",
            ) as session:
                yield session
        finally:
            transaction.rollback()


@pytest.fixture
def client(db):
    auth_rate_limit_storage.reset()

    app.dependency_overrides[get_db] = lambda: db

    try:
        with TestClient(
            app,
            headers={"Origin": TRUSTED_ORIGIN},
        ) as test_client:
            yield test_client

    finally:
        app.dependency_overrides.pop(get_db, None)
        auth_rate_limit_storage.reset()


def register_and_login(client):
    registration_data = {
        "first_name": "Test",
        "last_name": "User",
        "email": f"{uuid4()}@example.com",
        "password": "SkyWatch demo account 2026!",
    }

    response = client.post(
        "/api/v1/auth/register",
        json=registration_data,
    )

    assert response.status_code == 201

    user_id = UUID(response.json()["id"])

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": registration_data["email"],
            "password": registration_data["password"],
        },
    )

    assert response.status_code == 200

    return user_id


def test_empty_preferences(client):
    register_and_login(client)

    response = client.get(PREFERENCES_URL)

    assert response.status_code == 200
    assert response.json() == EMPTY_PREFERENCES


def test_create_and_update_preferences(client, db):
    user_id = register_and_login(client)

    response = client.put(
        PREFERENCES_URL,
        json=PREFERENCES,
    )

    assert response.status_code == 200
    assert response.json() == PREFERENCES

    response = client.get(PREFERENCES_URL)

    assert response.json() == PREFERENCES

    updated_preferences = {
        **PREFERENCES,
        "max_travel_minutes": 45,
        "experience_level": "intermediate",
    }

    response = client.put(
        PREFERENCES_URL,
        json=updated_preferences,
    )

    assert response.status_code == 200

    response = client.get(PREFERENCES_URL)

    assert response.json() == updated_preferences

    count = db.scalar(
        select(func.count())
        .select_from(UserPreferences)
        .where(UserPreferences.user_id == user_id)
    )

    assert count == 1


def test_reset_preferences(client):
    register_and_login(client)

    response = client.put(
        PREFERENCES_URL,
        json=PREFERENCES,
    )

    assert response.status_code == 200

    response = client.put(
        PREFERENCES_URL,
        json={},
    )

    assert response.status_code == 200
    assert response.json() == EMPTY_PREFERENCES

    response = client.get(PREFERENCES_URL)

    assert response.json() == EMPTY_PREFERENCES


@pytest.mark.parametrize(
    "invalid_preferences",
    [
        {
            "location": {
                "name": "Invalid location",
                "coordinates": {
                    "latitude": 100,
                    "longitude": 15.64593,
                },
            },
        },
        {
            "transport_mode": "driving-car",
            "max_travel_minutes": 120,
        },
        {
            "max_travel_minutes": 30,
        },
        {
            "equipment": ["camera", "camera"],
        },
        {
            "user_id": "unauthorized-user",
        },
    ],
)
def test_invalid_preferences(client, invalid_preferences):
    register_and_login(client)

    response = client.put(
        PREFERENCES_URL,
        json=invalid_preferences,
    )

    assert response.status_code == 422

    response = client.get(PREFERENCES_URL)

    assert response.json() == EMPTY_PREFERENCES


@pytest.mark.parametrize("method", ["GET", "PUT"])
def test_authentication_required(client, method):
    if method == "GET":
        response = client.get(PREFERENCES_URL)
    else:
        response = client.put(
            PREFERENCES_URL,
            json=PREFERENCES,
        )

    assert response.status_code == 401


def test_untrusted_origin(client):
    register_and_login(client)

    response = client.put(
        PREFERENCES_URL,
        json=PREFERENCES,
        headers={"Origin": "https://untrusted.example"},
    )

    assert response.status_code == 403

    response = client.get(PREFERENCES_URL)

    assert response.json() == EMPTY_PREFERENCES


def test_user_preferences_isolation(client):
    first_user_id = register_and_login(client)

    response = client.put(
        PREFERENCES_URL,
        json=PREFERENCES,
    )

    assert response.status_code == 200

    with TestClient(
        app,
        headers={"Origin": TRUSTED_ORIGIN},
    ) as second_client:

        second_user_id = register_and_login(second_client)

        assert first_user_id != second_user_id

        response = second_client.get(PREFERENCES_URL)

        assert response.status_code == 200
        assert response.json() == EMPTY_PREFERENCES

        second_preferences = {
            **EMPTY_PREFERENCES,
            "transport_mode": "foot-walking",
            "max_travel_minutes": 60,
            "experience_level": "advanced",
            "equipment": ["telescope"],
        }

        response = second_client.put(
            PREFERENCES_URL,
            json=second_preferences,
        )

        assert response.status_code == 200

        response = second_client.get(PREFERENCES_URL)

        assert response.json() == second_preferences

    response = client.get(PREFERENCES_URL)

    assert response.status_code == 200
    assert response.json() == PREFERENCES