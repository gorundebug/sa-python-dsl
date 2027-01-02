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
import { MeasurementApiDownloadMessages } from "@gorundebug/measurement-api";

export type DownloadMeasurementsSourceHandlerState = MeasurementState;

/** Return one reading for each requested sequence position. */
export class DownloadMeasurementsSource implements GrpcSourceEndpointHandler<DownloadMeasurementsSourceHandlerState, MeasurementApiDownloadMessages.DownloadRequest, MeasurementApiDownloadMessages.DownloadResponse, Measurement, Measurement, Error> {
  public beginRequest(context: MessageContext, _stream: StreamContext<Measurement, Measurement, Error>): { readonly context: MessageContext; readonly state: DownloadMeasurementsSourceHandlerState } {
    return { context, state: new MeasurementState() };
  }

  public async consumeMessage(_context: MessageContext, _stream: StreamContext<Measurement, Measurement, Error>, _state: DownloadMeasurementsSourceHandlerState, _request: Readonly<MeasurementApiDownloadMessages.DownloadRequest>, _result: GrpcResultContext<DownloadMeasurementsSourceHandlerState, Measurement, MeasurementApiDownloadMessages.DownloadResponse, Measurement, Error>, _sender: GrpcResponseSender<MeasurementApiDownloadMessages.DownloadResponse>): Promise<void> {
    const value: Measurement = { id: _request.id, count: _request.count, index: _request.index, value: _request.value };
    validateMeasurement(value);
    const respond = async (context: MessageContext, _stream: StreamContext<Measurement, Measurement, Error>, state: MeasurementState, reading: Readonly<Measurement>, sender: GrpcResponseSender<MeasurementApiDownloadMessages.DownloadResponse>): Promise<boolean> => {
      let result = reading;
      state.received += 1;
      await sender.send(context, create(MeasurementApiDownloadMessages.DownloadResponseSchema, result));
      if (state.received === result.count) _result.done();
      return true;
    };
    for (let index = 1; index <= value.count; index += 1) {
      const reading = { id: value.id, count: value.count, index, value: index };
      _result.setResultCallback(measurementKey(reading), respond);
      await _stream.collect(_context, reading);
    }
  }

  public getMessageId(_context: MessageContext, _stream: StreamContext<Measurement, Measurement, Error>, _state: DownloadMeasurementsSourceHandlerState, _value: Readonly<Measurement>): string {
    return measurementKey(_value);
  }

  public eof(_context: MessageContext, _stream: StreamContext<Measurement, Measurement, Error>, _state: DownloadMeasurementsSourceHandlerState): void {}
  public endRequest(_context: MessageContext, _stream: StreamContext<Measurement, Measurement, Error>, error: Error | undefined, _state: DownloadMeasurementsSourceHandlerState): void {
    if (error !== undefined) throw error;
  }
}

/** Construct DownloadMeasurementsSource asynchronously while the service graph is initialized. */
export class DownloadMeasurementsSourceDependencies {}

export function makeDownloadMeasurementsSource(
  _context: MessageContext,
  _config: GrpcEndpointConfig,
  _environment: ServiceEnvironment,
  _dependencies: DownloadMeasurementsSourceDependencies | undefined,
): Promise<DownloadMeasurementsSource> {
  return new Promise((resolve) => {
    resolve(new DownloadMeasurementsSource());
  });
}

