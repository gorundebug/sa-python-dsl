import type { PulsarEndpointConfig } from "@gorundebug/tsservicelib/runtime/config/workflow";
/** User-owned endpoint implementation. The generator preserves this file. */

import type {
  MessageContext,
  RuntimeEnvironment,
  StreamContext,
} from "@gorundebug/tsservicelib/runtime/graph";
import type {
  ConsumerMessage,
  EndpointHandler as PulsarSourceEndpointHandler,
  ResultContext as PulsarResultContext,
} from "@gorundebug/tsservicelib/datasource/pulsar";

import type { Event, PublicationOutcome } from "#internal/types/index.generated.js";

export type ReceiveEventSourceHandlerState = undefined;

/** Decode Event from native message bytes. Register the result callback before Collect; keep the supplied context and correlate by Event.ID. On outcome, ACK only a confirmed successful publication; leave publication failures pending. A missing ACK can cause redelivery; processing must be idempotent. Call Done after handling the outcome. Done itself never ACKs. */
export class ReceiveEventSource implements PulsarSourceEndpointHandler<ReceiveEventSourceHandlerState, Event, PublicationOutcome, Error> {


  public onError(context: MessageContext, stream: StreamContext<Event, PublicationOutcome, Error>, error: Error): void | Promise<void> {
    // Transport errors have no message state and do not select retry policy.
    process.stderr.write(`source error: ${error.stack}\n`);
    return stream.errorCollect(context, error);
  }

  public beginRequest(context: MessageContext, _stream: StreamContext<Event, PublicationOutcome, Error>): { readonly context: MessageContext; readonly state: ReceiveEventSourceHandlerState } {
    return { context, state: undefined };
  }

  public consumeMessage(context: MessageContext, stream: StreamContext<Event, PublicationOutcome, Error>, _state: ReceiveEventSourceHandlerState, message: ConsumerMessage, result: PulsarResultContext<ReceiveEventSourceHandlerState, Event, PublicationOutcome, Error>): void | Promise<void> {
    const event = JSON.parse(message.message.getData().toString("utf8")) as Event;
    if (typeof event.ID !== "string" || typeof event.Value !== "string") throw new Error("Invalid event");
    result.setResultCallback(event.ID, async (_context, _stream, _state, outcome) => {
      if (outcome.Accepted && outcome.MessageID) await message.ack();
      process.stdout.write(JSON.stringify(outcome) + "\n");
      result.done();
      return true;
    });
    return stream.collect(context, event);
  }

  public getMessageId(context: MessageContext, stream: StreamContext<Event, PublicationOutcome, Error>, _state: ReceiveEventSourceHandlerState, value: Readonly<PublicationOutcome>): string {
    return value.EventID;
  }

  public endRequest(_context: MessageContext, _stream: StreamContext<Event, PublicationOutcome, Error>, error: Error | undefined, _state: ReceiveEventSourceHandlerState): void { if (error) process.stderr.write(`request error: ${error.stack}\n`); }
}

/** Construct ReceiveEventSource asynchronously while the service graph is initialized. */
export class ReceiveEventSourceDependencies {}

export function makeReceiveEventSource(
    _context: MessageContext,
    _config: PulsarEndpointConfig,
    _environment: RuntimeEnvironment,
    _dependencies: ReceiveEventSourceDependencies | undefined,
): Promise<ReceiveEventSource> {
  return new Promise((resolve) => {
    resolve(new ReceiveEventSource());
  });
}
