"""Service operations for saved user content."""

from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models.astronomical_event import AstronomicalEvent
from app.models.news_article import NewsArticle
from app.models.saved_event import SavedEvent
from app.models.saved_article import SavedArticle
from app.models.saved_location import SavedLocation

from app.schemas.astronomical_events import EventResponse
from app.schemas.news import NewsArticleResponse
from app.schemas.locations import Coordinates

from app.schemas.saved import (
    SavedEventResponse,
    SavedEventListResponse,
    SavedArticleResponse,
    SavedArticleListResponse,
    SavedLocationData,
    SavedLocationResponse,
    SavedLocationListResponse,
)


class SavedItemNotFoundError(Exception):
    """The requested item does not exist."""


class DuplicateSavedLocationError(Exception):
    """The user has already saved this location."""


# Astronomical events

def get_saved_events(
    db: Session,
    user_id: UUID,
    limit: int = 100,
    offset: int = 0,
) -> SavedEventListResponse:
    """Retrieve astronomical events saved by a user."""

    total = db.scalar(
        select(func.count())
        .select_from(SavedEvent)
        .where(SavedEvent.user_id == user_id)
    ) or 0

    statement = (
        select(SavedEvent, AstronomicalEvent)
        .join(
            AstronomicalEvent,
            SavedEvent.event_id == AstronomicalEvent.id,
        )
        .where(SavedEvent.user_id == user_id)
        .order_by(
            SavedEvent.saved_at.desc(),
            SavedEvent.event_id,
        )
        .limit(limit)
        .offset(offset)
    )

    rows = db.execute(statement).all()

    events = [
        SavedEventResponse(
            event=EventResponse.model_validate(
                event,
                from_attributes=True,
            ),
            saved_at=saved_event.saved_at,
        )
        for saved_event, event in rows
    ]

    return SavedEventListResponse(
        total=total,
        events=events,
    )


def save_event(
    db: Session,
    user_id: UUID,
    event_id: UUID,
) -> None:
    """Save an existing astronomical event."""

    if db.get(AstronomicalEvent, event_id) is None:
        raise SavedItemNotFoundError(
            "Astronomical event not found."
        )

    statement = (
        insert(SavedEvent)
        .values(
            user_id=user_id,
            event_id=event_id,
        )
        .on_conflict_do_nothing(
            index_elements=[
                SavedEvent.user_id,
                SavedEvent.event_id,
            ]
        )
    )

    db.execute(statement)
    db.commit()


def remove_saved_event(
    db: Session,
    user_id: UUID,
    event_id: UUID,
) -> None:
    """Remove an astronomical event from saved events."""

    statement = delete(SavedEvent).where(
        SavedEvent.user_id == user_id,
        SavedEvent.event_id == event_id,
    )

    db.execute(statement)
    db.commit()


# News articles

def get_saved_articles(
    db: Session,
    user_id: UUID,
    limit: int = 100,
    offset: int = 0,
) -> SavedArticleListResponse:
    """Retrieve news articles saved by a user."""

    total = db.scalar(
        select(func.count())
        .select_from(SavedArticle)
        .where(SavedArticle.user_id == user_id)
    ) or 0

    statement = (
        select(SavedArticle, NewsArticle)
        .join(
            NewsArticle,
            SavedArticle.article_id == NewsArticle.id,
        )
        .where(SavedArticle.user_id == user_id)
        .order_by(
            SavedArticle.saved_at.desc(),
            SavedArticle.article_id,
        )
        .limit(limit)
        .offset(offset)
    )

    rows = db.execute(statement).all()

    articles = [
        SavedArticleResponse(
            article=NewsArticleResponse.model_validate(
                article,
                from_attributes=True,
            ),
            saved_at=saved_article.saved_at,
        )
        for saved_article, article in rows
    ]

    return SavedArticleListResponse(
        total=total,
        articles=articles,
    )


def save_article(
    db: Session,
    user_id: UUID,
    article_id: UUID,
) -> None:
    """Save an existing news article."""

    if db.get(NewsArticle, article_id) is None:
        raise SavedItemNotFoundError(
            "News article not found."
        )

    statement = (
        insert(SavedArticle)
        .values(
            user_id=user_id,
            article_id=article_id,
        )
        .on_conflict_do_nothing(
            index_elements=[
                SavedArticle.user_id,
                SavedArticle.article_id,
            ]
        )
    )

    db.execute(statement)
    db.commit()


def remove_saved_article(
    db: Session,
    user_id: UUID,
    article_id: UUID,
) -> None:
    """Remove a news article from saved articles."""

    statement = delete(SavedArticle).where(
        SavedArticle.user_id == user_id,
        SavedArticle.article_id == article_id,
    )

    db.execute(statement)
    db.commit()


# Observation locations

def to_saved_location_response(
    location: SavedLocation,
) -> SavedLocationResponse:
    """Convert a saved location into an API response."""

    return SavedLocationResponse(
        id=location.id,
        saved_at=location.saved_at,
        location=SavedLocationData(
            name=location.name,
            coordinates=Coordinates(
                latitude=location.latitude,
                longitude=location.longitude,
            ),
            source=location.source,
            external_id=location.external_id,
            category=location.category,
        ),
    )


def get_saved_locations(
    db: Session,
    user_id: UUID,
    limit: int = 100,
    offset: int = 0,
) -> SavedLocationListResponse:
    """Retrieve observation locations saved by a user."""

    total = db.scalar(
        select(func.count())
        .select_from(SavedLocation)
        .where(SavedLocation.user_id == user_id)
    ) or 0

    statement = (
        select(SavedLocation)
        .where(SavedLocation.user_id == user_id)
        .order_by(
            SavedLocation.saved_at.desc(),
            SavedLocation.id,
        )
        .limit(limit)
        .offset(offset)
    )

    locations = db.scalars(statement).all()

    return SavedLocationListResponse(
        total=total,
        locations=[
            to_saved_location_response(location)
            for location in locations
        ],
    )


def save_location(
    db: Session,
    user_id: UUID,
    data: SavedLocationData,
) -> SavedLocationResponse:
    """Save a geographic observation location."""

    statement = (
        insert(SavedLocation)
        .values(
            user_id=user_id,
            name=data.name,
            latitude=data.coordinates.latitude,
            longitude=data.coordinates.longitude,
            source=data.source,
            external_id=data.external_id,
            category=(
                data.category.value
                if data.category is not None
                else None
            ),
        )
        .on_conflict_do_nothing()
        .returning(SavedLocation)
    )

    location = db.scalars(statement).one_or_none()

    if location is None:
        db.rollback()

        raise DuplicateSavedLocationError(
            "This location has already been saved."
        )

    response = to_saved_location_response(location)

    db.commit()

    return response


def remove_saved_location(
    db: Session,
    user_id: UUID,
    location_id: UUID,
) -> None:
    """Remove a saved observation location."""

    statement = delete(SavedLocation).where(
        SavedLocation.user_id == user_id,
        SavedLocation.id == location_id,
    )

    db.execute(statement)
    db.commit()