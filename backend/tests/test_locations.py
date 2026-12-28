"""Tests for the Location Finder integration."""

import json

import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.clients import location_finder


COORDINATES = {
    "latitude": 46.55583,
    "longitude": 15.64593,
}

LOCATION = {
    "name": "Maribor",
    "coordinates": COORDINATES,
}

DESTINATION = {
    "latitude": 46.568487,
    "longitude": 15.646258,
}


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def mock_http(monkeypatch):
    """Replace external HTTP communication with a test transport."""

    original_client = httpx.AsyncClient

    def install(handler):
        def create_client(*args, **kwargs):
            kwargs["transport"] = httpx.MockTransport(handler)

            return original_client(*args, **kwargs)

        monkeypatch.setattr(
            location_finder.httpx,
            "AsyncClient",
            create_client,
        )

    return install


def test_search_locations(client, mock_http):
    def handler(request):
        assert request.method == "GET"
        assert request.url.path == "/api/locations"
        assert request.url.params["name"] == "Maribor"
        assert request.url.params["limit"] == "3"

        return httpx.Response(
            200,
            json={"locations": [LOCATION]},
        )

    mock_http(handler)

    response = client.get(
        "/api/v1/locations/search",
        params={"name": "Maribor", "limit": 3},
    )

    assert response.status_code == 200

    locations = response.json()["locations"]

    assert len(locations) == 1
    assert locations[0]["name"] == "Maribor"
    assert locations[0]["coordinates"] == COORDINATES


def test_discover_locations(client, mock_http):
    def handler(request):
        assert request.method == "POST"
        assert request.url.path == "/api/discover"

        data = json.loads(request.content)

        assert data["origin"]["coordinates"] == COORDINATES
        assert data["transport_mode"] == "driving-car"
        assert data["range_value"] == 1800

        return httpx.Response(
            200,
            json={
                "origin": LOCATION,
                "transport_mode": "driving-car",
                "range_type": "time",
                "range_value": 1800,
                "isochrone": {
                    "type": "Polygon",
                    "coordinates": [[
                        [15.60, 46.50],
                        [15.70, 46.50],
                        [15.70, 46.60],
                        [15.60, 46.60],
                        [15.60, 46.50],
                    ]],
                },
                "candidates": [
                    {
                        "id": "1:123",
                        "osm_id": 123,
                        "osm_type": 1,
                        "name": "Mestni vrh",
                        "coordinates": DESTINATION,
                        "categories": ["peak"],
                        "travel_distance_m": 2366.35,
                        "travel_duration_seconds": 383.69,
                    }
                ],
                "total_candidates": 1,
                "warnings": [],
            },
        )

    mock_http(handler)

    response = client.post(
        "/api/v1/locations/discover",
        json={"origin": LOCATION},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total_candidates"] == 1
    assert data["isochrone"]["type"] == "Polygon"
    assert data["candidates"][0]["name"] == "Mestni vrh"
    assert data["candidates"][0]["travel_distance_m"] == 2366.35


def test_get_route(client, mock_http):
    def handler(request):
        assert request.method == "POST"
        assert request.url.path == "/api/route"

        data = json.loads(request.content)

        assert data["origin"] == COORDINATES
        assert data["destination"] == DESTINATION
        assert data["transport_mode"] == "foot-walking"

        return httpx.Response(
            200,
            json={
                "origin": COORDINATES,
                "destination": DESTINATION,
                "transport_mode": "foot-walking",
                "distance_m": 1766.9,
                "duration_seconds": 1272.2,
                "geometry": {
                    "type": "LineString",
                    "coordinates": [
                        [15.64593, 46.55583],
                        [15.646258, 46.568487],
                    ],
                },
                "warnings": [],
            },
        )

    mock_http(handler)

    response = client.post(
        "/api/v1/locations/route",
        json={
            "origin": COORDINATES,
            "destination": DESTINATION,
            "transport_mode": "foot-walking",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["distance_m"] == 1766.9
    assert data["duration_seconds"] == 1272.2
    assert data["geometry"]["type"] == "LineString"


def test_invalid_coordinates(client):
    response = client.post(
        "/api/v1/locations/route",
        json={
            "origin": {
                "latitude": 100,
                "longitude": 15.64593,
            },
            "destination": DESTINATION,
        },
    )

    assert response.status_code == 422


def test_invalid_search_name(client):
    response = client.get(
        "/api/v1/locations/search",
        params={"name": " "},
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "upstream_status, expected_status",
    [
        (422, 422),
        (503, 503),
        (504, 504),
        (500, 502),
    ],
)
def test_service_errors(
    client,
    mock_http,
    upstream_status,
    expected_status,
):
    def handler(request):
        return httpx.Response(
            upstream_status,
            json={"detail": "Service error."},
        )

    mock_http(handler)

    response = client.get(
        "/api/v1/locations/search",
        params={"name": "Maribor"},
    )

    assert response.status_code == expected_status


def test_service_unavailable(client, mock_http):
    def handler(request):
        raise httpx.ConnectError(
            "Connection refused.",
            request=request,
        )

    mock_http(handler)

    response = client.get(
        "/api/v1/locations/search",
        params={"name": "Maribor"},
    )

    assert response.status_code == 503


def test_service_timeout(client, mock_http):
    def handler(request):
        raise httpx.ReadTimeout(
            "Request timed out.",
            request=request,
        )

    mock_http(handler)

    response = client.get(
        "/api/v1/locations/search",
        params={"name": "Maribor"},
    )

    assert response.status_code == 504


def test_invalid_service_response(client, mock_http):
    def handler(request):
        return httpx.Response(
            200,
            json={"locations": "invalid data"},
        )

    mock_http(handler)

    response = client.get(
        "/api/v1/locations/search",
        params={"name": "Maribor"},
    )

    assert response.status_code == 502