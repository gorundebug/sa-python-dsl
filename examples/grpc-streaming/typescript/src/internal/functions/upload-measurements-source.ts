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
import { MeasurementApiUploadMessages } from "@gorundebug/measurement-api";

export type UploadMeasurementsSourceHandlerState = MeasurementState;

/** Sum uploaded readings and return one aggregate. */
export class UploadMeasurementsSource implements GrpcSourceEndpointHandler<UploadMeasurementsSourceHandlerState, MeasurementApiUploadMessages.UploadRequest, MeasurementApiUploadMessages.UploadResponse, Measurement, Measurement, Error> {
  public beginRequest(context: MessageContext, _stream: StreamContext<Measurement, Measurement, Error>): { readonly context: MessageContext; readonly state: UploadMeasurementsSourceHandlerState } {
    return { context, state: new MeasurementState() };
  }

  public async consumeMessage(_context: MessageContext, _stream: StreamContext<Measurement, Measurement, Error>, _state: UploadMeasurementsSourceHandlerState, _request: Readonly<MeasurementApiUploadMessages.UploadRequest>, _result: GrpcResultContext<UploadMeasurementsSourceHandlerState, Measurement, MeasurementApiUploadMessages.UploadResponse, Measurement, Error>, _sender: GrpcResponseSender<MeasurementApiUploadMessages.UploadResponse>): Promise<void> {
    const value: Measurement = { id: _request.id, count: _request.count, index: _request.index, value: _request.value };
    validateMeasurement(value);
    const respond = async (context: MessageContext, _stream: StreamContext<Measurement, Measurement, Error>, state: MeasurementState, reading: Readonly<Measurement>, sender: GrpcResponseSender<MeasurementApiUploadMessages.UploadResponse>): Promise<boolean> => {
      let result = reading;
      state.received += 1;
      state.aggregate = { id: result.id, count: state.received, index: 0, value: state.aggregate.value + result.value };
      if (state.received < result.count) return true;
      result = state.aggregate;
      await sender.send(context, create(MeasurementApiUploadMessages.UploadResponseSchema, result));
      if (state.received === result.count) _result.done();
      return true;
    };
    _result.setResultCallback(measurementKey(value), respond);
    await _stream.collect(_context, value);
  }

  public getMessageId(_context: MessageContext, _stream: StreamContext<Measurement, Measurement, Error>, _state: UploadMeasurementsSourceHandlerState, _value: Readonly<Measurement>): string {
    return measurementKey(_value);
  }

  public eof(_context: MessageContext, _stream: StreamContext<Measurement, Measurement, Error>, _state: UploadMeasurementsSourceHandlerState): void {}
  public endRequest(_context: MessageContext, _stream: StreamContext<Measurement, Measurement, Error>, error: Error | undefined, _state: UploadMeasurementsSourceHandlerState): void {
    if (error !== undefined) throw error;
  }
}

/** Construct UploadMeasurementsSource asynchronously while the service graph is initialized. */
export class UploadMeasurementsSourceDependencies {}

export function makeUploadMeasurementsSource(
  _context: MessageContext,
  _config: GrpcEndpointConfig,
  _environment: ServiceEnvironment,
  _dependencies: UploadMeasurementsSourceDependencies | undefined,
): Promise<UploadMeasurementsSource> {
  return new Promise((resolve) => {
    resolve(new UploadMeasurementsSource());
  });
}

