from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import engine, get_db
from app.main import app
from app.models import AstronomicalEvent
from app.schemas.astronomical_events import SpaceCatalogResponse
from app.services.astronomical_events import save_events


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
    app.dependency_overrides[get_db] = lambda: db

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_db, None)


@pytest.fixture
def event_data():
    marker = uuid4().hex

    return SpaceCatalogResponse.model_validate({
        "meta": {
            "from": "2030-01-01T00:00:00Z",
            "to": "2031-01-01T00:00:00Z",
            "count": 2,
            "limit": 500,
        },
        "attribution": "Test data",
        "events": [
            {
                "id": f"test-{marker}-1",
                "kind": "eclipse",
                "title": f"{marker} Solar eclipse",
                "time": "2030-01-01T10:00:00Z",
            },
            {
                "id": f"test-{marker}-2",
                "kind": "moon",
                "title": f"{marker} Full moon",
                "time": "2030-01-02T10:00:00Z",
            },
        ],
    })


def test_insert_and_update_events(db, event_data):
    result = save_events(db, event_data)

    assert result["inserted"] == 2
    assert result["updated"] == 0

    query = select(AstronomicalEvent).where(
        AstronomicalEvent.source == "spacecatalog",
        AstronomicalEvent.external_id == event_data.events[0].id,
    )

    event = db.scalar(query)
    assert event is not None

    original_id = event.id

    event_data.events[0].title = "Updated eclipse"

    result = save_events(db, event_data)

    assert result["inserted"] == 0
    assert result["updated"] == 2

    event = db.scalar(query)

    assert event.id == original_id
    assert event.title == "Updated eclipse"


def test_list_events(client, db, event_data):
    save_events(db, event_data)

    marker = event_data.events[0].title.split()[0]

    response = client.get(
        "/api/v1/events",
        params={
            "search": marker,
            "limit": 1,
            "offset": 1,
        },
    )

    assert response.status_code == 200
    assert response.json()["total"] == 2
    assert len(response.json()["events"]) == 1

    assert response.json()["events"][0]["event_type"] == "moon"


def test_filter_events(client, db, event_data):
    save_events(db, event_data)

    marker = event_data.events[0].title.split()[0]

    response = client.get(
        "/api/v1/events",
        params={
            "search": marker,
            "event_type": "eclipse",
            "from_date": "2030-01-01",
            "to_date": "2030-01-02",
        },
    )

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["events"][0]["event_type"] == "eclipse"


def test_event_details(client, db, event_data):
    save_events(db, event_data)

    event = db.scalar(
        select(AstronomicalEvent).where(
            AstronomicalEvent.source == "spacecatalog",
            AstronomicalEvent.external_id == event_data.events[0].id,
        )
    )

    response = client.get(f"/api/v1/events/{event.id}")

    assert response.status_code == 200
    assert response.json()["id"] == str(event.id)

    response = client.get(f"/api/v1/events/{uuid4()}")

    assert response.status_code == 404


def test_invalid_date_range(client):
    response = client.get(
        "/api/v1/events",
        params={
            "from_date": "2030-02-01",
            "to_date": "2030-01-01",
        },
    )

    assert response.status_code == 400