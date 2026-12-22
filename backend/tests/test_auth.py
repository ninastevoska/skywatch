from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import engine, get_db
from app.main import app
from app.models import User, UserSession
from app.security import hash_session_token, verify_password
from app.rate_limit import auth_rate_limit_storage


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
def registration_data():
    return {
        "first_name": "Test",
        "last_name": "User",
        "email": f"{uuid4()}@example.com",
        "password": "SkyWatch demo account 2026!",
    }


def test_register_user(client, db, registration_data):
    response = client.post(
        "/api/v1/auth/register",
        json=registration_data,
    )

    assert response.status_code == 201

    data = response.json()

    assert data["id"]
    assert data["email"] == registration_data["email"]
    assert data["first_name"] == registration_data["first_name"]
    assert data["last_name"] == registration_data["last_name"]
    assert "password" not in data
    assert "password_hash" not in data

    user = db.scalar(
        select(User).where(User.email == data["email"])
    )

    assert user is not None
    assert user.password_hash != registration_data["password"]
    assert verify_password(
        registration_data["password"],
        user.password_hash,
    )


def test_register_duplicate_email(client, registration_data):
    first_response = client.post(
        "/api/v1/auth/register",
        json=registration_data,
    )

    assert first_response.status_code == 201

    registration_data["email"] = registration_data["email"].upper()

    second_response = client.post(
        "/api/v1/auth/register",
        json=registration_data,
    )

    assert second_response.status_code == 409


def test_register_invalid_email(client, registration_data):
    registration_data["email"] = "invalid-email"

    response = client.post(
        "/api/v1/auth/register",
        json=registration_data,
    )

    assert response.status_code == 422


def test_register_invalid_password(client, registration_data):
    registration_data["password"] = "short-secret"

    response = client.post(
        "/api/v1/auth/register",
        json=registration_data,
    )

    assert response.status_code == 422
    assert registration_data["password"] not in response.text


def register_and_login(client, registration_data):
    registration_response = client.post(
        "/api/v1/auth/register",
        json=registration_data,
    )

    assert registration_response.status_code == 201

    return client.post(
        "/api/v1/auth/login",
        json={
            "email": registration_data["email"],
            "password": registration_data["password"],
        },
    )


def test_login_and_logout(client, db, registration_data):
    settings = get_settings()
    response = register_and_login(client, registration_data)

    assert response.status_code == 200
    assert response.json()["email"] == registration_data["email"]

    token = client.cookies.get(settings.session_cookie_name)

    assert token is not None
    assert token not in response.text
    assert "httponly" in response.headers["set-cookie"].lower()

    token_hash = hash_session_token(token)

    session = db.scalar(
        select(UserSession).where(
            UserSession.token_hash == token_hash
        )
    )

    assert session is not None
    assert session.token_hash != token

    me_response = client.get("/api/v1/auth/me")

    assert me_response.status_code == 200
    assert me_response.json()["email"] == registration_data["email"]

    logout_response = client.post("/api/v1/auth/logout")

    assert logout_response.status_code == 204
    assert client.cookies.get(settings.session_cookie_name) is None

    assert db.scalar(
        select(UserSession).where(
            UserSession.token_hash == token_hash
        )
    ) is None

    assert client.get("/api/v1/auth/me").status_code == 401


def test_invalid_credentials(client, registration_data):
    response = client.post(
        "/api/v1/auth/register",
        json=registration_data,
    )

    assert response.status_code == 201

    wrong_password = client.post(
        "/api/v1/auth/login",
        json={
            "email": registration_data["email"],
            "password": "IncorrectPassword!",
        },
    )

    unknown_user = client.post(
        "/api/v1/auth/login",
        json={
            "email": f"{uuid4()}@example.com",
            "password": "IncorrectPassword!",
        },
    )

    assert wrong_password.status_code == 401
    assert unknown_user.status_code == 401
    assert wrong_password.json() == unknown_user.json()


def test_me_requires_authentication(client):
    response = client.get("/api/v1/auth/me")

    assert response.status_code == 401


@pytest.mark.parametrize("expiration_type", ["absolute", "idle"])
def test_expired_session(
    client, db, registration_data, expiration_type
):
    settings = get_settings()

    response = register_and_login(client, registration_data)

    assert response.status_code == 200

    token = client.cookies.get(settings.session_cookie_name)

    session = db.scalar(
        select(UserSession).where(
            UserSession.token_hash == hash_session_token(token)
        )
    )

    assert session is not None

    now = datetime.now(timezone.utc)

    if expiration_type == "absolute":
        session.created_at = now - timedelta(days=2)
        session.last_activity_at = now - timedelta(minutes=5)
        session.expires_at = now - timedelta(seconds=1)
    else:
        session.last_activity_at = now - timedelta(
            seconds=settings.session_idle_timeout_seconds + 1
        )
        session.created_at = session.last_activity_at

    db.commit()

    assert client.get("/api/v1/auth/me").status_code == 401


def test_untrusted_origin(client, registration_data):
    for endpoint in ("register", "login", "logout"):
        response = client.post(
            f"/api/v1/auth/{endpoint}",
            json=registration_data,
            headers={"Origin": "https://untrusted.example"},
        )

        assert response.status_code == 403


def test_missing_origin(client, registration_data):
    client.headers.pop("Origin", None)

    response = client.post(
        "/api/v1/auth/register",
        json=registration_data,
    )

    assert response.status_code == 403

def test_login_rate_limit(client, registration_data):
    login_data = {
        "email": registration_data["email"],
        "password": "IncorrectPassword!",
    }

    for _ in range(5):
        response = client.post(
            "/api/v1/auth/login",
            json=login_data,
        )

        assert response.status_code == 401

    response = client.post(
        "/api/v1/auth/login",
        json=login_data,
    )

    assert response.status_code == 429
    assert "retry-after" in response.headers


def test_registration_rate_limit(client, registration_data):
    for _ in range(5):
        response = client.post(
            "/api/v1/auth/register",
            json=registration_data,
        )

        assert response.status_code in (201, 409)

    response = client.post(
        "/api/v1/auth/register",
        json=registration_data,
    )

    assert response.status_code == 429