"""Schemas for saved events, articles and observation locations."""

from uuid import UUID

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
)

from app.schemas.astronomical_events import EventResponse
from app.schemas.news import NewsArticleResponse
from app.schemas.locations import Coordinates, LocationCategory


class SavedEventResponse(BaseModel):
    """An astronomical event saved by a user."""

    event: EventResponse
    saved_at: AwareDatetime


class SavedEventListResponse(BaseModel):
    """List of saved astronomical events."""

    total: int = Field(ge=0)
    events: list[SavedEventResponse]


class SavedArticleResponse(BaseModel):
    """A news article saved by a user."""

    article: NewsArticleResponse
    saved_at: AwareDatetime


class SavedArticleListResponse(BaseModel):
    """List of saved news articles."""

    total: int = Field(ge=0)
    articles: list[SavedArticleResponse]


class SavedLocationData(BaseModel):
    """Geographic information about a saved location."""

    name: str = Field(min_length=1, max_length=255)
    coordinates: Coordinates

    source: str = Field(min_length=1, max_length=100)
    external_id: str | None = Field(
        default=None,
        min_length=1,
        max_length=255,
    )

    category: LocationCategory | None = None

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )


class SavedLocationResponse(BaseModel):
    """An observation location saved by a user."""

    id: UUID
    location: SavedLocationData
    saved_at: AwareDatetime


class SavedLocationListResponse(BaseModel):
    """List of saved observation locations."""

    total: int = Field(ge=0)
    locations: list[SavedLocationResponse]