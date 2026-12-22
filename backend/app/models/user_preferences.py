"""SQLAlchemy model for user observation preferences."""

from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    Double,
    ForeignKey,
    Integer,
    String,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class UserPreferences(Base):
    """Stores a user's default observation and travel preferences."""

    __tablename__ = "user_preferences"

    user_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )

    location_name: Mapped[str | None] = mapped_column(String(255))

    latitude: Mapped[float | None] = mapped_column(Double)
    longitude: Mapped[float | None] = mapped_column(Double)

    transport_mode: Mapped[str | None] = mapped_column(String(20))
    max_travel_minutes: Mapped[int | None] = mapped_column(Integer)

    experience_level: Mapped[str | None] = mapped_column(String(20))

    equipment: Mapped[list[str]] = mapped_column(
        JSONB, default=list
    )

    __table_args__ = (
        CheckConstraint(
            "latitude BETWEEN -90 AND 90",
            name="ck_preferences_latitude",
        ),
        CheckConstraint(
            "longitude BETWEEN -180 AND 180",
            name="ck_preferences_longitude",
        ),
        CheckConstraint(
            "(latitude IS NULL) = (longitude IS NULL)",
            name="ck_preferences_coordinates",
        ),
        CheckConstraint(
            "max_travel_minutes > 0",
            name="ck_preferences_travel_minutes",
        ),
    )