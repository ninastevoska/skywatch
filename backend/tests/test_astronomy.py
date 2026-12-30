"""Tests for astronomical observability integration."""

from unittest.mock import Mock

import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.clients import spacecatalog


BASE_URL = "/api/v1/astronomy/ephemeris"


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def params():
    return {
        "latitude": 46.497,
        "longitude": 15.509,
        "time": "2027-01-15T19:30:00Z",
    }


@pytest.fixture
def ephemeris_data():
    return {
        "target": {
            "kind": "ephemeris",
            "name": "Saturn",
            "slug": "saturn",
            "category": "planet",
            "source": {
                "id": "curated",
                "name": "SpaceCatalog curated data",
                "license": "CC-BY-4.0",
            },
        },
        "observer": {
            "lat": 46.497,
            "lon": 15.509,
            "elevation_m": 0,
        },
        "window": {
            "start": "2027-01-15T11:07:27Z",
            "end": "2027-01-16T11:07:27Z",
            "hours": 24,
            "span": "24h",
        },
        "events": {
            "rise": None,
            "set": "2027-01-15T22:00:00Z",
            "transit": "2027-01-15T16:00:00Z",
            "transit_altitude_deg": 44.5,
            "circumpolar": False,
            "never_rises": False,
        },
        "observability": {
            "min_altitude_deg": 20,
            "hours_above_min_alt": 8.23,
            "hours_observable": 2.63,
            "windows": [
                {
                    "start": "2027-01-15T17:24:35Z",
                    "end": "2027-01-15T20:02:25Z",
                    "hours": 2.63,
                }
            ],
            "best": {
                "time": "2027-01-15T17:24:35Z",
                "altitude_deg": 40.86,
            },
        },
        "track": [
            {
                "time": "2027-01-15T19:30:00Z",
                "altitude_deg": 25,
                "azimuth_deg": 240,
                "direction": "WSW",
                "sun_altitude_deg": -39,
                "sky": "night",
            }
        ],
        "attribution": "Data from SpaceCatalog.org.",
    }


def mock_response(monkeypatch, payload, status_code=200):

    mock = Mock(
        return_value=httpx.Response(
            status_code=status_code,
            json=payload,
            request=httpx.Request(
                "GET",
                "https://spacecatalog.org/api/v1/ephemeris",
            ),
        )
    )

    monkeypatch.setattr(spacecatalog.httpx, "get", mock)

    return mock


def test_object_ephemeris(
    client, monkeypatch, params, ephemeris_data
):
    mock = mock_response(monkeypatch, ephemeris_data)

    response = client.get(
        BASE_URL,
        params={
            **params,
            "object_id": "saturn",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["target"]["name"] == "Saturn"
    assert data["observability"]["hours_observable"] == 2.63
    assert len(data["track"]) == 1

    mock.assert_called_once()

    sent_params = mock.call_args.kwargs["params"]

    assert sent_params["object"] == "saturn"
    assert sent_params["window"] == "24h"
    assert sent_params["step_min"] == 15
    assert sent_params["min_alt"] == 20


def test_radiant_ephemeris(
    client, monkeypatch, params, ephemeris_data
):
    ephemeris_data["target"] = {
        "kind": "position",
        "name": "48.2 +58.1",
        "slug": None,
        "category": None,
        "ra_deg": 48.2,
        "dec_deg": 58.1,
        "source": None,
    }

    mock = mock_response(monkeypatch, ephemeris_data)

    response = client.get(
        BASE_URL,
        params={
            **params,
            "ra_deg": 48.2,
            "dec_deg": 58.1,
        },
    )

    assert response.status_code == 200
    assert response.json()["target"]["kind"] == "position"

    sent_params = mock.call_args.kwargs["params"]

    assert sent_params["ra"] == 48.2
    assert sent_params["dec"] == 58.1
    assert "object" not in sent_params


def test_no_observable_windows(
    client, monkeypatch, params, ephemeris_data
):
    ephemeris_data["target"]["name"] = "Sun"
    ephemeris_data["target"]["slug"] = "sun"
    ephemeris_data["target"]["category"] = "star"

    ephemeris_data["observability"].update({
        "hours_observable": 0,
        "windows": [],
        "best": None,
    })

    mock_response(monkeypatch, ephemeris_data)

    response = client.get(
        BASE_URL,
        params={
            **params,
            "object_id": "sun",
        },
    )

    assert response.status_code == 200

    data = response.json()["observability"]

    assert data["hours_observable"] == 0
    assert data["windows"] == []
    assert data["best"] is None


@pytest.mark.parametrize(
    "target",
    [
        {},
        {"ra_deg": 48.2},
        {
            "object_id": "saturn",
            "ra_deg": 48.2,
            "dec_deg": 58.1,
        },
        {"object_id": "unknown"},
        {"ra_deg": 400, "dec_deg": 58.1},
    ],
)
def test_invalid_target(client, params, target):

    response = client.get(
        BASE_URL,
        params={
            **params,
            **target,
        },
    )

    assert response.status_code == 422


def test_invalid_location(client, params):

    response = client.get(
        BASE_URL,
        params={
            **params,
            "latitude": 100,
            "object_id": "saturn",
        },
    )

    assert response.status_code == 422


def test_missing_timezone(client, params):

    response = client.get(
        BASE_URL,
        params={
            **params,
            "time": "2027-01-15T19:30:00",
            "object_id": "saturn",
        },
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "upstream_status, expected_status",
    [
        (400, 400),
        (404, 404),
        (429, 503),
        (500, 502),
    ],
)
def test_service_errors(
    client,
    monkeypatch,
    params,
    upstream_status,
    expected_status,
):
    mock_response(
        monkeypatch,
        {"error": "Internal service error."},
        upstream_status,
    )

    response = client.get(
        BASE_URL,
        params={
            **params,
            "object_id": "saturn",
        },
    )

    assert response.status_code == expected_status
    assert "Internal service error" not in response.text


def test_service_timeout(client, monkeypatch, params):

    mock = Mock(
        side_effect=httpx.TimeoutException(
            "Internal timeout."
        )
    )

    monkeypatch.setattr(spacecatalog.httpx, "get", mock)

    response = client.get(
        BASE_URL,
        params={
            **params,
            "object_id": "saturn",
        },
    )

    assert response.status_code == 504
    assert "Internal timeout" not in response.text


def test_invalid_service_response(
    client, monkeypatch, params
):
    mock_response(
        monkeypatch,
        {"invalid": "response"},
    )

    response = client.get(
        BASE_URL,
        params={
            **params,
            "object_id": "saturn",
        },
    )

    assert response.status_code == 502


def test_time_outside_ephemeris_window(
    client, monkeypatch, params, ephemeris_data
):
    mock_response(monkeypatch, ephemeris_data)

    response = client.get(
        BASE_URL,
        params={
            **params,
            "object_id": "saturn",
            "time": "2027-01-17T19:30:00Z",
        },
    )

    assert response.status_code == 502