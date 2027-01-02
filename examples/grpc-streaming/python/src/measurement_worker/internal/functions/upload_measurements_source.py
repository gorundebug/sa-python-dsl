"""User-owned function implementation. The generator never overwrites this file."""

from dataclasses import dataclass

import measurement_api.generated.proto.measurementapi.upload.upload_pb2 as _grpc_contract
from measurement_worker.models.measurement import Measurement
from .measurement_helpers import MeasurementState, measurement_key, validate_measurement

from pyservicelib_gorundebug.runtime.config.endpoint_types import GrpcEndpointConfig
from pyservicelib_gorundebug.runtime.context.context import Context
from pyservicelib_gorundebug.runtime.environment import ServiceEnvironment
from pyservicelib_gorundebug.datasource.grpc.grpcds import ResultContext, Sender
from pyservicelib_gorundebug.runtime.common import StreamContext
class UploadMeasurementsSource:
    """Sum uploaded readings and return one aggregate."""

    async def begin_request(
        self,
        sc: StreamContext[Measurement, Measurement, Exception],
    ) -> MeasurementState:
        del sc
        return MeasurementState()

    async def consume_message(
        self,
        sc: StreamContext[Measurement, Measurement, Exception],
        handler_state: MeasurementState,
        request: _grpc_contract.UploadRequest,
        result_ctx: ResultContext[
            MeasurementState, Measurement, _grpc_contract.UploadResponse, Measurement, Exception
        ],
        sender: Sender[_grpc_contract.UploadResponse],
    ) -> None:
        value = Measurement(request.id, request.count, request.index, request.value)
        validate_measurement(value)

        async def respond(_sc, state, result, response_sender):
            state.received += 1
            state.aggregate = Measurement(result.id, state.received, 0, state.aggregate.value + result.value)
            if state.received < result.count:
                return True
            result = state.aggregate
            await response_sender.send(_grpc_contract.UploadResponse(
                id=result.id, count=result.count, index=result.index, value=result.value,
            ))
            if state.received == result.count:
                result_ctx.done()
            return True

        result_ctx.set_result_callback(measurement_key(value), respond)
        await sc.collect(value)

    def get_message_id(
        self,
        sc: StreamContext[Measurement, Measurement, Exception],
        handler_state: MeasurementState,
        value: Measurement,
    ) -> str:
        return measurement_key(value)

    def eof(
        self,
        sc: StreamContext[Measurement, Measurement, Exception],
        handler_state: MeasurementState,
    ) -> None:
        del sc, handler_state

    async def end_request(
        self,
        sc: StreamContext[Measurement, Measurement, Exception],
        err: Exception | None,
        handler_state: MeasurementState,
    ) -> None:
        del sc, handler_state
        if err is not None:
            raise err


@dataclass
class UploadMeasurementsSourceDependencies:
    """Application-owned dependencies, populated by the registered maker.

    Declared fields are supplied only by application wiring: the generated
    default injects nothing and refuses to build this function instead.
    """


async def make_upload_measurements_source(
    ctx: Context,
    config: GrpcEndpointConfig,
    environment: ServiceEnvironment,
    dependencies: UploadMeasurementsSourceDependencies | None,
) -> UploadMeasurementsSource:
    """Construct UploadMeasurementsSource asynchronously while the graph is initialized."""
    del ctx, config, environment, dependencies
    return UploadMeasurementsSource()
