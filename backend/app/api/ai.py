"""API endpoints for AI-assisted astronomical observations."""

import logging
from uuid import UUID

import grpc
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Response,
)
from google.protobuf.json_format import MessageToDict
from pydantic import ValidationError
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.database import get_db
from app.dependencies import (
    get_current_user,
    require_trusted_origin,
)
from app.models import AstronomicalEvent

from app.clients.llm import (
    LLMClient,
    LLMServiceError,
)
from app.clients.observation_conditions import (
    ObservationConditionsClient,
)

from app.schemas.astronomical_events import EventResponse
from app.schemas.observation_conditions import ConditionsResponse

from app.schemas.ai import (
    EventFactsInput,
    EquipmentRecommendationInput,
    ObservationGuideInput,
    EventFactsResponse,
    EquipmentRecommendationResponse,
    ObservationGuideResponse,
)
from app.weather_time import floor_to_utc_hour

from proto import observation_conditions_pb2 as pb2


logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/ai",
    tags=["AI Recommendations"],
    dependencies=[
        Depends(require_trusted_origin),
        Depends(get_current_user),
    ],
)


llm_client = LLMClient()
grpc_client = ObservationConditionsClient()


def get_event_data(
    db: Session,
    event_id: UUID,
) -> EventResponse:
    """Retrieve astronomical event data from PostgreSQL."""

    event = db.get(AstronomicalEvent, event_id)

    if event is None:
        raise HTTPException(
            status_code=404,
            detail="Astronomical event not found.",
        )

    return EventResponse.model_validate(event)


async def get_weather_assessment(
    data: ObservationGuideInput,
) -> ConditionsResponse | None:
    """Retrieve an optional weather assessment via gRPC."""

    request = pb2.ConditionsRequest(
        location=pb2.Location(
            name=data.location.name,
            latitude=data.location.latitude,
            longitude=data.location.longitude,
        ),
        time=floor_to_utc_hour(
            data.time_range.start_time
        ).isoformat(),
    )

    try:
        result = await grpc_client.evaluate_conditions(
            request
        )

        weather_data = MessageToDict(
            result,
            preserving_proto_field_name=True,
            always_print_fields_with_no_presence=True,
        )

        return ConditionsResponse.model_validate(
            weather_data
        )

    except grpc.aio.AioRpcError as exc:
        logger.warning(
            "Weather assessment unavailable: %s",
            exc.code().name,
        )

        return None

    except ValidationError:
        logger.warning(
            "Invalid response from the observation service."
        )

        return None


@router.post(
    "/facts",
    response_model=EventFactsResponse,
)
async def generate_event_facts(
    data: EventFactsInput,
    response: Response,
    db: Session = Depends(get_db),
) -> EventFactsResponse:
    """Generate an explanation of an astronomical event."""

    response.headers["Cache-Control"] = "no-store"

    event = await run_in_threadpool(
        get_event_data,
        db,
        data.event_id,
    )

    try:
        return await llm_client.generate_facts(
            event,
            data,
        )

    except LLMServiceError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail=str(exc),
        ) from exc


@router.post(
    "/equipment",
    response_model=EquipmentRecommendationResponse,
)
async def recommend_equipment(
    data: EquipmentRecommendationInput,
    response: Response,
    db: Session = Depends(get_db),
) -> EquipmentRecommendationResponse:
    """Generate personalized equipment recommendations."""

    response.headers["Cache-Control"] = "no-store"

    event = await run_in_threadpool(
        get_event_data,
        db,
        data.event_id,
    )

    try:
        return await llm_client.recommend_equipment(
            event,
            data,
        )

    except LLMServiceError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail=str(exc),
        ) from exc


@router.post(
    "/guide",
    response_model=ObservationGuideResponse,
)
async def generate_observation_guide(
    data: ObservationGuideInput,
    response: Response,
    db: Session = Depends(get_db),
) -> ObservationGuideResponse:
    """Generate a contextual astronomical observation guide."""

    response.headers["Cache-Control"] = "no-store"

    event = await run_in_threadpool(
        get_event_data,
        db,
        data.event_id,
    )

    weather = await get_weather_assessment(data)

    try:
        return await llm_client.generate_guide(
            event=event,
            data=data,
            weather=weather,
        )

    except LLMServiceError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail=str(exc),
        ) from exc