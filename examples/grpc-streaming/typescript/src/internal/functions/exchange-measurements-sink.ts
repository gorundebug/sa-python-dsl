/** User-owned endpoint implementation. The generator preserves this file. */
import type { GrpcEndpointConfig } from "@gorundebug/tsservicelib/runtime/config/workflow";

import type {
  MessageContext,
  ServiceEnvironment,
  SinkStreamContext,
} from "@gorundebug/tsservicelib/runtime/graph";
import type {
  EndpointHandler as GrpcSinkEndpointHandler,
  ResultContext as GrpcSinkResultContext,
  Sender as GrpcRequestSender,
} from "@gorundebug/tsservicelib/datasink/grpc";

import type { Measurement } from "#internal/types/index.generated.js";
import { create } from "@bufbuild/protobuf";
import { MeasurementState, measurementKey, validateMeasurement } from "./measurement-helpers.js";
import { MeasurementApiExchangeMessages } from "@gorundebug/measurement-api";

export type ExchangeMeasurementsSinkHandlerState = MeasurementState;

/** Return the processed reading corresponding to each received reading. */
export class ExchangeMeasurementsSink implements GrpcSinkEndpointHandler<ExchangeMeasurementsSinkHandlerState, MeasurementApiExchangeMessages.ExchangeRequest, MeasurementApiExchangeMessages.ExchangeResponse, Measurement, Measurement, Error> {
  public beginRequest(context: MessageContext, _stream: SinkStreamContext<Measurement, Measurement, Error>): { readonly context: MessageContext; readonly state: ExchangeMeasurementsSinkHandlerState } {
    return { context, state: new MeasurementState() };
  }

  public async consumeMessage(_context: MessageContext, _stream: SinkStreamContext<Measurement, Measurement, Error>, _state: ExchangeMeasurementsSinkHandlerState, _value: Readonly<Measurement>, _sender: GrpcRequestSender<MeasurementApiExchangeMessages.ExchangeRequest>, _result: GrpcSinkResultContext): Promise<void> {
    validateMeasurement(_value);
    for (let index = 1; index <= _value.count; index += 1) {
      await _sender.send(_context, create(MeasurementApiExchangeMessages.ExchangeRequestSchema, { id: _value.id, count: _value.count, index, value: index }));
    }
    _result.done();
  }

  public handleResponse(_context: MessageContext, _stream: SinkStreamContext<Measurement, Measurement, Error>, _state: ExchangeMeasurementsSinkHandlerState, _response: Readonly<MeasurementApiExchangeMessages.ExchangeResponse>): void {
    _state.aggregate = { id: _response.id, count: _state.aggregate.count + 1, index: 0, value: _state.aggregate.value + _response.value };
  }

  public endRequest(_context: MessageContext, _stream: SinkStreamContext<Measurement, Measurement, Error>, _error: Error | undefined, _state: ExchangeMeasurementsSinkHandlerState): void | Promise<void> {
    if (_error === undefined) return _stream.collect(_context, _state.aggregate);
  }
}

/** Construct ExchangeMeasurementsSink asynchronously while the service graph is initialized. */
export class ExchangeMeasurementsSinkDependencies {}

export function makeExchangeMeasurementsSink(
  _context: MessageContext,
  _config: GrpcEndpointConfig,
  _environment: ServiceEnvironment,
  _dependencies: ExchangeMeasurementsSinkDependencies | undefined,
): Promise<ExchangeMeasurementsSink> {
  return new Promise((resolve) => {
    resolve(new ExchangeMeasurementsSink());
  });
}

