"""SQLAlchemy model for saved news articles."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class SavedArticle(Base):
    """Associates a user with a saved news article."""

    __tablename__ = "saved_articles"

    user_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )

    article_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("news_articles.id", ondelete="CASCADE"),
        primary_key=True,
        index=True,
    )

    saved_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )