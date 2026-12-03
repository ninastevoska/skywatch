"""Tests for asynchronous destination analysis."""

import json
from unittest.mock import Mock, patch

import pika
import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.destinations import router
from app import destination_messaging as messaging


@pytest.fixture
def client():
    app = FastAPI()
    app.include_router(router)

    return TestClient(app)


@pytest.fixture(autouse=True)
def clear_results():
    with messaging.results_lock:
        messaging.destination_results.clear()

    yield

    with messaging.results_lock:
        messaging.destination_results.clear()


def sample_request():
    return {
        "location_id": "12345",
        "name": "Maribor viewpoint",
        "latitude": 46.5547,
        "longitude": 15.6459,
    }


def sample_result():
    return {
        "request_id": "test-request-001",
        "event_type": "destination.completed",
        "status": "success",
        "municipality": {
            "code": "070",
            "name": "Maribor",
        },
        "tourism_data": {
            "year": 2026,
            "monthly_overnights": [],
        },
    }


@patch("app.destination_messaging.create_connection")
def test_publish_destination_request(mock_connection):
    connection = mock_connection.return_value
    channel = connection.channel.return_value

    request_id = messaging.publish_destination_request(
        **sample_request()
    )

    channel.basic_publish.assert_called_once()

    arguments = channel.basic_publish.call_args.kwargs
    message = json.loads(arguments["body"])

    assert message["request_id"] == request_id
    assert message["event_type"] == "destination.requested"
    assert message["location"]["latitude"] == 46.5547
    assert message["location"]["longitude"] == 15.6459
    assert arguments["routing_key"] == messaging.REQUEST_ROUTING_KEY
    assert arguments["properties"].correlation_id == request_id


def test_receive_destination_result():
    channel = Mock()
    method = Mock(delivery_tag=1)

    result = sample_result()
    body = json.dumps(result).encode("utf-8")

    messaging.handle_result_message(
        channel, method, None, body
    )

    assert messaging.get_destination_result(
        result["request_id"]
    ) == result

    channel.basic_ack.assert_called_once_with(
        delivery_tag=1
    )

    channel.basic_nack.assert_not_called()


def test_reject_invalid_result():
    channel = Mock()
    method = Mock(delivery_tag=1)

    messaging.handle_result_message(
        channel, method, None, b"invalid json"
    )

    channel.basic_nack.assert_called_once_with(
        delivery_tag=1,
        requeue=False,
    )

    channel.basic_ack.assert_not_called()


def test_store_and_retrieve_result():
    result = sample_result()

    messaging.store_destination_result(result)

    assert messaging.get_destination_result(
        result["request_id"]
    ) == result


def test_unknown_request_id():
    assert messaging.get_destination_result(
        "unknown-request"
    ) is None


@patch("app.destination_messaging.monotonic")
def test_expired_result(mock_time):
    mock_time.return_value = 100

    result = sample_result()
    messaging.store_destination_result(result)

    mock_time.return_value = 100 + messaging.RESULT_TTL + 1

    assert messaging.get_destination_result(
        result["request_id"]
    ) is None

    assert result["request_id"] not in (
        messaging.destination_results
    )


@patch("app.api.destinations.publish_destination_request")
def test_accept_destination_request(mock_publish, client):
    mock_publish.return_value = "test-request-001"

    response = client.post(
        "/api/destinations",
        json=sample_request(),
    )

    assert response.status_code == 202

    assert response.json() == {
        "request_id": "test-request-001",
        "status": "accepted",
    }

    mock_publish.assert_called_once_with(
        **sample_request()
    )


@patch("app.api.destinations.publish_destination_request")
def test_invalid_coordinates(mock_publish, client):
    request = sample_request()
    request["latitude"] = 100

    response = client.post(
        "/api/destinations",
        json=request,
    )

    assert response.status_code == 422

    mock_publish.assert_not_called()


@patch("app.api.destinations.publish_destination_request")
def test_rabbitmq_unavailable(mock_publish, client):
    mock_publish.side_effect = (
        pika.exceptions.AMQPConnectionError()
    )

    response = client.post(
        "/api/destinations",
        json=sample_request(),
    )

    assert response.status_code == 503


def test_stream_available_result(client):
    result = sample_result()

    messaging.store_destination_result(result)

    response = client.get(
        f"/api/destinations/{result['request_id']}/stream"
    )

    assert response.status_code == 200
    assert "text/event-stream" in response.headers["content-type"]

    data = json.loads(
        response.text.removeprefix("data: ").strip()
    )

    assert data == result


@patch("app.api.destinations.get_destination_result")
def test_stream_waits_for_result(mock_get, client):
    result = sample_result()

    mock_get.side_effect = [
        None,
        None,
        result,
    ]

    response = client.get(
        f"/api/destinations/{result['request_id']}/stream"
    )

    assert response.status_code == 200

    data = json.loads(
        response.text.removeprefix("data: ").strip()
    )

    assert data == result
    assert mock_get.call_count == 3


@patch("app.api.destinations.RESULT_TIMEOUT", 0)
def test_stream_timeout(client):
    response = client.get(
        "/api/destinations/unknown-request/stream"
    )

    assert response.status_code == 200

    data = json.loads(
        response.text.removeprefix("data: ").strip()
    )

    assert data["status"] == "timeout"
    assert data["request_id"] == "unknown-request"