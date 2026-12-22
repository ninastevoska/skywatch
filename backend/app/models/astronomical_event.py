"""SQLAlchemy model for astronomical events."""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class AstronomicalEvent(Base):
    """Represents an astronomical event from an external data source."""

    __tablename__ = "astronomical_events"

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid4
    )

    external_id: Mapped[str] = mapped_column(String(255))
    source: Mapped[str] = mapped_column(String(100))

    title: Mapped[str] = mapped_column(String(255))
    event_type: Mapped[str] = mapped_column(String(100), index=True)
    description: Mapped[str | None] = mapped_column(Text)

    start_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), index=True
    )

    end_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )

    event_data: Mapped[dict] = mapped_column(
        JSONB, default=dict
    )

    synced_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    __table_args__ = (
        UniqueConstraint(
            "source",
            "external_id",
            name="uq_events_source_external_id",
        ),
        CheckConstraint(
            "end_at IS NULL OR end_at >= start_at",
            name="ck_events_time_range",
        ),
    )