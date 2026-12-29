"""Tests for saved events, articles and locations."""

from datetime import datetime, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.database import engine, get_db
from app.main import app
from app.models import AstronomicalEvent, NewsArticle
from app.rate_limit import auth_rate_limit_storage


BASE_URL = "/api/v1/users/me"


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
        start_at=datetime.now(timezone.utc),
        event_data={},
    )

    db.add(astronomical_event)
    db.commit()
    db.refresh(astronomical_event)

    return astronomical_event


@pytest.fixture
def article(db):
    news_article = NewsArticle(
        title="Test Astronomy Article",
        source="test",
        source_url=f"https://example.com/{uuid4()}",
        published_at=datetime.now(timezone.utc),
    )

    db.add(news_article)
    db.commit()
    db.refresh(news_article)

    return news_article


@pytest.fixture
def location_data():
    return {
        "name": "Maribor",
        "coordinates": {
            "latitude": 46.55583,
            "longitude": 15.64593,
        },
        "source": "open-meteo",
        "external_id": None,
        "category": None,
    }


def test_saved_events(client, event):
    register_and_login(client)

    url = f"{BASE_URL}/saved-events"
    event_url = f"{url}/{event.id}"

    # Initially empty
    response = client.get(url)

    assert response.status_code == 200
    assert response.json()["total"] == 0

    # Save the event twice
    assert client.put(event_url).status_code == 204
    assert client.put(event_url).status_code == 204

    # Only one record must exist
    response = client.get(url)

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 1
    assert data["events"][0]["event"]["id"] == str(event.id)
    assert data["events"][0]["saved_at"]

    # Remove the event
    assert client.delete(event_url).status_code == 204
    assert client.get(url).json()["total"] == 0


def test_saved_articles(client, article):
    register_and_login(client)

    url = f"{BASE_URL}/saved-articles"
    article_url = f"{url}/{article.id}"

    assert client.get(url).json()["total"] == 0

    # Save the article twice
    assert client.put(article_url).status_code == 204
    assert client.put(article_url).status_code == 204

    response = client.get(url)

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 1

    assert (
        data["articles"][0]["article"]["id"]
        == str(article.id)
    )

    assert data["articles"][0]["saved_at"]

    # Remove the article
    assert client.delete(article_url).status_code == 204
    assert client.get(url).json()["total"] == 0


def test_saved_locations(client, location_data):
    register_and_login(client)

    url = f"{BASE_URL}/saved-locations"

    assert client.get(url).json()["total"] == 0

    # Save the location
    response = client.post(url, json=location_data)

    assert response.status_code == 201

    data = response.json()
    location_id = data["id"]

    assert data["location"]["name"] == "Maribor"
    assert data["saved_at"]

    # Reject duplicate location
    response = client.post(url, json=location_data)

    assert response.status_code == 409

    # Retrieve saved locations
    response = client.get(url)

    assert response.status_code == 200
    assert response.json()["total"] == 1

    # Remove the location
    response = client.delete(f"{url}/{location_id}")

    assert response.status_code == 204
    assert client.get(url).json()["total"] == 0


@pytest.mark.parametrize(
    "endpoint",
    [
        "saved-events",
        "saved-articles",
        "saved-locations",
    ],
)
def test_authentication_required(client, endpoint):
    response = client.get(f"{BASE_URL}/{endpoint}")

    assert response.status_code == 401


@pytest.mark.parametrize(
    "endpoint",
    [
        "saved-events",
        "saved-articles",
    ],
)
def test_nonexistent_item(client, endpoint):
    register_and_login(client)

    response = client.put(
        f"{BASE_URL}/{endpoint}/{uuid4()}"
    )

    assert response.status_code == 404


def test_invalid_location(client, location_data):
    register_and_login(client)

    location_data["coordinates"]["latitude"] = 100

    response = client.post(
        f"{BASE_URL}/saved-locations",
        json=location_data,
    )

    assert response.status_code == 422


def test_user_isolation(client, location_data):
    register_and_login(client)

    url = f"{BASE_URL}/saved-locations"

    response = client.post(url, json=location_data)

    assert response.status_code == 201

    location_id = response.json()["id"]

    # Authenticate a different user
    with TestClient(
        app,
        headers={"Origin": "http://localhost:5173"},
    ) as other_client:

        register_and_login(other_client)

        response = other_client.get(url)

        assert response.status_code == 200
        assert response.json()["total"] == 0

        # The second user cannot delete the first user's location
        response = other_client.delete(
            f"{url}/{location_id}"
        )

        assert response.status_code == 204

    # The location still belongs to the first user
    assert client.get(url).json()["total"] == 1


def test_untrusted_origin(client, location_data):
    register_and_login(client)

    response = client.post(
        f"{BASE_URL}/saved-locations",
        json=location_data,
        headers={"Origin": "https://untrusted.example.com"},
    )

    assert response.status_code == 403