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
import { MeasurementApiExchangeMessages } from "@gorundebug/measurement-api";

export type ExchangeMeasurementsSourceHandlerState = MeasurementState;

/** Return the processed reading corresponding to each received reading. */
export class ExchangeMeasurementsSource implements GrpcSourceEndpointHandler<ExchangeMeasurementsSourceHandlerState, MeasurementApiExchangeMessages.ExchangeRequest, MeasurementApiExchangeMessages.ExchangeResponse, Measurement, Measurement, Error> {
  public beginRequest(context: MessageContext, _stream: StreamContext<Measurement, Measurement, Error>): { readonly context: MessageContext; readonly state: ExchangeMeasurementsSourceHandlerState } {
    return { context, state: new MeasurementState() };
  }

  public async consumeMessage(_context: MessageContext, _stream: StreamContext<Measurement, Measurement, Error>, _state: ExchangeMeasurementsSourceHandlerState, _request: Readonly<MeasurementApiExchangeMessages.ExchangeRequest>, _result: GrpcResultContext<ExchangeMeasurementsSourceHandlerState, Measurement, MeasurementApiExchangeMessages.ExchangeResponse, Measurement, Error>, _sender: GrpcResponseSender<MeasurementApiExchangeMessages.ExchangeResponse>): Promise<void> {
    const value: Measurement = { id: _request.id, count: _request.count, index: _request.index, value: _request.value };
    validateMeasurement(value);
    const respond = async (context: MessageContext, _stream: StreamContext<Measurement, Measurement, Error>, state: MeasurementState, reading: Readonly<Measurement>, sender: GrpcResponseSender<MeasurementApiExchangeMessages.ExchangeResponse>): Promise<boolean> => {
      let result = reading;
      state.received += 1;
      await sender.send(context, create(MeasurementApiExchangeMessages.ExchangeResponseSchema, result));
      if (state.received === result.count) _result.done();
      return true;
    };
    _result.setResultCallback(measurementKey(value), respond);
    await _stream.collect(_context, value);
  }

  public getMessageId(_context: MessageContext, _stream: StreamContext<Measurement, Measurement, Error>, _state: ExchangeMeasurementsSourceHandlerState, _value: Readonly<Measurement>): string {
    return measurementKey(_value);
  }

  public eof(_context: MessageContext, _stream: StreamContext<Measurement, Measurement, Error>, _state: ExchangeMeasurementsSourceHandlerState): void {}
  public endRequest(_context: MessageContext, _stream: StreamContext<Measurement, Measurement, Error>, error: Error | undefined, _state: ExchangeMeasurementsSourceHandlerState): void {
    if (error !== undefined) throw error;
  }
}

/** Construct ExchangeMeasurementsSource asynchronously while the service graph is initialized. */
export class ExchangeMeasurementsSourceDependencies {}

export function makeExchangeMeasurementsSource(
  _context: MessageContext,
  _config: GrpcEndpointConfig,
  _environment: ServiceEnvironment,
  _dependencies: ExchangeMeasurementsSourceDependencies | undefined,
): Promise<ExchangeMeasurementsSource> {
  return new Promise((resolve) => {
    resolve(new ExchangeMeasurementsSource());
  });
}

