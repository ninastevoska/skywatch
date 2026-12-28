"""Tests for the astronomy news parser client."""

import json
import subprocess
from unittest.mock import MagicMock

import pytest

from app.clients.news_parser import NewsParserClient, NewsParserError


@pytest.fixture
def parser_client(tmp_path):
    client = NewsParserClient()
    client.parser_dir = tmp_path
    client.output_path = tmp_path / "astronomy_news.json"

    articles = [
        {
            "title": "Test astronomy article",
            "published_at": "2026-01-01T12:00:00Z",
            "summary": "Test summary",
            "article_url": "https://www.nasa.gov/blogs/watch-the-skies/test/",
            "image_url": None,
            "source": "NASA Watch the Skies",
        }
    ]

    client.output_path.write_text(
        json.dumps(articles),
        encoding="utf-8",
    )

    return client


def test_read_articles(parser_client):
    articles = parser_client.read_articles()

    assert len(articles) == 1
    assert articles[0].title == "Test astronomy article"


def test_get_articles(parser_client, monkeypatch):
    run = MagicMock()

    monkeypatch.setattr(subprocess, "run", run)

    articles = parser_client.get_articles()

    assert len(articles) == 1

    run.assert_called_once_with(
        ["node", "index.js"],
        cwd=parser_client.parser_dir,
        check=True,
        timeout=parser_client.timeout,
        shell=False,
        capture_output=True,
    )


def test_parser_failure(parser_client, monkeypatch):
    run = MagicMock(
        side_effect=subprocess.CalledProcessError(
            1, ["node", "index.js"]
        )
    )

    monkeypatch.setattr(subprocess, "run", run)

    with pytest.raises(NewsParserError):
        parser_client.get_articles()


@pytest.mark.parametrize(
    "content",
    ["invalid JSON", "[{}]", "[]"],
)
def test_invalid_articles(parser_client, content):
    parser_client.output_path.write_text(
        content,
        encoding="utf-8",
    )

    with pytest.raises(NewsParserError):
        parser_client.read_articles()