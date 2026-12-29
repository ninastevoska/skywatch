"""Tests for astronomical observation plans."""

from datetime import datetime, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.database import engine, get_db
from app.main import app
from app.models import AstronomicalEvent
from app.rate_limit import auth_rate_limit_storage


BASE_URL = "/api/v1/plans"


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
            headers={"Origin": "http://localhost:5173"},
        ) as test_client:
            yield test_client

    finally:
        app.dependency_overrides.pop(get_db, None)
        auth_rate_limit_storage.reset()


def register_and_login(client):
    """Register and authenticate a test user."""

    data = {
        "first_name": "Test",
        "last_name": "User",
        "email": f"{uuid4()}@example.com",
        "password": "SkyWatch demo account 2026!",
    }

    response = client.post(
        "/api/v1/auth/register",
        json=data,
    )

    assert response.status_code == 201

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": data["email"],
            "password": data["password"],
        },
    )

    assert response.status_code == 200


@pytest.fixture
def event(db):
    astronomical_event = AstronomicalEvent(
        external_id=str(uuid4()),
        source="test",
        title="Test Meteor Shower",
        event_type="meteor_shower",
        start_at=datetime(
            2027, 8, 12, 20, 0,
            tzinfo=timezone.utc,
        ),
        event_data={},
    )

    db.add(astronomical_event)
    db.commit()
    db.refresh(astronomical_event)

    return astronomical_event


@pytest.fixture
def plan_data(event):
    return {
        "event_id": str(event.id),
        "title": "Meteor Shower Observation",
        "location": {
            "name": "Areh",
            "coordinates": {
                "latitude": 46.497,
                "longitude": 15.509,
            },
        },
        "planned_start": "2027-08-12T20:00:00Z",
        "planned_end": "2027-08-12T22:00:00Z",
        "status": "planned",
        "notes": "Bring binoculars.",
    }


def test_plan_lifecycle(client, plan_data):
    register_and_login(client)

    # Initially no plans
    response = client.get(BASE_URL)

    assert response.status_code == 200
    assert response.json()["total"] == 0

    # Create a plan
    response = client.post(BASE_URL, json=plan_data)

    assert response.status_code == 201

    data = response.json()
    plan_id = data["id"]

    assert data["plan"]["title"] == plan_data["title"]
    assert data["plan"]["status"] == "planned"
    assert data["created_at"]
    assert data["updated_at"]

    plan_url = f"{BASE_URL}/{plan_id}"

    # Retrieve the list
    response = client.get(BASE_URL)

    assert response.status_code == 200
    assert response.json()["total"] == 1

    # Retrieve the plan
    response = client.get(plan_url)

    assert response.status_code == 200
    assert response.json()["id"] == plan_id

    # Update the plan
    plan_data["title"] = "Updated Observation Plan"
    plan_data["status"] = "completed"

    response = client.put(plan_url, json=plan_data)

    assert response.status_code == 200

    data = response.json()["plan"]

    assert data["title"] == "Updated Observation Plan"
    assert data["status"] == "completed"

    # Verify the updated plan
    response = client.get(plan_url)

    assert response.json()["plan"]["status"] == "completed"

    # Delete the plan
    response = client.delete(plan_url)

    assert response.status_code == 204
    assert client.get(plan_url).status_code == 404
    assert client.get(BASE_URL).json()["total"] == 0


def test_filter_and_paginate_plans(client, plan_data):
    register_and_login(client)

    response = client.post(BASE_URL, json=plan_data)

    assert response.status_code == 201

    plan_data["title"] = "Completed Observation"
    plan_data["status"] = "completed"

    response = client.post(BASE_URL, json=plan_data)

    assert response.status_code == 201

    # Filter by status
    response = client.get(
        BASE_URL,
        params={"status": "completed"},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 1
    assert data["plans"][0]["plan"]["status"] == "completed"

    # Paginate
    response = client.get(
        BASE_URL,
        params={"limit": 1, "offset": 1},
    )

    assert response.status_code == 200
    assert response.json()["total"] == 2
    assert len(response.json()["plans"]) == 1


@pytest.mark.parametrize(
    "changes",
    [
        {
            "planned_end": "2027-08-12T19:00:00Z",
        },
        {
            "planned_start": "2027-08-12T20:00:00",
        },
        {
            "status": "invalid",
        },
        {
            "location": {
                "name": "Invalid Location",
                "coordinates": {
                    "latitude": 100,
                    "longitude": 15,
                },
            },
        },
    ],
)
def test_invalid_plan(client, plan_data, changes):
    register_and_login(client)

    plan_data.update(changes)

    response = client.post(BASE_URL, json=plan_data)

    assert response.status_code == 422


def test_nonexistent_event(client, plan_data):
    register_and_login(client)

    plan_data["event_id"] = str(uuid4())

    response = client.post(BASE_URL, json=plan_data)

    assert response.status_code == 404


def test_nonexistent_plan(client, plan_data):
    register_and_login(client)

    url = f"{BASE_URL}/{uuid4()}"

    assert client.get(url).status_code == 404
    assert client.put(url, json=plan_data).status_code == 404
    assert client.delete(url).status_code == 404


def test_authentication_required(client, plan_data):
    response = client.get(BASE_URL)

    assert response.status_code == 401

    response = client.post(BASE_URL, json=plan_data)

    assert response.status_code == 401


def test_plan_isolation(client, plan_data):
    register_and_login(client)

    response = client.post(BASE_URL, json=plan_data)

    assert response.status_code == 201

    plan_id = response.json()["id"]
    plan_url = f"{BASE_URL}/{plan_id}"

    # Authenticate a different user
    with TestClient(
        app,
        headers={"Origin": "http://localhost:5173"},
    ) as other_client:

        register_and_login(other_client)

        assert other_client.get(BASE_URL).json()["total"] == 0
        assert other_client.get(plan_url).status_code == 404

        response = other_client.put(
            plan_url,
            json=plan_data,
        )

        assert response.status_code == 404

        response = other_client.delete(plan_url)

        assert response.status_code == 404

    # The original plan still exists
    assert client.get(plan_url).status_code == 200


def test_untrusted_origin(client, plan_data):
    register_and_login(client)

    response = client.post(
        BASE_URL,
        json=plan_data,
        headers={"Origin": "https://untrusted.example.com"},
    )

    assert response.status_code == 403