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
import { MeasurementApiDownloadMessages } from "@gorundebug/measurement-api";

export type DownloadMeasurementsSinkHandlerState = MeasurementState;

/** Return one reading for each requested sequence position. */
export class DownloadMeasurementsSink implements GrpcSinkEndpointHandler<DownloadMeasurementsSinkHandlerState, MeasurementApiDownloadMessages.DownloadRequest, MeasurementApiDownloadMessages.DownloadResponse, Measurement, Measurement, Error> {
  public beginRequest(context: MessageContext, _stream: SinkStreamContext<Measurement, Measurement, Error>): { readonly context: MessageContext; readonly state: DownloadMeasurementsSinkHandlerState } {
    return { context, state: new MeasurementState() };
  }

  public async consumeMessage(_context: MessageContext, _stream: SinkStreamContext<Measurement, Measurement, Error>, _state: DownloadMeasurementsSinkHandlerState, _value: Readonly<Measurement>, _sender: GrpcRequestSender<MeasurementApiDownloadMessages.DownloadRequest>, _result: GrpcSinkResultContext): Promise<void> {
    validateMeasurement(_value);
    await _sender.send(_context, create(MeasurementApiDownloadMessages.DownloadRequestSchema, { id: _value.id, count: _value.count }));
    _result.done();
  }

  public handleResponse(_context: MessageContext, _stream: SinkStreamContext<Measurement, Measurement, Error>, _state: DownloadMeasurementsSinkHandlerState, _response: Readonly<MeasurementApiDownloadMessages.DownloadResponse>): void {
    _state.aggregate = { id: _response.id, count: _state.aggregate.count + 1, index: 0, value: _state.aggregate.value + _response.value };
  }

  public endRequest(_context: MessageContext, _stream: SinkStreamContext<Measurement, Measurement, Error>, _error: Error | undefined, _state: DownloadMeasurementsSinkHandlerState): void | Promise<void> {
    if (_error === undefined) return _stream.collect(_context, _state.aggregate);
  }
}

/** Construct DownloadMeasurementsSink asynchronously while the service graph is initialized. */
export class DownloadMeasurementsSinkDependencies {}

export function makeDownloadMeasurementsSink(
  _context: MessageContext,
  _config: GrpcEndpointConfig,
  _environment: ServiceEnvironment,
  _dependencies: DownloadMeasurementsSinkDependencies | undefined,
): Promise<DownloadMeasurementsSink> {
  return new Promise((resolve) => {
    resolve(new DownloadMeasurementsSink());
  });
}

