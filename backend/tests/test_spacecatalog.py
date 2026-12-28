from datetime import date

import httpx
import pytest

from app.clients.spacecatalog import (
    SpaceCatalogClient,
    SpaceCatalogError,
)


FROM_DATE = date(2026, 1, 1)
TO_DATE = date(2028, 1, 1)


@pytest.fixture
def payload():
    return {
        "meta": {
            "from": "2026-01-01T00:00:00Z",
            "to": "2028-01-01T00:00:00Z",
            "count": 1,
            "limit": 500,
        },
        "attribution": "SpaceCatalog test data",
        "events": [
            {
                "id": "test-eclipse",
                "kind": "eclipse",
                "title": "Solar eclipse",
                "time": "2026-08-12T17:00:00Z",
            }
        ],
    }


def mock_response(monkeypatch, payload, status_code=200):
    def fake_get(url, params, timeout):
        assert params["from"] == FROM_DATE.isoformat()
        assert params["to"] == TO_DATE.isoformat()

        return httpx.Response(
            status_code=status_code,
            json=payload,
            request=httpx.Request("GET", url),
        )

    monkeypatch.setattr(
        "app.clients.spacecatalog.httpx.get",
        fake_get,
    )


def test_get_events(monkeypatch, payload):
    mock_response(monkeypatch, payload)

    result = SpaceCatalogClient().get_events(FROM_DATE, TO_DATE)

    assert len(result.events) == 1
    assert result.events[0].title == "Solar eclipse"


def test_api_error(monkeypatch, payload):
    mock_response(monkeypatch, payload, status_code=503)

    with pytest.raises(SpaceCatalogError):
        SpaceCatalogClient().get_events(FROM_DATE, TO_DATE)


def test_invalid_event_data(monkeypatch, payload):
    del payload["events"][0]["time"]

    mock_response(monkeypatch, payload)

    with pytest.raises(SpaceCatalogError):
        SpaceCatalogClient().get_events(FROM_DATE, TO_DATE)


@pytest.mark.parametrize(
    "field, value",
    [("count", 2), ("limit", 1)],
)
def test_incomplete_response(monkeypatch, payload, field, value):
    payload["meta"][field] = value

    mock_response(monkeypatch, payload)

    with pytest.raises(SpaceCatalogError):
        SpaceCatalogClient().get_events(FROM_DATE, TO_DATE)