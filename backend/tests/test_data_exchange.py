"""Tests for XML and JSON observation plan exports."""

import xml.etree.ElementTree as ET

from datetime import datetime, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.database import engine, get_db
from app.main import app
from app.models import AstronomicalEvent
from app.rate_limit import auth_rate_limit_storage


BASE_URL = "/api/v1/data/plans/export"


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
        "notes": "Bring binoculars & camera. Čisto nebo <ideal> 🌙",
    }


def create_plan(client, plan_data):
    response = client.post(
        "/api/v1/plans",
        json=plan_data,
    )

    assert response.status_code == 201

    return response.json()["id"]


def test_json_export(client, plan_data, event):
    register_and_login(client)
    create_plan(client, plan_data)

    response = client.get(
        BASE_URL,
        params={"format": "json"},
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json"
    assert response.headers["content-disposition"] == (
        'attachment; filename="observation_plans.json"'
    )

    document = response.json()

    assert document["version"] == 1
    assert len(document["plans"]) == 1

    plan = document["plans"][0]

    assert plan["title"] == plan_data["title"]
    assert plan["location"] == plan_data["location"]
    assert plan["status"] == "planned"
    assert plan["notes"] == plan_data["notes"]

    assert plan["event"]["external_id"] == event.external_id
    assert plan["event"]["title"] == event.title
    assert plan["event"]["source"] == event.source

    assert plan["time_range"]["start_time"]
    assert plan["time_range"]["end_time"]

    assert "user_id" not in plan


def test_xml_export(client, plan_data, event):
    register_and_login(client)
    create_plan(client, plan_data)

    response = client.get(
        BASE_URL,
        params={"format": "xml"},
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/xml"
    assert response.headers["content-disposition"] == (
        'attachment; filename="observation_plans.xml"'
    )

    root = ET.fromstring(response.content)

    assert root.tag == "observation_plans"
    assert root.attrib["version"] == "1"

    plans = root.findall("plan")

    assert len(plans) == 1

    plan = plans[0]

    assert plan.findtext("title") == plan_data["title"]
    assert plan.findtext("location/name") == "Areh"
    assert plan.findtext("status") == "planned"
    assert plan.findtext("notes") == plan_data["notes"]

    assert plan.findtext("event/external_id") == event.external_id
    assert plan.findtext("event/title") == event.title

    assert float(
        plan.findtext("location/coordinates/latitude")
    ) == 46.497

    assert plan.find("user_id") is None


def test_single_plan_export(client, plan_data):
    register_and_login(client)

    plan_id = create_plan(client, plan_data)

    create_plan(
        client,
        {
            **plan_data,
            "title": "Another Observation",
        },
    )

    response = client.get(
        BASE_URL,
        params={
            "format": "json",
            "plan_id": plan_id,
        },
    )

    assert response.status_code == 200

    plans = response.json()["plans"]

    assert len(plans) == 1
    assert plans[0]["title"] == plan_data["title"]


@pytest.mark.parametrize("data_format", ["json", "xml"])
def test_empty_export(client, data_format):
    register_and_login(client)

    response = client.get(
        BASE_URL,
        params={"format": data_format},
    )

    assert response.status_code == 200

    if data_format == "json":
        assert response.json()["plans"] == []

    else:
        root = ET.fromstring(response.content)
        assert root.findall("plan") == []


def test_authentication_required(client):
    response = client.get(BASE_URL)

    assert response.status_code == 401


def test_export_user_isolation(client, plan_data):
    register_and_login(client)
    plan_id = create_plan(client, plan_data)

    # Authenticate as a different user.
    client.cookies.clear()
    register_and_login(client)

    response = client.get(
        BASE_URL,
        params={"plan_id": plan_id},
    )

    assert response.status_code == 404

    response = client.get(BASE_URL)

    assert response.status_code == 200
    assert response.json()["plans"] == []


def test_invalid_format(client):
    register_and_login(client)

    response = client.get(
        BASE_URL,
        params={"format": "csv"},
    )

    assert response.status_code == 422

def test_invalid_xml_characters(client, plan_data):
    register_and_login(client)

    plan_data["notes"] = "Observation\x0bnotes"

    create_plan(client, plan_data)

    # Invalid XML characters must prevent XML export.
    response = client.get(
        BASE_URL,
        params={"format": "xml"},
    )

    assert response.status_code == 409

    assert response.json()["detail"] == (
        "Unable to export observation plans as XML. "
        "Please use JSON format instead."
    )

    # JSON export must remain available.
    response = client.get(
        BASE_URL,
        params={"format": "json"},
    )

    assert response.status_code == 200

    assert (
        response.json()["plans"][0]["notes"]
        == plan_data["notes"]
    )