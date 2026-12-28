"""Tests for astronomy news synchronization and API endpoints."""

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import engine, get_db
from app.main import app
from app.models import NewsArticle
from app.schemas.news import ScrapedNewsArticle
from app.services.news import save_articles


@pytest.fixture
def db():
    with engine.connect() as connection:
        transaction = connection.begin()

        try:
            with Session(
                bind=connection,
                join_transaction_mode="create_savepoint",
            ) as session:
                yield session
        finally:
            transaction.rollback()


@pytest.fixture
def client(db):
    app.dependency_overrides[get_db] = lambda: db

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_db, None)


@pytest.fixture
def articles():
    marker = uuid4().hex

    return [
        ScrapedNewsArticle(
            title=f"{marker} Meteor shower",
            published_at="2026-01-01T12:00:00Z",
            article_url=f"https://www.nasa.gov/{marker}/meteor",
            source="NASA Watch the Skies",
        ),
        ScrapedNewsArticle(
            title=f"{marker} Full moon",
            published_at="2026-01-02T12:00:00Z",
            article_url=f"https://www.nasa.gov/{marker}/moon",
            source="NASA Watch the Skies",
        ),
    ]


def test_insert_and_update_articles(db, articles):
    result = save_articles(db, articles)

    assert result == {
        "fetched": 2,
        "inserted": 2,
        "updated": 0,
    }

    source_url = str(articles[0].article_url)

    record = db.scalar(
        select(NewsArticle).where(
            NewsArticle.source_url == source_url
        )
    )

    original_id = record.id

    articles[0].title = "Updated astronomy article"

    result = save_articles(db, articles)

    assert result["inserted"] == 0
    assert result["updated"] == 2

    record = db.scalar(
        select(NewsArticle).where(
            NewsArticle.source_url == source_url
        )
    )

    assert record.id == original_id
    assert record.title == "Updated astronomy article"


def test_search_and_paginate_news(client, db, articles):
    save_articles(db, articles)

    marker = articles[0].title.split()[0]

    response = client.get(
        "/api/v1/news",
        params={"search": marker, "limit": 1},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 2
    assert len(data["articles"]) == 1
    assert data["articles"][0]["title"] == articles[1].title


def test_sort_news(client, db, articles):
    save_articles(db, articles)

    response = client.get(
        "/api/v1/news",
        params={
            "search": articles[0].title.split()[0],
            "sort": "oldest",
        },
    )

    assert response.status_code == 200
    assert response.json()["articles"][0]["title"] == articles[0].title


def test_filter_news_by_date(client, db, articles):
    save_articles(db, articles)

    response = client.get(
        "/api/v1/news",
        params={
            "search": articles[0].title.split()[0],
            "from_date": "2026-01-01",
            "to_date": "2026-01-02",
        },
    )

    assert response.status_code == 200
    assert response.json()["total"] == 1


def test_article_details(client, db, articles):
    save_articles(db, articles)

    record = db.scalar(
        select(NewsArticle).where(
            NewsArticle.source_url == str(articles[0].article_url)
        )
    )

    response = client.get(f"/api/v1/news/{record.id}")

    assert response.status_code == 200
    assert response.json()["title"] == articles[0].title

    assert client.get(f"/api/v1/news/{uuid4()}").status_code == 404


def test_invalid_date_range(client):
    response = client.get(
        "/api/v1/news",
        params={
            "from_date": "2026-02-01",
            "to_date": "2026-01-01",
        },
    )

    assert response.status_code == 400