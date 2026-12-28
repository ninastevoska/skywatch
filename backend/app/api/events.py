"""API endpoints for astronomical events."""

from datetime import date, datetime, time, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import AstronomicalEvent
from app.schemas.astronomical_events import (
    EventResponse,
    EventListResponse,
)


router = APIRouter(
    prefix="/events",
    tags=["Astronomical Events"],
)


@router.get("", response_model=EventListResponse)
def get_events(
    from_date: date | None = None,
    to_date: date | None = None,
    event_type: str | None = None,
    search: str | None = Query(default=None, max_length=100),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> EventListResponse:
    """Retrieve, search and filter astronomical events."""

    filters = []

    if from_date and to_date and from_date >= to_date:
        raise HTTPException(
            status_code=400,
            detail="The start date must be before the end date.",
        )

    if from_date:
        start = datetime.combine(
            from_date, time.min, tzinfo=timezone.utc
        )

        filters.append(AstronomicalEvent.start_at >= start)

    if to_date:
        end = datetime.combine(
            to_date, time.min, tzinfo=timezone.utc
        )

        filters.append(AstronomicalEvent.start_at < end)

    if event_type:
        filters.append(
            AstronomicalEvent.event_type == event_type
        )

    if search:
        filters.append(
            or_(
                AstronomicalEvent.title.icontains(
                    search, autoescape=True
                ),
                AstronomicalEvent.description.icontains(
                    search, autoescape=True
                ),
            )
        )

    total = db.scalar(
        select(func.count())
        .select_from(AstronomicalEvent)
        .where(*filters)
    )

    events = db.scalars(
        select(AstronomicalEvent)
        .where(*filters)
        .order_by(
            AstronomicalEvent.start_at,
            AstronomicalEvent.id,
        )
        .offset(offset)
        .limit(limit)
    ).all()

    return EventListResponse(
        total=total,
        events=[
            EventResponse.model_validate(event)
            for event in events
        ],
    )


@router.get("/{event_id}", response_model=EventResponse)
def get_event(
    event_id: UUID,
    db: Session = Depends(get_db),
) -> EventResponse:
    """Retrieve a single astronomical event."""

    event = db.get(AstronomicalEvent, event_id)

    if event is None:
        raise HTTPException(
            status_code=404,
            detail="Astronomical event not found.",
        )

    return EventResponse.model_validate(event)