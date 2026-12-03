"""API endpoints for asynchronous destination analysis."""

import asyncio
import json
from time import monotonic

import pika

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.destination_messaging import (
    publish_destination_request,
    get_destination_result,
)


router = APIRouter(
    prefix="/api/destinations",
    tags=["Destinations"],
)

RESULT_TIMEOUT = 60


class DestinationRequest(BaseModel):
    """Location selected for destination analysis."""

    location_id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


@router.post("", status_code=202)
def request_destination(request: DestinationRequest):
    """Publish a destination analysis request."""

    try:
        request_id = publish_destination_request(
            location_id=request.location_id,
            name=request.name,
            latitude=request.latitude,
            longitude=request.longitude,
        )

    except pika.exceptions.AMQPError as exc:
        raise HTTPException(
            status_code=503,
            detail="Destination analysis is temporarily unavailable.",
        ) from exc

    return {
        "request_id": request_id,
        "status": "accepted",
    }


@router.get("/{request_id}/stream")
async def stream_destination_result(
    request_id: str,
    request: Request,
):
    """Stream the destination result to the client."""

    async def event_generator():
        start_time = monotonic()

        while monotonic() - start_time < RESULT_TIMEOUT:

            if await request.is_disconnected():
                return

            result = get_destination_result(request_id)

            if result is not None:
                yield f"data: {json.dumps(result)}\n\n"
                return

            await asyncio.sleep(0.5)

        timeout_result = {
            "request_id": request_id,
            "status": "timeout",
            "message": "Destination analysis timed out.",
        }

        yield f"data: {json.dumps(timeout_result)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
        },
    )