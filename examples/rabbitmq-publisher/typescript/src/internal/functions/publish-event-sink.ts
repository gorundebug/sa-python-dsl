/** User-owned endpoint implementation. The generator preserves this file. */
import type { RabbitMQEndpointConfig } from "@gorundebug/tsservicelib/runtime/config/workflow";

import type {
  MessageContext,
  ServiceEnvironment,
} from "@gorundebug/tsservicelib/runtime/graph";
import type {
  EndpointHandler as RabbitMQSinkEndpointHandler,

  SinkMessage,
  StreamContext as RabbitMQSinkStreamContext,
} from "@gorundebug/tsservicelib/datasink/rabbitmq";

import type { Event, PublicationOutcome } from "#internal/types/index.generated.js";

export type PublishEventSinkHandlerState = undefined;

/** Send the event through native RabbitMQ publication and return broker acceptance through its callback. */
export class PublishEventSink implements RabbitMQSinkEndpointHandler<PublishEventSinkHandlerState, Event, PublicationOutcome, Error> {
  public beginRequest(context: MessageContext, _stream: RabbitMQSinkStreamContext<Event, PublicationOutcome, Error>): { readonly context: MessageContext; readonly state: PublishEventSinkHandlerState } {
    return { context, state: undefined };
  }

  public consumeMessage(_context: MessageContext, _stream: RabbitMQSinkStreamContext<Event, PublicationOutcome, Error>, _state: PublishEventSinkHandlerState, _value: Readonly<Event>, _message: SinkMessage<PublicationOutcome>): void | Promise<void> {
    _message.message.body = new TextEncoder().encode(JSON.stringify(_value));
    try {
      _message.send(_context, (delivery, error) => {
        const accepted = delivery?.outcome === "accepted" && error === undefined;
        return {
          id: _value.id,
          accepted,
          reason: accepted ? "" : error?.message ?? delivery?.outcome ?? "unknown",
        };
      });
    } catch (error) {
      return _message.out(_context, {
        id: _value.id,
        accepted: false,
        reason: error instanceof Error ? error.message : "not-sent",
      });
    }
  }

  public endRequest(_context: MessageContext, _stream: RabbitMQSinkStreamContext<Event, PublicationOutcome, Error>, _error: Error | undefined, _state: PublishEventSinkHandlerState): void {}
}

/** Construct PublishEventSink asynchronously while the service graph is initialized. */
export class PublishEventSinkDependencies {}

export function makePublishEventSink(
  _context: MessageContext,
  _config: RabbitMQEndpointConfig,
  _environment: ServiceEnvironment,
  _dependencies: PublishEventSinkDependencies | undefined,
): Promise<PublishEventSink> {
  return new Promise((resolve) => {
    resolve(new PublishEventSink());
  });
}

