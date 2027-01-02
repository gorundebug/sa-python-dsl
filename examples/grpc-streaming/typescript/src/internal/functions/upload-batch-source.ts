/** User-owned endpoint implementation. The generator preserves this file. */
import type { GrpcEndpointConfig } from "@gorundebug/tsservicelib/runtime/config/workflow";

import type {
  MessageContext,
  ServiceEnvironment,
  StreamContext,
} from "@gorundebug/tsservicelib/runtime/graph";
import type {
  EndpointHandler as GrpcSourceEndpointHandler,
  ResultContext as GrpcResultContext,
  Sender as GrpcResponseSender,
} from "@gorundebug/tsservicelib/datasource/grpc";

import type { Measurement } from "#internal/types/index.generated.js";
import { create } from "@bufbuild/protobuf";
import { MeasurementState, measurementKey, validateMeasurement } from "./measurement-helpers.js";
import { MeasurementApiUploadBatchMessages } from "@gorundebug/measurement-api";

export type UploadBatchSourceHandlerState = MeasurementState;

/** Request a sequence of readings through the streaming client and return the aggregate result. */
export class UploadBatchSource implements GrpcSourceEndpointHandler<UploadBatchSourceHandlerState, MeasurementApiUploadBatchMessages.UploadBatchRequest, MeasurementApiUploadBatchMessages.UploadBatchResponse, Measurement, Measurement, Error> {
  public beginRequest(context: MessageContext, _stream: StreamContext<Measurement, Measurement, Error>): { readonly context: MessageContext; readonly state: UploadBatchSourceHandlerState } {
    return { context, state: new MeasurementState() };
  }

  public async consumeMessage(_context: MessageContext, _stream: StreamContext<Measurement, Measurement, Error>, _state: UploadBatchSourceHandlerState, _request: Readonly<MeasurementApiUploadBatchMessages.UploadBatchRequest>, _result: GrpcResultContext<UploadBatchSourceHandlerState, Measurement, MeasurementApiUploadBatchMessages.UploadBatchResponse, Measurement, Error>, _sender: GrpcResponseSender<MeasurementApiUploadBatchMessages.UploadBatchResponse>): Promise<void> {
    const value: Measurement = { id: _request.id, count: _request.count, index: _request.index, value: _request.value };
    validateMeasurement(value);
    const respond = async (context: MessageContext, _stream: StreamContext<Measurement, Measurement, Error>, state: MeasurementState, reading: Readonly<Measurement>, sender: GrpcResponseSender<MeasurementApiUploadBatchMessages.UploadBatchResponse>): Promise<boolean> => {
      let result = reading;
      await sender.send(context, create(MeasurementApiUploadBatchMessages.UploadBatchResponseSchema, result));
      _result.done();
      return true;
    };
    _result.setResultCallback(measurementKey(value), respond);
    await _stream.collect(_context, value);
  }

  public getMessageId(_context: MessageContext, _stream: StreamContext<Measurement, Measurement, Error>, _state: UploadBatchSourceHandlerState, _value: Readonly<Measurement>): string {
    return measurementKey(_value);
  }

  public eof(_context: MessageContext, _stream: StreamContext<Measurement, Measurement, Error>, _state: UploadBatchSourceHandlerState): void {}
  public endRequest(_context: MessageContext, _stream: StreamContext<Measurement, Measurement, Error>, error: Error | undefined, _state: UploadBatchSourceHandlerState): void {
    if (error !== undefined) throw error;
  }
}

/** Construct UploadBatchSource asynchronously while the service graph is initialized. */
export class UploadBatchSourceDependencies {}

export function makeUploadBatchSource(
  _context: MessageContext,
  _config: GrpcEndpointConfig,
  _environment: ServiceEnvironment,
  _dependencies: UploadBatchSourceDependencies | undefined,
): Promise<UploadBatchSource> {
  return new Promise((resolve) => {
    resolve(new UploadBatchSource());
  });
}

