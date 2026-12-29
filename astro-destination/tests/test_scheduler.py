"""Tests for scheduled tourism data refresh."""

from datetime import timedelta

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI
from fastapi.testclient import TestClient

import main


def test_successful_refresh(monkeypatch):
    app = FastAPI()

    old_service = object()
    new_service = object()

    app.state.tourism_service = old_service

    monkeypatch.setattr(
        main,
        "load_tourism_service",
        lambda: new_service,
    )

    main.refresh_tourism_service(app)

    assert app.state.tourism_service is new_service


def test_failed_refresh_preserves_data(monkeypatch):
    app = FastAPI()

    old_service = object()

    app.state.tourism_service = old_service

    def failed_load():
        raise RuntimeError("Unable to download tourism data.")

    monkeypatch.setattr(
        main,
        "load_tourism_service",
        failed_load,
    )

    main.refresh_tourism_service(app)

    assert app.state.tourism_service is old_service


def test_scheduler_lifecycle(monkeypatch):
    service = object()

    scheduler = BackgroundScheduler(timezone="UTC")

    monkeypatch.setattr(
        main,
        "load_tourism_service",
        lambda: service,
    )

    monkeypatch.setattr(
        main,
        "BackgroundScheduler",
        lambda **kwargs: scheduler,
    )

    monkeypatch.setattr(
        main,
        "TOURISM_REFRESH_INTERVAL_HOURS",
        168,
    )

    with TestClient(main.app):
        assert main.app.state.tourism_service is service

        assert scheduler.running

        job = scheduler.get_job("tourism_refresh")

        assert job is not None
        assert job.trigger.interval == timedelta(days=7)
        assert job.max_instances == 1
        assert job.coalesce is True

    assert not scheduler.running
    assert main.app.state.tourism_service is None