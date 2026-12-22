"""SQLAlchemy model for astronomical observation plans."""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Double,
    ForeignKey,
    String,
    Text,
    Uuid,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class ObservationPlan(Base):
    """Represents a personalized astronomical observation plan."""

    __tablename__ = "observation_plans"

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid4
    )

    user_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
    )

    event_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("astronomical_events.id", ondelete="RESTRICT"),
        index=True,
    )

    title: Mapped[str] = mapped_column(String(255))

    location_name: Mapped[str] = mapped_column(String(255))
    latitude: Mapped[float] = mapped_column(Double)
    longitude: Mapped[float] = mapped_column(Double)

    planned_start: Mapped[datetime] = mapped_column(
        DateTime(timezone=True)
    )

    planned_end: Mapped[datetime] = mapped_column(
        DateTime(timezone=True)
    )

    status: Mapped[str] = mapped_column(
        String(20), server_default="planned"
    )

    weather_data: Mapped[dict | None] = mapped_column(JSONB)
    route_data: Mapped[dict | None] = mapped_column(JSONB)
    ai_recommendations: Mapped[dict | None] = mapped_column(JSONB)

    notes: Mapped[str | None] = mapped_column(Text)

    google_calendar_event_id: Mapped[str | None] = mapped_column(
        String(255)
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )

    __table_args__ = (
        CheckConstraint(
            "latitude BETWEEN -90 AND 90",
            name="ck_observation_plans_latitude",
        ),
        CheckConstraint(
            "longitude BETWEEN -180 AND 180",
            name="ck_observation_plans_longitude",
        ),
        CheckConstraint(
            "planned_end > planned_start",
            name="ck_observation_plans_time_range",
        ),
        CheckConstraint(
            "status IN ('planned', 'completed', 'cancelled')",
            name="ck_observation_plans_status",
        ),
    )