"""Tests for the tourism analytics integration."""

import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.clients import astro_destination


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
            astro_destination.httpx,
            "AsyncClient",
            create_client,
        )

    return install


@pytest.mark.parametrize(
    "endpoint, params, payload",
    [
        (
            "municipalities",
            {},
            {
                "municipalities": ["Bled", "Bohinj"],
            },
        ),
        (
            "years",
            {"municipality": "Bled"},
            {
                "municipality": "Bled",
                "years": [2025, 2026],
            },
        ),
        (
            "monthly",
            {"municipality": "Bled", "year": 2026},
            {
                "municipality": "Bled",
                "year": 2026,
                "months": [
                    {
                        "month": 1,
                        "month_name": "January",
                        "overnights": 35539.0,
                    },
                    {
                        "month": 12,
                        "month_name": "December",
                        "overnights": None,
                    },
                ],
            },
        ),
        (
            "compare",
            {
                "first": "Bled",
                "second": "Bohinj",
                "year": 2026,
            },
            {
                "first": "Bled",
                "second": "Bohinj",
                "year": 2026,
                "months": [
                    {
                        "month": 1,
                        "month_name": "January",
                        "first_overnights": 35539.0,
                        "second_overnights": 37199.0,
                    },
                    {
                        "month": 12,
                        "month_name": "December",
                        "first_overnights": None,
                        "second_overnights": None,
                    },
                ],
            },
        ),
        (
            "extremes",
            {"municipality": "Bled", "year": 2026},
            {
                "municipality": "Bled",
                "year": 2026,
                "most_visited": {
                    "month": "August",
                    "overnights": 235941,
                },
                "least_visited": {
                    "month": "February",
                    "overnights": 29589,
                },
            },
        ),
        (
            "trends",
            {"municipality": "Bled"},
            {
                "municipality": "Bled",
                "years": [
                    {
                        "year": 2025,
                        "total_overnights": 1216324.0,
                        "available_months": 12,
                        "complete_year": True,
                    },
                    {
                        "year": 2026,
                        "total_overnights": 1255390.0,
                        "available_months": 11,
                        "complete_year": False,
                    },
                ],
            },
        ),
    ],
)
def test_tourism_endpoints(
    client,
    mock_http,
    endpoint,
    params,
    payload,
):
    def handler(request):
        assert request.method == "GET"
        assert request.url.path == f"/api/{endpoint}"

        expected_params = {
            key: str(value)
            for key, value in params.items()
        }

        assert dict(request.url.params) == expected_params

        return httpx.Response(200, json=payload)

    mock_http(handler)

    response = client.get(
        f"/api/v1/tourism/{endpoint}",
        params=params,
    )

    assert response.status_code == 200
    assert response.json() == payload


@pytest.mark.parametrize(
    "params",
    [
        {"municipality": "Bled", "year": 1800},
        {"municipality": "", "year": 2026},
    ],
)
def test_invalid_query(client, mock_http, params):
    def handler(request):
        pytest.fail("Invalid request should not reach the service.")

    mock_http(handler)

    response = client.get(
        "/api/v1/tourism/monthly",
        params=params,
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "upstream_status, expected_status",
    [
        (400, 400),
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
        "/api/v1/tourism/municipalities"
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
        "/api/v1/tourism/municipalities"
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
        "/api/v1/tourism/municipalities"
    )

    assert response.status_code == 504


def test_invalid_service_response(client, mock_http):
    def handler(request):
        return httpx.Response(
            200,
            json={
                "municipality": "Bled",
                "year": 2026,
                "months": [
                    {
                        "month": 13,
                        "month_name": "Invalid",
                        "overnights": -100,
                    }
                ],
            },
        )

    mock_http(handler)

    response = client.get(
        "/api/v1/tourism/monthly",
        params={"municipality": "Bled", "year": 2026},
    )

    assert response.status_code == 502