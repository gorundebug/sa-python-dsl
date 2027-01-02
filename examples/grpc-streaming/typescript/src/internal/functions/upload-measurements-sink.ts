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
import { MeasurementApiUploadMessages } from "@gorundebug/measurement-api";

export type UploadMeasurementsSinkHandlerState = MeasurementState;

/** Sum uploaded readings and return one aggregate. */
export class UploadMeasurementsSink implements GrpcSinkEndpointHandler<UploadMeasurementsSinkHandlerState, MeasurementApiUploadMessages.UploadRequest, MeasurementApiUploadMessages.UploadResponse, Measurement, Measurement, Error> {
  public beginRequest(context: MessageContext, _stream: SinkStreamContext<Measurement, Measurement, Error>): { readonly context: MessageContext; readonly state: UploadMeasurementsSinkHandlerState } {
    return { context, state: new MeasurementState() };
  }

  public async consumeMessage(_context: MessageContext, _stream: SinkStreamContext<Measurement, Measurement, Error>, _state: UploadMeasurementsSinkHandlerState, _value: Readonly<Measurement>, _sender: GrpcRequestSender<MeasurementApiUploadMessages.UploadRequest>, _result: GrpcSinkResultContext): Promise<void> {
    validateMeasurement(_value);
    for (let index = 1; index <= _value.count; index += 1) {
      await _sender.send(_context, create(MeasurementApiUploadMessages.UploadRequestSchema, { id: _value.id, count: _value.count, index, value: index }));
    }
    _result.done();
  }

  public handleResponse(_context: MessageContext, _stream: SinkStreamContext<Measurement, Measurement, Error>, _state: UploadMeasurementsSinkHandlerState, _response: Readonly<MeasurementApiUploadMessages.UploadResponse>): void {
    _state.aggregate = { id: _response.id, count: _state.aggregate.count + _response.count, index: 0, value: _state.aggregate.value + _response.value };
  }

  public endRequest(_context: MessageContext, _stream: SinkStreamContext<Measurement, Measurement, Error>, _error: Error | undefined, _state: UploadMeasurementsSinkHandlerState): void | Promise<void> {
    if (_error === undefined) return _stream.collect(_context, _state.aggregate);
  }
}

/** Construct UploadMeasurementsSink asynchronously while the service graph is initialized. */
export class UploadMeasurementsSinkDependencies {}

export function makeUploadMeasurementsSink(
  _context: MessageContext,
  _config: GrpcEndpointConfig,
  _environment: ServiceEnvironment,
  _dependencies: UploadMeasurementsSinkDependencies | undefined,
): Promise<UploadMeasurementsSink> {
  return new Promise((resolve) => {
    resolve(new UploadMeasurementsSink());
  });
}

