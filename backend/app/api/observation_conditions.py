"""API endpoints for weather and observation conditions."""

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

import grpc
from google.protobuf.json_format import MessageToDict
from pydantic import ValidationError

from app.schemas.observation_conditions import (
    ComparisonInput,
    LocationComparisonResponse,
)

from app.clients.observation_conditions import (
    ObservationConditionsClient,
)
from app.schemas.observation_conditions import (
    LocationData,
    ForecastInput,
    ConditionsInput,
    WeatherForecastResponse,
    ConditionsResponse,
    ObservationWindowsResponse,
)
from app.weather_time import floor_to_utc_hour
from proto import observation_conditions_pb2 as pb2


router = APIRouter(
    prefix="/observation-conditions",
    tags=["Observation Conditions"],
)

grpc_client = ObservationConditionsClient()


def to_proto_location(location: LocationData) -> pb2.Location:
    """Convert a Pydantic location into a Protobuf message."""

    return pb2.Location(
        name=location.name,
        latitude=location.latitude,
        longitude=location.longitude,
    )


def validate_response(message, schema):
    """Convert and validate a Protobuf response."""

    data = MessageToDict(
        message,
        preserving_proto_field_name=True,
        always_print_fields_with_no_presence=True,
    )

    try:
        return schema.model_validate(data)
    except ValidationError as exc:
        raise HTTPException(
            status_code=502,
            detail="Invalid response from the observation service.",
        ) from exc


def raise_grpc_error(error: grpc.aio.AioRpcError):
    """Translate gRPC errors into HTTP errors."""

    errors = {
        grpc.StatusCode.INVALID_ARGUMENT: (
            400,
            "Invalid location or forecast time interval.",
        ),
        grpc.StatusCode.NOT_FOUND: (
            404,
            "No weather data available for the selected period.",
        ),
        grpc.StatusCode.UNAVAILABLE: (
            503,
            "Observation conditions service is unavailable.",
        ),
        grpc.StatusCode.DEADLINE_EXCEEDED: (
            504,
            "Observation conditions request timed out.",
        ),
    }

    status_code, detail = errors.get(
        error.code(),
        (502, "Observation conditions request failed."),
    )

    raise HTTPException(
        status_code=status_code,
        detail=detail,
    ) from error


@router.post(
    "/forecast",
    response_model=WeatherForecastResponse,
)
async def get_weather_forecast(
    data: ForecastInput,
) -> WeatherForecastResponse:
    """Retrieve hourly weather forecasts."""

    request = pb2.WeatherForecastRequest(
        location=to_proto_location(data.location),
        start_time=data.time_range.start_time.isoformat(),
        end_time=data.time_range.end_time.isoformat(),
    )

    try:
        result = await grpc_client.get_weather_forecast(request)
    except grpc.aio.AioRpcError as exc:
        raise_grpc_error(exc)

    return validate_response(result, WeatherForecastResponse)


@router.post(
    "/evaluate",
    response_model=ConditionsResponse,
)
async def evaluate_conditions(
    data: ConditionsInput,
) -> ConditionsResponse:
    """Evaluate weather suitability using the selected UTC forecast hour."""

    request = pb2.ConditionsRequest(
        location=to_proto_location(data.location),
        time=floor_to_utc_hour(data.time).isoformat(),
    )

    try:
        result = await grpc_client.evaluate_conditions(request)
    except grpc.aio.AioRpcError as exc:
        raise_grpc_error(exc)

    return validate_response(result, ConditionsResponse)


@router.post(
    "/windows",
    response_model=ObservationWindowsResponse,
)
async def get_observation_windows(
    data: ForecastInput,
) -> ObservationWindowsResponse:
    """Find suitable weather windows for observation."""

    request = pb2.ObservationWindowsRequest(
        location=to_proto_location(data.location),
        start_time=data.time_range.start_time.isoformat(),
        end_time=data.time_range.end_time.isoformat(),
    )

    try:
        result = await grpc_client.find_best_observation_windows(
            request
        )
    except grpc.aio.AioRpcError as exc:
        raise_grpc_error(exc)

    return validate_response(result, ObservationWindowsResponse)

@router.post("/compare/stream")
async def compare_locations(data: ComparisonInput):
    """Stream weather suitability results for multiple locations."""

    locations = [
        to_proto_location(location)
        for location in data.locations
    ]

    request = pb2.LocationComparisonRequest(
        locations=locations,
        start_time=data.time_range.start_time.isoformat(),
        end_time=data.time_range.end_time.isoformat(),
    )

    async def generate_events():
        try:
            async for result in grpc_client.stream_location_comparison(
                request
            ):
                location = validate_response(
                    result.location,
                    LocationData,
                )

                if result.error:
                    response = LocationComparisonResponse(
                        location=location,
                        error="Unable to evaluate this location.",
                    )
                else:
                    response = LocationComparisonResponse(
                        location=location,
                        score=result.score,
                        rating=result.rating,
                        reasons=list(result.reasons),
                        best_time=result.best_time,
                    )

                payload = response.model_dump_json()

                yield f"event: location\ndata: {payload}\n\n"

            yield "event: complete\ndata: {}\n\n"

        except grpc.aio.AioRpcError:
            yield (
                'event: error\n'
                'data: {"message": "Location comparison failed."}\n\n'
            )

        except (ValidationError, HTTPException):
            yield (
                'event: error\n'
                'data: {"message": "Invalid comparison response."}\n\n'
            )

    return StreamingResponse(
        generate_events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache"},
    )