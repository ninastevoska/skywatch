"""Background scheduling of external data synchronization."""

import logging
from datetime import datetime, timedelta, timezone

from apscheduler.schedulers.background import BackgroundScheduler
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError

from app.clients.spacecatalog import SpaceCatalogError
from app.config import get_settings

from app.database import SessionLocal
from app.models import AstronomicalEvent
from app.services.astronomical_events import sync_astronomical_events

from app.clients.news_parser import NewsParserError
from app.models import AstronomicalEvent, NewsArticle
from app.services.news import sync_news_articles


logger = logging.getLogger(__name__)


def run_event_sync() -> None:
    """Synchronize astronomical events in a separate database session."""

    try:
        with SessionLocal() as db:
            result = sync_astronomical_events(db)

        logger.info("Astronomical events synchronized: %s", result)

    except (SpaceCatalogError, SQLAlchemyError):
        logger.exception("Astronomical event synchronization failed.")


def get_next_event_sync() -> datetime:
    """Determine when astronomical events should be synchronized."""

    settings = get_settings()

    try:
        with SessionLocal() as db:
            last_sync = db.scalar(
                select(func.max(AstronomicalEvent.synced_at))
                .where(AstronomicalEvent.source == "spacecatalog")
            )
    except SQLAlchemyError:
        logger.exception("Unable to determine the last synchronization.")
        return datetime.now(timezone.utc)

    now = datetime.now(timezone.utc)

    if last_sync is None or last_sync.year != now.year:
        return now

    next_sync = last_sync + timedelta(
        hours=settings.events_sync_interval_hours
    )

    return max(now, next_sync)

def run_news_sync() -> None:
    """Synchronize astronomy news in a separate database session."""

    try:
        with SessionLocal() as db:
            result = sync_news_articles(db)

        logger.info("Astronomy news synchronized: %s", result)

    except (NewsParserError, SQLAlchemyError):
        logger.exception("Astronomy news synchronization failed.")


def get_next_news_sync() -> datetime:
    """Determine when astronomy news should be synchronized."""

    settings = get_settings()

    try:
        with SessionLocal() as db:
            last_sync = db.scalar(
                select(func.max(NewsArticle.synced_at))
                .where(NewsArticle.source == "NASA Watch the Skies")
            )
    except SQLAlchemyError:
        logger.exception("Unable to determine the last news synchronization.")
        return datetime.now(timezone.utc)

    now = datetime.now(timezone.utc)

    if last_sync is None:
        return now

    next_sync = last_sync + timedelta(
        hours=settings.news_sync_interval_hours
    )

    return max(now, next_sync)

def start_scheduler() -> BackgroundScheduler:
    """Configure and start background synchronization jobs."""

    settings = get_settings()

    scheduler = BackgroundScheduler(timezone=timezone.utc)

    scheduler.add_job(
        run_event_sync,
        trigger="interval",
        hours=settings.events_sync_interval_hours,
        id="astronomical_events",
        next_run_time=get_next_event_sync(),
        max_instances=1,
        coalesce=True,
        misfire_grace_time=None,
    )

    scheduler.add_job(
        run_news_sync,
        trigger="interval",
        hours=settings.news_sync_interval_hours,
        id="astronomy_news",
        next_run_time=get_next_news_sync(),
        max_instances=1,
        coalesce=True,
        misfire_grace_time=None,
    )

    scheduler.start()

    return scheduler