from uuid import UUID, uuid4

import pytest
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError

from app.database import engine, SessionLocal
from app.models import User, UserPreferences, SavedLocation


@pytest.fixture
def db():
    with SessionLocal() as session:
        try:
            yield session
        finally:
            session.rollback()


def create_user(db, email):
    user = User(
        email=email,
        password_hash="test-password-hash",
        first_name="Test",
        last_name="User",
    )

    db.add(user)
    db.flush()

    return user


def test_database_tables():
    expected_tables = {
        "users",
        "user_preferences",
        "astronomical_events",
        "news_articles",
        "saved_events",
        "saved_articles",
        "saved_locations",
        "observation_plans",
        "user_sessions",
    }

    existing_tables = set(inspect(engine).get_table_names())

    assert expected_tables.issubset(existing_tables)


def test_create_user(db):
    email = f"{uuid4()}@example.com"

    user = create_user(db, email)

    assert isinstance(user.id, UUID)
    assert user.email == email
    assert user.is_active is True


def test_duplicate_email(db):
    email = f"{uuid4()}@example.com"

    create_user(db, email)

    with pytest.raises(IntegrityError):
        create_user(db, email.upper())


def test_preferences_require_user(db):
    preferences = UserPreferences(user_id=uuid4())

    db.add(preferences)

    with pytest.raises(IntegrityError):
        db.flush()


def test_invalid_location_coordinates(db):
    user = create_user(db, f"{uuid4()}@example.com")

    location = SavedLocation(
        user_id=user.id,
        name="Test location",
        source="test",
        latitude=100.0,
        longitude=15.0,
    )

    db.add(location)

    with pytest.raises(IntegrityError):
        db.flush()