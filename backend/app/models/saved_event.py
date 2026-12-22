"""SQLAlchemy model for saved astronomical events."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class SavedEvent(Base):
    """Associates a user with a saved astronomical event."""

    __tablename__ = "saved_events"

    user_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )

    event_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("astronomical_events.id", ondelete="CASCADE"),
        primary_key=True,
        index=True,
    )

    saved_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )