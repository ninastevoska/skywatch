"""RabbitMQ communication for destination analysis."""

import json
import os
from pathlib import Path
from uuid import uuid4

import pika
from dotenv import load_dotenv

import logging
from threading import Event, Lock
from time import monotonic



ENV_PATH = (
    Path(__file__).resolve().parents[3]
    / "destination-integration"
    / ".env"
)

load_dotenv(ENV_PATH)

RABBITMQ_HOST = os.getenv("RABBITMQ_HOST", "localhost")
RABBITMQ_PORT = int(os.getenv("RABBITMQ_PORT", "5672"))
RABBITMQ_USER = os.getenv("RABBITMQ_USER")
RABBITMQ_PASSWORD = os.getenv("RABBITMQ_PASSWORD")

EXCHANGE = os.getenv("RABBITMQ_EXCHANGE", "skywatch.events")

REQUEST_QUEUE = os.getenv(
    "RABBITMQ_REQUEST_QUEUE", "destination.requests"
)
REQUEST_ROUTING_KEY = os.getenv(
    "RABBITMQ_REQUEST_ROUTING_KEY", "destination.requested"
)

RESULT_QUEUE = os.getenv(
    "RABBITMQ_RESULT_QUEUE", "destination.results"
)
RESULT_ROUTING_KEY = os.getenv(
    "RABBITMQ_RESULT_ROUTING_KEY", "destination.completed"
)

logger = logging.getLogger(__name__)

RESULT_TTL = 300

destination_results = {}
results_lock = Lock()

def create_connection():
    """Create a connection to RabbitMQ."""

    credentials = pika.PlainCredentials(
        RABBITMQ_USER,
        RABBITMQ_PASSWORD,
    )

    parameters = pika.ConnectionParameters(
        host=RABBITMQ_HOST,
        port=RABBITMQ_PORT,
        credentials=credentials,
        blocked_connection_timeout=10,
        socket_timeout=5,
    )

    return pika.BlockingConnection(parameters)


def declare_topology(channel):
    """Declare the exchange, queues and bindings."""

    channel.exchange_declare(
        exchange=EXCHANGE,
        exchange_type="topic",
        durable=True,
    )

    channel.queue_declare(
        queue=REQUEST_QUEUE,
        durable=True,
    )

    channel.queue_bind(
        exchange=EXCHANGE,
        queue=REQUEST_QUEUE,
        routing_key=REQUEST_ROUTING_KEY,
    )

    channel.queue_declare(
        queue=RESULT_QUEUE,
        durable=True,
    )

    channel.queue_bind(
        exchange=EXCHANGE,
        queue=RESULT_QUEUE,
        routing_key=RESULT_ROUTING_KEY,
    )


def publish_destination_request(
    location_id: str,
    name: str,
    latitude: float,
    longitude: float,
) -> str:
    """Publish a destination analysis request."""

    request_id = str(uuid4())

    message = {
        "request_id": request_id,
        "event_type": "destination.requested",
        "location": {
            "id": location_id,
            "name": name,
            "latitude": latitude,
            "longitude": longitude,
        },
    }

    connection = create_connection()

    try:
        channel = connection.channel()

        declare_topology(channel)

        channel.confirm_delivery()

        channel.basic_publish(
            exchange=EXCHANGE,
            routing_key=REQUEST_ROUTING_KEY,
            body=json.dumps(message).encode("utf-8"),
            properties=pika.BasicProperties(
                content_type="application/json",
                delivery_mode=2,
                correlation_id=request_id,
            ),
            mandatory=True,
        )

        return request_id

    finally:
        if connection.is_open:
            connection.close()


def remove_expired_results():
    """Remove expired destination results."""

    now = monotonic()

    expired_ids = [
        request_id
        for request_id, entry in destination_results.items()
        if now - entry["created_at"] >= RESULT_TTL
    ]

    for request_id in expired_ids:
        del destination_results[request_id]


def store_destination_result(result):
    """Temporarily store a destination analysis result."""

    with results_lock:
        remove_expired_results()

        destination_results[result["request_id"]] = {
            "data": result,
            "created_at": monotonic(),
        }


def get_destination_result(request_id):
    """Retrieve a destination analysis result."""

    with results_lock:
        remove_expired_results()

        entry = destination_results.get(request_id)

        if entry is None:
            return None

        return entry["data"]

def handle_result_message(channel, method, properties, body):
    """Process a destination result received from RabbitMQ."""

    try:
        result = json.loads(body.decode("utf-8"))

        if not isinstance(result, dict):
            raise ValueError("Invalid result format.")

        if result.get("event_type") != "destination.completed":
            raise ValueError("Invalid event type.")

        request_id = result.get("request_id")

        if not isinstance(request_id, str) or not request_id:
            raise ValueError("Missing or invalid request ID.")

        if result.get("status") not in (
            "success",
            "not_supported",
            "no_data",
            "error",
        ):
            raise ValueError("Invalid result status.")

        store_destination_result(result)

    except (ValueError, KeyError, TypeError):
        logger.exception("Invalid destination result.")

        channel.basic_nack(
            delivery_tag=method.delivery_tag,
            requeue=False,
        )
        return

    channel.basic_ack(
        delivery_tag=method.delivery_tag,
    )

    logger.info(
        "Destination result received: %s (%s)",
        request_id,
        result["status"],
    )


def consume_destination_results(stop_event: Event):
    """Listen for destination results until shutdown is requested."""

    connection = create_connection()

    try:
        channel = connection.channel()

        declare_topology(channel)

        channel.basic_qos(prefetch_count=1)

        channel.basic_consume(
            queue=RESULT_QUEUE,
            on_message_callback=handle_result_message,
            auto_ack=False,
        )

        logger.info("Destination result consumer is running.")

        while not stop_event.is_set():
            connection.process_data_events(time_limit=1)

    finally:
        if connection.is_open:
            connection.close()

        logger.info("Destination result consumer stopped.")