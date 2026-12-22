"""Database connection and session management."""

from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings


settings = get_settings()

engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    connect_args={"connect_timeout": 5},
)

SessionLocal = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    """Base class for SQLAlchemy models."""

    pass


def get_db() -> Generator[Session, None, None]:
    """Provide a database session and ensure its cleanup."""
    with SessionLocal() as session:
        yield session


def check_database_connection() -> bool:
    """Check whether the database is accessible."""
    with engine.connect() as connection:
        return connection.execute(text("SELECT 1")).scalar_one() == 1