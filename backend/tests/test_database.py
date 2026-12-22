"""Tests for database configuration and connectivity."""

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import engine, get_db, check_database_connection


def test_database_url():
    settings = get_settings()
    url = settings.database_url

    assert url.drivername == "postgresql+psycopg"
    assert url.host == settings.postgres_host
    assert url.port == settings.postgres_port
    assert url.database == settings.postgres_db
    assert url.username == settings.postgres_user


def test_database_password_is_masked():
    settings = get_settings()

    assert ":***@" in str(settings.database_url)


def test_database_connection():
    assert check_database_connection() is True


def test_database_query():
    with engine.connect() as connection:
        result = connection.execute(text("SELECT 2 + 3"))

        assert result.scalar_one() == 5


def test_database_session():
    session_generator = get_db()
    session = next(session_generator)

    try:
        assert isinstance(session, Session)
        assert session.execute(text("SELECT 1")).scalar_one() == 1
    finally:
        session_generator.close()