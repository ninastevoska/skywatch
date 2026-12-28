"""Schemas for astronomical event data."""

from typing import Any

from pydantic import AwareDatetime, BaseModel, Field

from uuid import UUID
from pydantic import ConfigDict

class SpaceCatalogEvent(BaseModel):
    """Astronomical event received from SpaceCatalog."""

    id: str = Field(min_length=1, max_length=255)
    kind: str = Field(min_length=1, max_length=100)
    time: AwareDatetime
    title: str = Field(min_length=1, max_length=255)

    description: str | None = None
    summary: str | None = None
    objects: list[str] = Field(default_factory=list)
    position: dict[str, Any] | None = None
    circumstances: dict[str, Any] = Field(default_factory=dict)
    url: str | None = None
    source: dict[str, Any] | None = None


class SpaceCatalogMeta(BaseModel):
    """Metadata describing the returned event collection."""

    from_at: AwareDatetime = Field(alias="from")
    to_at: AwareDatetime = Field(alias="to")
    count: int = Field(ge=0)
    limit: int = Field(gt=0)


class SpaceCatalogResponse(BaseModel):
    """Response returned by the SpaceCatalog events endpoint."""

    meta: SpaceCatalogMeta
    attribution: str
    events: list[SpaceCatalogEvent]

class EventResponse(BaseModel):
    """Astronomical event returned to the frontend."""

    id: UUID
    external_id: str
    source: str
    title: str
    event_type: str
    description: str | None
    start_at: AwareDatetime
    end_at: AwareDatetime | None
    event_data: dict[str, Any]
    synced_at: AwareDatetime

    model_config = ConfigDict(from_attributes=True)


class EventListResponse(BaseModel):
    """Collection of astronomical events."""

    total: int
    events: list[EventResponse]