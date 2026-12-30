"""Tests for the central backend AI integration."""

import json
from datetime import datetime, timezone
from uuid import uuid4

import grpc
import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.api import ai
from app.database import engine, get_db
from app.main import app
from app.models import AstronomicalEvent
from app.rate_limit import auth_rate_limit_storage

from proto import observation_conditions_pb2 as pb2


BASE_URL = "/api/v1/ai"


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


@pytest.fixture
def authenticated_client(client):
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

    return client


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
        description="Annual meteor shower.",
        event_data={
            "circumstances": {
                "zhr": 100,
            },
        },
    )

    db.add(astronomical_event)
    db.commit()
    db.refresh(astronomical_event)

    return astronomical_event


@pytest.fixture
def preferences():
    return {
        "experience_level": "advanced",
        "equipment": [
            "binoculars",
            "camera",
        ],
        "observation_mode": "visual",
    }


@pytest.fixture
def mock_llm(monkeypatch):
    """Simulate the external LLM REST service."""

    original_client = httpx.AsyncClient

    def setup(payload, status_code=200):
        requests = []

        def handler(request):
            assert request.url.path == "/api/recommendations"

            requests.append(
                json.loads(request.content)
            )

            return httpx.Response(
                status_code=status_code,
                json=payload,
            )

        def create_client(**kwargs):
            return original_client(
                **kwargs,
                transport=httpx.MockTransport(handler),
            )

        monkeypatch.setattr(
            "app.clients.llm.httpx.AsyncClient",
            create_client,
        )

        return requests

    return setup


def test_event_facts(
    authenticated_client,
    event,
    mock_llm,
):
    requests = mock_llm({
        "feature": "facts",
        "result": {
            "event_name": event.title,
            "warning": None,
            "explanation": "A meteor shower.",
            "facts": [
                {
                    "title": "Meteor showers",
                    "description": "They occur when debris enters the atmosphere.",
                }
            ],
        },
    })

    response = authenticated_client.post(
        f"{BASE_URL}/facts",
        json={
            "event_id": str(event.id),
            "explanation_level": "simple",
            "interest": "science",
        },
    )

    assert response.status_code == 200
    assert response.json()["event_name"] == event.title

    payload = requests[0]

    assert payload["event"]["id"] == event.external_id
    assert payload["event"]["circumstances"]["zhr"] == 100
    assert payload["preferences"]["feature"] == "facts"
    assert payload["preferences"]["interest"] == "science"


def test_equipment_recommendations(
    authenticated_client,
    event,
    preferences,
    mock_llm,
):
    requests = mock_llm({
        "feature": "equipment",
        "result": {
            "event_name": event.title,
            "warning": None,
            "equipment": [
                {
                    "name": "Camera",
                    "reason": "Useful for photography.",
                }
            ],
            "general_advice": "Use existing equipment.",
        },
    })

    response = authenticated_client.post(
        f"{BASE_URL}/equipment",
        json={
            "event_id": str(event.id),
            "preferences": preferences,
        },
    )

    assert response.status_code == 200
    assert response.json()["equipment"][0]["name"] == "Camera"

    payload = requests[0]["preferences"]

    assert payload["experience"] == "advanced"
    assert payload["available_equipment"] == [
        "binoculars",
        "camera",
    ]


@pytest.mark.parametrize("weather_available", [True, False])
def test_observation_guide(
    authenticated_client,
    event,
    preferences,
    mock_llm,
    monkeypatch,
    weather_available,
):
    async def evaluate_conditions(request):
        assert request.time == "2027-08-12T20:00:00+00:00"
        if not weather_available:
            raise grpc.aio.AioRpcError(
                grpc.StatusCode.UNAVAILABLE,
                grpc.aio.Metadata(),
                grpc.aio.Metadata(),
                "Observation service unavailable.",
            )

        return pb2.ConditionsResponse(
            location=request.location,
            time=request.time,
            score=85,
            rating="Excellent",
            reasons=["Low cloud cover."],
            weather=pb2.HourlyWeather(
                time=request.time,
                cloud_cover=10,
                precipitation_probability=0,
                precipitation=0,
                wind_speed=3,
            ),
        )

    monkeypatch.setattr(
        ai.grpc_client,
        "evaluate_conditions",
        evaluate_conditions,
    )

    requests = mock_llm({
        "feature": "plan",
        "result": {
            "event_name": event.title,
            "warning": None,
            "steps": [
                {
                    "step": 1,
                    "title": "Prepare equipment",
                    "description": "Prepare before departure.",
                }
            ],
            "general_advice": "Check the observation conditions.",
        },
    })

    response = authenticated_client.post(
        f"{BASE_URL}/guide",
        json={
            "event_id": str(event.id),
            "location": {
                "name": "Areh",
                "latitude": 46.497,
                "longitude": 15.509,
            },
            "time_range": {
                "start_time": "2027-08-12T20:30:00Z",
                "end_time": "2027-08-12T22:00:00Z",
            },
            "preferences": preferences,
        },
    )

    assert response.status_code == 200
    assert len(response.json()["steps"]) == 1

    observation = requests[0]["preferences"]["observation"]

    assert observation["location"]["name"] == "Areh"
    assert datetime.fromisoformat(
        observation["planned_start"]
    ) == datetime(
        2027, 8, 12, 20, 30,
        tzinfo=timezone.utc,
    )

    if weather_available:
        assert observation["weather"]["score"] == 85
        assert observation["weather"]["rating"] == "Excellent"

    else:
        assert observation["weather"] is None


def test_nonexistent_event(authenticated_client):
    response = authenticated_client.post(
        f"{BASE_URL}/facts",
        json={"event_id": str(uuid4())},
    )

    assert response.status_code == 404


def test_authentication_required(client, event):
    response = client.post(
        f"{BASE_URL}/facts",
        json={"event_id": str(event.id)},
    )

    assert response.status_code == 401


def test_untrusted_origin(authenticated_client, event):
    response = authenticated_client.post(
        f"{BASE_URL}/facts",
        json={"event_id": str(event.id)},
        headers={"Origin": "https://untrusted.example.com"},
    )

    assert response.status_code == 403


@pytest.mark.parametrize(
    "payload",
    [
        {
            "feature": "facts",
            "result": {},
        },
        {
            "feature": "equipment",
            "result": {},
        },
    ],
)
def test_invalid_llm_response(
    authenticated_client,
    event,
    mock_llm,
    payload,
):
    mock_llm(payload)

    response = authenticated_client.post(
        f"{BASE_URL}/facts",
        json={"event_id": str(event.id)},
    )

    assert response.status_code == 502


@pytest.mark.parametrize(
    "service_status, expected_status",
    [
        (503, 503),
        (500, 502),
    ],
)
def test_llm_service_error(
    authenticated_client,
    event,
    mock_llm,
    service_status,
    expected_status,
):
    mock_llm(
        {"detail": "Service error."},
        status_code=service_status,
    )

    response = authenticated_client.post(
        f"{BASE_URL}/facts",
        json={"event_id": str(event.id)},
    )

    assert response.status_code == expected_status