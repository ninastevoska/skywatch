"""Tests for background synchronization scheduling."""

from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app import main, scheduler
from app.config import get_settings


@pytest.fixture
def db(monkeypatch):
    session_factory = MagicMock()
    session = session_factory.return_value.__enter__.return_value

    monkeypatch.setattr(scheduler, "SessionLocal", session_factory)

    return session


@pytest.mark.parametrize("has_previous_sync", [False, True])
def test_immediate_synchronization(db, has_previous_sync):
    now = datetime.now(timezone.utc)

    db.scalar.return_value = (
        now - timedelta(days=2) if has_previous_sync else None
    )

    next_sync = scheduler.get_next_event_sync()

    assert now <= next_sync <= datetime.now(timezone.utc)


def test_fresh_data_synchronization(db):
    settings = get_settings()
    last_sync = datetime.now(timezone.utc)

    db.scalar.return_value = last_sync

    expected = last_sync + timedelta(
        hours=settings.events_sync_interval_hours
    )

    assert scheduler.get_next_event_sync() == expected


def test_run_event_sync(db, monkeypatch):
    sync_function = MagicMock(
        return_value={"fetched": 1, "inserted": 1, "updated": 0}
    )

    monkeypatch.setattr(
        scheduler, "sync_astronomical_events", sync_function
    )

    scheduler.run_event_sync()

    sync_function.assert_called_once_with(db)


def test_scheduler_registration(monkeypatch):
    settings = get_settings()
    next_sync = datetime.now(timezone.utc) + timedelta(hours=24)

    monkeypatch.setattr(
        scheduler, "get_next_event_sync", lambda: next_sync
    )

    monkeypatch.setattr(
        scheduler, "get_next_news_sync", lambda: next_sync
    )

    background_scheduler = scheduler.start_scheduler()

    try:
        event_job = background_scheduler.get_job(
            "astronomical_events"
        )

        news_job = background_scheduler.get_job(
            "astronomy_news"
        )

        assert event_job is not None
        assert event_job.next_run_time == next_sync
        assert event_job.max_instances == 1
        assert event_job.trigger.interval == timedelta(
            hours=settings.events_sync_interval_hours
        )

        assert news_job is not None
        assert news_job.next_run_time == next_sync
        assert news_job.max_instances == 1
        assert news_job.trigger.interval == timedelta(
            hours=settings.news_sync_interval_hours
        )

    finally:
        background_scheduler.shutdown()


@pytest.mark.parametrize("enabled", [True, False])
def test_scheduler_lifecycle(monkeypatch, enabled):
    start_scheduler = MagicMock()

    monkeypatch.setattr(main.settings, "scheduler_enabled", enabled)
    monkeypatch.setattr(main, "start_scheduler", start_scheduler)

    with TestClient(main.app) as client:
        assert client.get("/").status_code == 200

    if enabled:
        start_scheduler.assert_called_once()
        start_scheduler.return_value.shutdown.assert_called_once()
    else:
        start_scheduler.assert_not_called()

@pytest.mark.parametrize("has_previous_sync", [False, True])
def test_immediate_news_synchronization(db, has_previous_sync):
    now = datetime.now(timezone.utc)

    db.scalar.return_value = (
        now - timedelta(days=2) if has_previous_sync else None
    )

    next_sync = scheduler.get_next_news_sync()

    assert now <= next_sync <= datetime.now(timezone.utc)


def test_fresh_news_synchronization(db):
    settings = get_settings()
    last_sync = datetime.now(timezone.utc)

    db.scalar.return_value = last_sync

    expected = last_sync + timedelta(
        hours=settings.news_sync_interval_hours
    )

    assert scheduler.get_next_news_sync() == expected


def test_run_news_sync(db, monkeypatch):
    sync_function = MagicMock(
        return_value={"fetched": 1, "inserted": 1, "updated": 0}
    )

    monkeypatch.setattr(
        scheduler, "sync_news_articles", sync_function
    )

    scheduler.run_news_sync()

    sync_function.assert_called_once_with(db)