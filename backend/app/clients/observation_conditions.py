"""gRPC client for the Observation Conditions service."""

from collections.abc import AsyncIterator

import grpc

from app.config import get_settings
from proto import observation_conditions_pb2 as pb2
from proto import observation_conditions_pb2_grpc as pb2_grpc


class ObservationConditionsClient:
    """Communicate with the Observation Conditions gRPC server."""

    def __init__(self):
        settings = get_settings()

        self.address = settings.observation_grpc_address
        self.timeout = settings.observation_grpc_timeout_seconds

    def _channel(self):
        return grpc.aio.insecure_channel(self.address)

    async def get_weather_forecast(
        self,
        request: pb2.WeatherForecastRequest,
    ) -> pb2.WeatherForecastResponse:

        async with self._channel() as channel:
            stub = pb2_grpc.ObservationConditionsServiceStub(channel)

            return await stub.GetWeatherForecast(
                request,
                timeout=self.timeout,
            )

    async def evaluate_conditions(
        self,
        request: pb2.ConditionsRequest,
    ) -> pb2.ConditionsResponse:

        async with self._channel() as channel:
            stub = pb2_grpc.ObservationConditionsServiceStub(channel)

            return await stub.EvaluateConditions(
                request,
                timeout=self.timeout,
            )

    async def find_best_observation_windows(
        self,
        request: pb2.ObservationWindowsRequest,
    ) -> pb2.ObservationWindowsResponse:

        async with self._channel() as channel:
            stub = pb2_grpc.ObservationConditionsServiceStub(channel)

            return await stub.FindBestObservationWindows(
                request,
                timeout=self.timeout,
            )

    async def stream_location_comparison(
        self,
        request: pb2.LocationComparisonRequest,
    ) -> AsyncIterator[pb2.LocationComparisonResult]:

        async with self._channel() as channel:
            stub = pb2_grpc.ObservationConditionsServiceStub(channel)

            async for result in stub.StreamLocationComparison(
                request,
                timeout=self.timeout,
            ):
                yield result