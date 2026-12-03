"""Consume destination requests and publish tourism results."""

import json
import logging
import os
from pathlib import Path

import pika
import requests
from dotenv import load_dotenv

from src.municipality_resolver import MunicipalityResolver


ENV_PATH = (
    Path(__file__).resolve().parent.parent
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

ASTRO_DESTINATION_URL = os.getenv(
    "ASTRO_DESTINATION_URL",
    "http://localhost:8000"
).rstrip("/")

logger = logging.getLogger(__name__)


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


def process_destination_request(message, resolver):
    """Resolve the municipality and retrieve tourism data."""

    result = {
        "request_id": message["request_id"],
        "event_type": "destination.completed",
    }

    location = message["location"]

    municipality = resolver.resolve(
        location["latitude"],
        location["longitude"],
    )

    if municipality is None:
        return {
            **result,
            "status": "not_supported",
            "message": (
                "Tourism data is only available for Slovenia."
            ),
        }

    try:
        response = requests.get(
            f"{ASTRO_DESTINATION_URL}/api/destination/"
            f"{municipality['code']}",
            timeout=15,
        )

        if response.status_code == 404:
            return {
                **result,
                "status": "no_data",
                "municipality": municipality,
                "message": "No tourism data available.",
            }

        response.raise_for_status()

        data = response.json()

        return {
            **result,
            "status": "success",
            "municipality": data["municipality"],
            "tourism_data": data["tourism_data"],
        }

    except requests.RequestException:
        logger.exception("Failed to retrieve tourism data.")

        return {
            **result,
            "status": "error",
            "municipality": municipality,
            "message": "Failed to retrieve tourism data.",
        }


def publish_result(channel, result):
    """Publish a destination analysis result."""

    channel.basic_publish(
        exchange=EXCHANGE,
        routing_key=RESULT_ROUTING_KEY,
        body=json.dumps(result).encode("utf-8"),
        properties=pika.BasicProperties(
            content_type="application/json",
            delivery_mode=2,
            correlation_id=result["request_id"],
        ),
        mandatory=True,
    )


def handle_message(channel, method, properties, body, resolver):
    """Process an incoming RabbitMQ message."""

    try:
        message = json.loads(body.decode("utf-8"))
        result = process_destination_request(message, resolver)

    except (ValueError, KeyError, TypeError):
        logger.exception("Invalid destination request.")

        channel.basic_nack(
            delivery_tag=method.delivery_tag,
            requeue=False,
        )
        return

    try:
        publish_result(channel, result)

    except Exception:
        logger.exception("Failed to publish destination result.")

        channel.basic_nack(
            delivery_tag=method.delivery_tag,
            requeue=not method.redelivered,
        )
        return

    channel.basic_ack(
        delivery_tag=method.delivery_tag,
    )

    logger.info(
        "Request %s processed: %s",
        result["request_id"],
        result["status"],
    )


def main():
    """Start the destination worker."""

    resolver = MunicipalityResolver()

    connection = create_connection()

    try:
        channel = connection.channel()

        declare_topology(channel)

        channel.confirm_delivery()

        channel.basic_qos(prefetch_count=1)

        channel.basic_consume(
            queue=REQUEST_QUEUE,
            on_message_callback=lambda ch, method, props, body:
                handle_message(
                    ch, method, props, body, resolver
                ),
            auto_ack=False,
        )

        logger.info("Destination worker is running.")

        channel.start_consuming()

    except KeyboardInterrupt:
        logger.info("Stopping destination worker.")

    finally:
        if connection.is_open:
            connection.close()


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )

    main()