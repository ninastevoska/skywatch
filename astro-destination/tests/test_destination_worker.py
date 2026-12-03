"""Tests for destination request processing."""

import json
from unittest.mock import Mock, patch

import requests

from destination_worker import (
    process_destination_request,
    handle_message,
    ASTRO_DESTINATION_URL,
)


def sample_message():
    """Create a sample destination request."""

    return {
        "request_id": "test-request-001",
        "event_type": "destination.requested",
        "location": {
            "id": "12345",
            "name": "Maribor viewpoint",
            "latitude": 46.5547,
            "longitude": 15.6459,
        },
    }


def sample_resolver():
    """Create a mock municipality resolver."""

    resolver = Mock()

    resolver.resolve.return_value = {
        "code": "070",
        "name": "Maribor",
    }

    return resolver


@patch("destination_worker.requests.get")
def test_successful_destination_request(mock_get):
    resolver = sample_resolver()

    mock_get.return_value.status_code = 200
    mock_get.return_value.json.return_value = {
        "municipality": {
            "code": "070",
            "name": "Maribor",
        },
        "tourism_data": {
            "year": 2026,
            "monthly_overnights": [],
        },
    }

    result = process_destination_request(
        sample_message(), resolver
    )

    assert result["status"] == "success"
    assert result["request_id"] == "test-request-001"
    assert result["municipality"]["code"] == "070"
    assert result["tourism_data"]["year"] == 2026

    resolver.resolve.assert_called_once_with(
        46.5547, 15.6459
    )

    mock_get.assert_called_once_with(
        f"{ASTRO_DESTINATION_URL}/api/destination/070",
        timeout=15,
    )


@patch("destination_worker.requests.get")
def test_unsupported_location(mock_get):
    resolver = Mock()
    resolver.resolve.return_value = None

    result = process_destination_request(
        sample_message(), resolver
    )

    assert result["status"] == "not_supported"

    mock_get.assert_not_called()


@patch("destination_worker.requests.get")
def test_no_tourism_data(mock_get):
    resolver = sample_resolver()

    mock_get.return_value.status_code = 404

    result = process_destination_request(
        sample_message(), resolver
    )

    assert result["status"] == "no_data"


@patch("destination_worker.requests.get")
def test_api_connection_error(mock_get):
    resolver = sample_resolver()

    mock_get.side_effect = requests.ConnectionError()

    result = process_destination_request(
        sample_message(), resolver
    )

    assert result["status"] == "error"


@patch("destination_worker.publish_result")
def test_acknowledge_successful_message(mock_publish):
    channel = Mock()
    method = Mock(delivery_tag=1)
    resolver = Mock()
    resolver.resolve.return_value = None

    body = json.dumps(sample_message()).encode("utf-8")

    handle_message(
        channel, method, None, body, resolver
    )

    mock_publish.assert_called_once()

    channel.basic_ack.assert_called_once_with(
        delivery_tag=1
    )

    channel.basic_nack.assert_not_called()


def test_reject_invalid_message():
    channel = Mock()
    method = Mock(delivery_tag=1)
    resolver = Mock()

    handle_message(
        channel, method, None, b"invalid json", resolver
    )

    channel.basic_nack.assert_called_once_with(
        delivery_tag=1,
        requeue=False,
    )

    channel.basic_ack.assert_not_called()


@patch("destination_worker.publish_result")
def test_requeue_on_publish_failure(mock_publish):
    channel = Mock()
    method = Mock(delivery_tag=1, redelivered=False)

    resolver = Mock()
    resolver.resolve.return_value = None

    mock_publish.side_effect = RuntimeError(
        "Publishing failed"
    )

    body = json.dumps(sample_message()).encode("utf-8")

    handle_message(
        channel, method, None, body, resolver
    )

    channel.basic_nack.assert_called_once_with(
        delivery_tag=1,
        requeue=True,
    )

    channel.basic_ack.assert_not_called()


@patch("destination_worker.publish_result")
def test_reject_repeated_publish_failure(mock_publish):
    channel = Mock()
    method = Mock(delivery_tag=1, redelivered=True)

    resolver = Mock()
    resolver.resolve.return_value = None

    mock_publish.side_effect = RuntimeError(
        "Publishing failed again"
    )

    body = json.dumps(sample_message()).encode("utf-8")

    handle_message(
        channel, method, None, body, resolver
    )

    channel.basic_nack.assert_called_once_with(
        delivery_tag=1,
        requeue=False,
    )

    channel.basic_ack.assert_not_called()