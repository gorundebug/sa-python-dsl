"""User-owned function implementation. The generator never overwrites this file."""

from dataclasses import dataclass

import measurement_api.generated.proto.measurementapi.exchange.exchange_pb2 as _grpc_contract
from measurement_worker.models.measurement import Measurement
from .measurement_helpers import MeasurementState, measurement_key, validate_measurement

from pyservicelib_gorundebug.runtime.config.endpoint_types import GrpcEndpointConfig
from pyservicelib_gorundebug.runtime.context.context import Context
from pyservicelib_gorundebug.runtime.environment import ServiceEnvironment
from pyservicelib_gorundebug.datasink.grpc.grpcds import ResultContext, Sender
from pyservicelib_gorundebug.runtime.common import SinkStreamContext
class ExchangeMeasurementsSink:
    """Return the processed reading corresponding to each received reading."""

    async def begin_request(
        self,
        sc: SinkStreamContext[Measurement, Measurement, Exception],
    ) -> MeasurementState:
        del sc
        return MeasurementState()

    async def consume_message(
        self,
        sc: SinkStreamContext[Measurement, Measurement, Exception],
        handler_state: MeasurementState,
        value: Measurement,
        sender: Sender[_grpc_contract.ExchangeRequest],
        result_ctx: ResultContext,
    ) -> None:
        validate_measurement(value)
        for index in range(1, value.count + 1):
            await sender.send(_grpc_contract.ExchangeRequest(id=value.id, count=value.count, index=index, value=index))

        result_ctx.done()

    async def handle_response(
        self,
        sc: SinkStreamContext[Measurement, Measurement, Exception],
        handler_state: MeasurementState,
        response: _grpc_contract.ExchangeResponse,
    ) -> None:
        handler_state.received += 1
        handler_state.aggregate = Measurement(response.id, handler_state.aggregate.count + 1, 0, handler_state.aggregate.value + response.value)

    async def end_request(
        self,
        sc: SinkStreamContext[Measurement, Measurement, Exception],
        err: Exception | None,
        handler_state: MeasurementState,
    ) -> None:
        if err is None:
            await sc.collect(handler_state.aggregate)


@dataclass
class ExchangeMeasurementsSinkDependencies:
    """Application-owned dependencies, populated by the registered maker.

    Declared fields are supplied only by application wiring: the generated
    default injects nothing and refuses to build this function instead.
    """


async def make_exchange_measurements_sink(
    ctx: Context,
    config: GrpcEndpointConfig,
    environment: ServiceEnvironment,
    dependencies: ExchangeMeasurementsSinkDependencies | None,
) -> ExchangeMeasurementsSink:
    """Construct ExchangeMeasurementsSink asynchronously while the graph is initialized."""
    del ctx, config, environment, dependencies
    return ExchangeMeasurementsSink()
