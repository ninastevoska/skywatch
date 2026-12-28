"""Synchronization of astronomical events."""

from datetime import date, datetime, timezone

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.clients.spacecatalog import (
    SpaceCatalogClient,
    SpaceCatalogError,
)
from app.models import AstronomicalEvent
from app.schemas.astronomical_events import SpaceCatalogResponse


SOURCE = "spacecatalog"


def save_events(
    db: Session,
    data: SpaceCatalogResponse,
) -> dict[str, int]:
    """Insert new events and update existing events."""

    external_ids = [event.id for event in data.events]

    if len(external_ids) != len(set(external_ids)):
        raise SpaceCatalogError(
            "Duplicate event identifiers in the response."
        )

    inserted = 0
    updated = 0

    now = datetime.now(timezone.utc)

    try:
        existing_events = db.scalars(
            select(AstronomicalEvent).where(
                AstronomicalEvent.source == SOURCE,
                AstronomicalEvent.external_id.in_(external_ids),
            )
        ).all()

        existing_by_id = {
            event.external_id: event
            for event in existing_events
        }

        for event in data.events:
            record = existing_by_id.get(event.id)

            if record is None:
                record = AstronomicalEvent(
                    source=SOURCE,
                    external_id=event.id,
                )

                db.add(record)
                inserted += 1

            else:
                updated += 1

            record.title = event.title
            record.event_type = event.kind
            record.description = event.description
            record.start_at = event.time
            record.end_at = None
            record.synced_at = now

            record.event_data = {
                "summary": event.summary,
                "objects": event.objects,
                "position": event.position,
                "circumstances": event.circumstances,
                "url": event.url,
                "source": event.source,
                "attribution": data.attribution,
            }

        db.commit()

    except SQLAlchemyError:
        db.rollback()
        raise

    return {
        "fetched": len(data.events),
        "inserted": inserted,
        "updated": updated,
    }


def sync_astronomical_events(db: Session) -> dict[str, int]:
    """Synchronize events for the current and next calendar year."""

    year = datetime.now(timezone.utc).year

    from_date = date(year, 1, 1)
    to_date = date(year + 2, 1, 1)

    client = SpaceCatalogClient()

    data = client.get_events(from_date, to_date)

    if not data.events:
        raise SpaceCatalogError(
            "No astronomical events were returned."
        )

    return save_events(db, data)