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
import { MeasurementApiDownloadBatchMessages } from "@gorundebug/measurement-api";

export type DownloadBatchSourceHandlerState = MeasurementState;

/** Request a sequence of readings through the streaming client and return the aggregate result. */
export class DownloadBatchSource implements GrpcSourceEndpointHandler<DownloadBatchSourceHandlerState, MeasurementApiDownloadBatchMessages.DownloadBatchRequest, MeasurementApiDownloadBatchMessages.DownloadBatchResponse, Measurement, Measurement, Error> {
  public beginRequest(context: MessageContext, _stream: StreamContext<Measurement, Measurement, Error>): { readonly context: MessageContext; readonly state: DownloadBatchSourceHandlerState } {
    return { context, state: new MeasurementState() };
  }

  public async consumeMessage(_context: MessageContext, _stream: StreamContext<Measurement, Measurement, Error>, _state: DownloadBatchSourceHandlerState, _request: Readonly<MeasurementApiDownloadBatchMessages.DownloadBatchRequest>, _result: GrpcResultContext<DownloadBatchSourceHandlerState, Measurement, MeasurementApiDownloadBatchMessages.DownloadBatchResponse, Measurement, Error>, _sender: GrpcResponseSender<MeasurementApiDownloadBatchMessages.DownloadBatchResponse>): Promise<void> {
    const value: Measurement = { id: _request.id, count: _request.count, index: _request.index, value: _request.value };
    validateMeasurement(value);
    const respond = async (context: MessageContext, _stream: StreamContext<Measurement, Measurement, Error>, state: MeasurementState, reading: Readonly<Measurement>, sender: GrpcResponseSender<MeasurementApiDownloadBatchMessages.DownloadBatchResponse>): Promise<boolean> => {
      let result = reading;
      await sender.send(context, create(MeasurementApiDownloadBatchMessages.DownloadBatchResponseSchema, result));
      _result.done();
      return true;
    };
    _result.setResultCallback(measurementKey(value), respond);
    await _stream.collect(_context, value);
  }

  public getMessageId(_context: MessageContext, _stream: StreamContext<Measurement, Measurement, Error>, _state: DownloadBatchSourceHandlerState, _value: Readonly<Measurement>): string {
    return measurementKey(_value);
  }

  public eof(_context: MessageContext, _stream: StreamContext<Measurement, Measurement, Error>, _state: DownloadBatchSourceHandlerState): void {}
  public endRequest(_context: MessageContext, _stream: StreamContext<Measurement, Measurement, Error>, error: Error | undefined, _state: DownloadBatchSourceHandlerState): void {
    if (error !== undefined) throw error;
  }
}

/** Construct DownloadBatchSource asynchronously while the service graph is initialized. */
export class DownloadBatchSourceDependencies {}

export function makeDownloadBatchSource(
  _context: MessageContext,
  _config: GrpcEndpointConfig,
  _environment: ServiceEnvironment,
  _dependencies: DownloadBatchSourceDependencies | undefined,
): Promise<DownloadBatchSource> {
  return new Promise((resolve) => {
    resolve(new DownloadBatchSource());
  });
}

