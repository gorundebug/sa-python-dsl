/** User-owned endpoint implementation. The generator preserves this file. */
import type { HttpEndpointConfig } from "@gorundebug/tsservicelib/runtime/config/workflow";

import type {
  MessageContext,
  ServiceEnvironment,
  StreamContext,
} from "@gorundebug/tsservicelib/runtime/graph";
import type {
  EndpointHandler as HttpSourceEndpointHandler,
  HandlerData,
  ResultContext as HttpResultContext,
} from "@gorundebug/tsservicelib/datasource/http";

import type { Event, PublicationOutcome } from "#internal/types/index.generated.js";
import type { http } from "@gorundebug/event-api";

export type SubmitEventSourceHandlerState = undefined;

/** Decode an event and correlate the broker's publication outcome with the HTTP request. */
export class SubmitEventSource implements HttpSourceEndpointHandler<SubmitEventSourceHandlerState, http.eventApi.SubmitEventEndpointRequest, http.eventApi.SubmitEventEndpointResponse, Event, PublicationOutcome, Error> {
  public beginRequest(context: MessageContext, _stream: StreamContext<Event, PublicationOutcome, Error>, _data: HandlerData): { readonly context: MessageContext; readonly state: SubmitEventSourceHandlerState } {
    return { context, state: undefined };
  }

  public async consumeMessage(_context: MessageContext, _stream: StreamContext<Event, PublicationOutcome, Error>, _state: SubmitEventSourceHandlerState, _data: HandlerData, _result: HttpResultContext<SubmitEventSourceHandlerState, http.eventApi.SubmitEventEndpointRequest, http.eventApi.SubmitEventEndpointResponse, Event, PublicationOutcome, Error>): Promise<void> {
    const chunks: Buffer[] = [];
    for await (const chunk of _data.request) { chunks.push(Buffer.from(chunk)); }
    const value = JSON.parse(Buffer.concat(chunks).toString("utf8")) as Event;
    if (typeof value.id !== "string" || !value.id || typeof value.value !== "string") {
      _data.response.statusCode = 400;
      _data.response.end("Invalid event");
      throw new Error("Invalid event");
    }
    _result.setResultCallback(value.id, (_ctx, _sc, _state, result, data) => {
      data.response.statusCode = result.accepted ? 200 : 503;
      data.response.setHeader("Content-Type", "application/json");
      data.response.end(JSON.stringify(result));
      _result.done();
      return true;
    });
    await _stream.collect(_context, value);
  }

  public getMessageId(_context: MessageContext, _stream: StreamContext<Event, PublicationOutcome, Error>, _state: SubmitEventSourceHandlerState, _value: Readonly<PublicationOutcome>): string {
    return _value.id;
  }

  public endRequest(_context: MessageContext, _stream: StreamContext<Event, PublicationOutcome, Error>, _error: Error | undefined, _state: SubmitEventSourceHandlerState, _data: HandlerData): void {}
}

/** Construct SubmitEventSource asynchronously while the service graph is initialized. */
export class SubmitEventSourceDependencies {}

export function makeSubmitEventSource(
  _context: MessageContext,
  _config: HttpEndpointConfig,
  _environment: ServiceEnvironment,
  _dependencies: SubmitEventSourceDependencies | undefined,
): Promise<SubmitEventSource> {
  return new Promise((resolve) => {
    resolve(new SubmitEventSource());
  });
}

