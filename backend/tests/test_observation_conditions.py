"""Tests for the Observation Conditions API integration."""

import json
from unittest.mock import AsyncMock

import grpc
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.api import observation_conditions as api
from proto import observation_conditions_pb2 as pb2


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def forecast_data():
    return {
        "location": {
            "name": "Maribor",
            "latitude": 46.55583,
            "longitude": 15.64593,
        },
        "time_range": {
            "start_time": "2026-12-29T18:00:00Z",
            "end_time": "2026-12-30T00:00:00Z",
        },
    }


@pytest.fixture
def location(forecast_data):
    return pb2.Location(**forecast_data["location"])


@pytest.fixture
def weather():
    return pb2.HourlyWeather(
        time="2026-12-29T18:00:00Z",
        cloud_cover=0,
        precipitation_probability=0,
        precipitation=0,
        wind_speed=2.7,
    )


def test_weather_forecast(
    client, monkeypatch, forecast_data, location, weather
):
    mock = AsyncMock(
        return_value=pb2.WeatherForecastResponse(
            location=location,
            hourly=[weather],
        )
    )

    monkeypatch.setattr(
        api.grpc_client, "get_weather_forecast", mock
    )

    response = client.post(
        "/api/v1/observation-conditions/forecast",
        json=forecast_data,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["location"]["name"] == "Maribor"
    assert len(data["hourly"]) == 1
    assert data["hourly"][0]["cloud_cover"] == 0
    assert data["hourly"][0]["wind_speed"] == 2.7

    mock.assert_awaited_once()

    request = mock.call_args.args[0]

    assert request.location.name == "Maribor"
    assert request.start_time == "2026-12-29T18:00:00+00:00"


def test_evaluate_conditions(
    client, monkeypatch, forecast_data, location, weather
):
    mock = AsyncMock(
        return_value=pb2.ConditionsResponse(
            location=location,
            time=weather.time,
            score=98,
            rating="Excellent",
            reasons=["Low cloud cover"],
            weather=weather,
        )
    )

    monkeypatch.setattr(
        api.grpc_client, "evaluate_conditions", mock
    )

    response = client.post(
        "/api/v1/observation-conditions/evaluate",
        json={
            "location": forecast_data["location"],
            "time": weather.time,
        },
    )

    assert response.status_code == 200
    assert response.json()["score"] == 98
    assert response.json()["rating"] == "Excellent"

    mock.assert_awaited_once()


def test_observation_windows(
    client, monkeypatch, forecast_data, location
):
    mock = AsyncMock(
        return_value=pb2.ObservationWindowsResponse(
            location=location,
            windows=[
                pb2.ObservationWindow(
                    start_time="2026-12-29T18:00:00Z",
                    end_time="2026-12-30T00:00:00Z",
                    average_score=98.2,
                    rating="Excellent",
                    is_recommended=True,
                )
            ],
        )
    )

    monkeypatch.setattr(
        api.grpc_client,
        "find_best_observation_windows",
        mock,
    )

    response = client.post(
        "/api/v1/observation-conditions/windows",
        json=forecast_data,
    )

    assert response.status_code == 200

    window = response.json()["windows"][0]

    assert window["average_score"] == 98.2
    assert window["is_recommended"] is True

    mock.assert_awaited_once()


def test_invalid_coordinates(client, forecast_data):
    forecast_data["location"]["latitude"] = 100

    response = client.post(
        "/api/v1/observation-conditions/forecast",
        json=forecast_data,
    )

    assert response.status_code == 422


def test_invalid_time_range(client, forecast_data):
    forecast_data["time_range"]["end_time"] = (
        "2026-12-29T10:00:00Z"
    )

    response = client.post(
        "/api/v1/observation-conditions/forecast",
        json=forecast_data,
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "grpc_status, expected_status",
    [
        (grpc.StatusCode.UNAVAILABLE, 503),
        (grpc.StatusCode.DEADLINE_EXCEEDED, 504),
    ],
)
def test_grpc_error(
    client,
    monkeypatch,
    forecast_data,
    grpc_status,
    expected_status,
):
    error = grpc.aio.AioRpcError(
        grpc_status,
        grpc.aio.Metadata(),
        grpc.aio.Metadata(),
        details="Internal service error",
    )

    mock = AsyncMock(side_effect=error)

    monkeypatch.setattr(
        api.grpc_client, "get_weather_forecast", mock
    )

    response = client.post(
        "/api/v1/observation-conditions/forecast",
        json=forecast_data,
    )

    assert response.status_code == expected_status
    assert "Internal service error" not in response.text


@pytest.mark.parametrize("second_location_fails", [False, True])
def test_location_comparison(
    client,
    monkeypatch,
    forecast_data,
    location,
    second_location_fails,
):
    ljubljana = pb2.Location(
        name="Ljubljana",
        latitude=46.05108,
        longitude=14.50513,
    )

    async def mock_stream(request):
        yield pb2.LocationComparisonResult(
            location=location,
            score=99.4,
            rating="Excellent",
            best_time="2026-12-29T23:00:00Z",
        )

        if second_location_fails:
            yield pb2.LocationComparisonResult(
                location=ljubljana,
                error="Internal service error",
            )
        else:
            yield pb2.LocationComparisonResult(
                location=ljubljana,
                score=83.7,
                rating="Excellent",
                best_time="2026-12-29T18:00:00Z",
            )

    monkeypatch.setattr(
        api.grpc_client,
        "stream_location_comparison",
        mock_stream,
    )

    response = client.post(
        "/api/v1/observation-conditions/compare/stream",
        json={
            "locations": [
                forecast_data["location"],
                {
                    "name": "Ljubljana",
                    "latitude": 46.05108,
                    "longitude": 14.50513,
                },
            ],
            "time_range": forecast_data["time_range"],
        },
    )

    assert response.status_code == 200
    assert "text/event-stream" in response.headers["content-type"]
    assert response.text.count("event: location") == 2
    assert "event: complete" in response.text

    events = response.text.strip().split("\n\n")

    second_event = events[1].splitlines()[1]
    second_result = json.loads(second_event.removeprefix("data: "))

    if second_location_fails:
        assert second_result["error"] is not None
        assert second_result["score"] is None
        assert "Internal service error" not in response.text
    else:
        assert second_result["score"] == 83.7
        assert second_result["error"] is None

@pytest.mark.parametrize(
    "selected_time, expected_time",
    [
        (
            "2026-12-29T18:30:00Z",
            "2026-12-29T18:00:00+00:00",
        ),
        (
            "2026-12-29T19:45:00+01:00",
            "2026-12-29T18:00:00+00:00",
        ),
        (
            "2026-12-30T00:15:00+01:00",
            "2026-12-29T23:00:00+00:00",
        ),
    ],
)
def test_evaluate_conditions_hour_alignment(
    client,
    monkeypatch,
    forecast_data,
    location,
    weather,
    selected_time,
    expected_time,
):
    weather.time = expected_time

    mock = AsyncMock(
        return_value=pb2.ConditionsResponse(
            location=location,
            time=weather.time,
            score=98,
            rating="Excellent",
            reasons=["Low cloud cover"],
            weather=weather,
        )
    )

    monkeypatch.setattr(
        api.grpc_client,
        "evaluate_conditions",
        mock,
    )

    response = client.post(
        "/api/v1/observation-conditions/evaluate",
        json={
            "location": forecast_data["location"],
            "time": selected_time,
        },
    )

    assert response.status_code == 200

    mock.assert_awaited_once()

    request = mock.call_args.args[0]

    assert request.time == expected_time


@pytest.mark.parametrize(
    "endpoint",
    ["forecast", "windows", "compare/stream"],
)
@pytest.mark.parametrize(
    "field, value",
    [
        ("start_time", "2026-12-29T18:30:00Z"),
        ("end_time", "2026-12-29T23:30:00Z"),
    ],
)
def test_invalid_weather_hour_alignment(
    client,
    forecast_data,
    endpoint,
    field,
    value,
):
    forecast_data["time_range"][field] = value

    if endpoint == "compare/stream":
        payload = {
            "locations": [
                forecast_data["location"],
                {
                    "name": "Ljubljana",
                    "latitude": 46.05108,
                    "longitude": 14.50513,
                },
            ],
            "time_range": forecast_data["time_range"],
        }

    else:
        payload = forecast_data

    response = client.post(
        f"/api/v1/observation-conditions/{endpoint}",
        json=payload,
    )

    assert response.status_code == 422