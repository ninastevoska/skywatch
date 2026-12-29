"""Tests for asynchronous destination analysis."""

import json

import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.clients import location_finder


REQUEST_ID = "a1f1f22c-9254-406f-906e-9639ab56bbe8"

DESTINATION = {
    "location_id": "demo-maribor",
    "name": "Maribor",
    "latitude": 46.55583,
    "longitude": 15.64593,
}

STREAM_URL = f"/api/v1/destinations/{REQUEST_ID}/stream"


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def mock_http(monkeypatch):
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


def create_sse_response(data):
    """Create a simulated SSE response."""

    return httpx.Response(
        200,
        headers={"Content-Type": "text/event-stream"},
        text=f"data: {json.dumps(data)}\n\n",
    )


def read_sse_result(response):
    """Read the JSON payload from an SSE response."""

    assert response.status_code == 200

    assert response.headers["content-type"].startswith(
        "text/event-stream"
    )

    assert response.text.startswith("data: ")

    return json.loads(response.text.removeprefix("data: "))


def test_request_destination(client, mock_http):
    def handler(request):
        assert request.method == "POST"
        assert request.url.path == "/api/destinations"

        assert json.loads(request.content) == DESTINATION

        return httpx.Response(
            202,
            json={
                "request_id": REQUEST_ID,
                "status": "accepted",
            },
        )

    mock_http(handler)

    response = client.post(
        "/api/v1/destinations",
        json=DESTINATION,
    )

    assert response.status_code == 202

    assert response.json() == {
        "request_id": REQUEST_ID,
        "status": "accepted",
    }


def test_invalid_coordinates(client):
    response = client.post(
        "/api/v1/destinations",
        json={
            **DESTINATION,
            "latitude": 100,
        },
    )

    assert response.status_code == 422


def test_invalid_request_id(client):
    response = client.get(
        "/api/v1/destinations/invalid-id/stream"
    )

    assert response.status_code == 422


def test_successful_destination_result(client, mock_http):
    payload = {
        "request_id": REQUEST_ID,
        "status": "success",
        "event_type": "destination.completed",
        "municipality": {
            "code": "070",
            "name": "Maribor",
        },
        "tourism_data": {
            "year": 2026,
            "available_years": [2025, 2026],
            "monthly_overnights": [
                {
                    "month": 1,
                    "month_name": "January",
                    "overnights": 41243.0,
                },
                {
                    "month": 12,
                    "month_name": "December",
                    "overnights": None,
                },
            ],
            "extreme_months": {
                "municipality": "Maribor",
                "year": 2026,
                "most_visited": {
                    "month": "July",
                    "overnights": 69427,
                },
                "least_visited": {
                    "month": "November",
                    "overnights": 34107,
                },
            },
            "annual_trends": [
                {
                    "year": 2026,
                    "total_overnights": 536950.0,
                    "available_months": 11,
                    "complete_year": False,
                },
            ],
        },
    }

    def handler(request):
        assert request.method == "GET"

        assert request.url.path == (
            f"/api/destinations/{REQUEST_ID}/stream"
        )

        return create_sse_response(payload)

    mock_http(handler)

    response = client.get(STREAM_URL)

    result = read_sse_result(response)

    assert result["status"] == "success"
    assert result["request_id"] == REQUEST_ID
    assert result["municipality"] == payload["municipality"]
    assert result["tourism_data"] == payload["tourism_data"]


@pytest.mark.parametrize(
    "result_status",
    ["not_supported", "no_data", "error", "timeout"],
)
def test_unsuccessful_destination_result(
    client,
    mock_http,
    result_status,
):
    def handler(request):
        return create_sse_response({
            "request_id": REQUEST_ID,
            "status": result_status,
            "message": "Destination analysis unsuccessful.",
        })

    mock_http(handler)

    result = read_sse_result(
        client.get(STREAM_URL)
    )

    assert result["status"] == result_status
    assert result["message"]


def test_request_id_mismatch(client, mock_http):
    def handler(request):
        return create_sse_response({
            "request_id": "fc91913a-567e-4595-ace7-91dcdba5c5b9",
            "status": "not_supported",
            "message": "Location outside Slovenia.",
        })

    mock_http(handler)

    result = read_sse_result(
        client.get(STREAM_URL)
    )

    assert result["status"] == "error"
    assert result["request_id"] == REQUEST_ID


def test_invalid_success_result(client, mock_http):
    def handler(request):
        return create_sse_response({
            "request_id": REQUEST_ID,
            "status": "success",
        })

    mock_http(handler)

    result = read_sse_result(
        client.get(STREAM_URL)
    )

    assert result["status"] == "error"


def test_invalid_sse_payload(client, mock_http):
    def handler(request):
        return httpx.Response(
            200,
            headers={"Content-Type": "text/event-stream"},
            text="data: invalid-json\n\n",
        )

    mock_http(handler)

    result = read_sse_result(
        client.get(STREAM_URL)
    )

    assert result["status"] == "error"


def test_empty_stream(client, mock_http):
    def handler(request):
        return httpx.Response(
            200,
            headers={"Content-Type": "text/event-stream"},
            text="",
        )

    mock_http(handler)

    result = read_sse_result(
        client.get(STREAM_URL)
    )

    assert result["status"] == "error"


@pytest.mark.parametrize(
    "error_type, expected_status",
    [
        (httpx.ConnectError, "error"),
        (httpx.ReadTimeout, "timeout"),
    ],
)
def test_stream_communication_error(
    client,
    mock_http,
    error_type,
    expected_status,
):
    def handler(request):
        raise error_type(
            "Communication failed.",
            request=request,
        )

    mock_http(handler)

    result = read_sse_result(
        client.get(STREAM_URL)
    )

    assert result["status"] == expected_status


def test_destination_service_unavailable(client, mock_http):
    def handler(request):
        return httpx.Response(
            503,
            json={"detail": "Service unavailable."},
        )

    mock_http(handler)

    response = client.post(
        "/api/v1/destinations",
        json=DESTINATION,
    )

    assert response.status_code == 503