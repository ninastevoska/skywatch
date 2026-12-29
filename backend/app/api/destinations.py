"""API endpoints for asynchronous destination analysis."""

from uuid import UUID

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import StreamingResponse

from app.clients.location_finder import (
    LocationFinderClient,
    LocationFinderError,
)
from app.schemas.tourism import (
    DestinationRequest,
    DestinationAcceptedResponse,
    DestinationResult,
)


router = APIRouter(
    prefix="/destinations",
    tags=["Destination Analysis"],
)

location_client = LocationFinderClient()


@router.post(
    "",
    response_model=DestinationAcceptedResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def request_destination(
    data: DestinationRequest,
) -> DestinationAcceptedResponse:
    """Request asynchronous destination analysis."""

    try:
        return await location_client.request_destination(data)

    except LocationFinderError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail=str(exc),
        ) from exc


@router.get(
    "/{request_id}/stream",
    response_class=StreamingResponse,
)
async def stream_destination_result(
    request_id: UUID,
) -> StreamingResponse:
    """Deliver the destination analysis result through SSE."""

    async def generate_events():
        try:
            result = await location_client.get_destination_result(
                request_id
            )

        except LocationFinderError as exc:
            result = DestinationResult(
                request_id=request_id,
                status="timeout" if exc.status_code == 504 else "error",
                message=str(exc),
            )

        payload = result.model_dump_json()

        yield f"data: {payload}\n\n"

    return StreamingResponse(
        generate_events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache"},
    )