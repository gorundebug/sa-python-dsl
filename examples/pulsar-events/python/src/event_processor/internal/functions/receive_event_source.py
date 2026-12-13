from pyservicelib_gorundebug.runtime.config.pulsar import PulsarEndpointConfig
"""User-owned function implementation. The generator never overwrites this file."""

import json
from dataclasses import asdict

from event_processor.models.event import Event
from event_processor.models.publication_outcome import PublicationOutcome
from pyservicelib_gorundebug.datasource.pulsar.pulsards import (
    ConsumerMessage,
    ResultContext,
)
from pyservicelib_gorundebug.runtime.common import StreamContext
from pyservicelib_gorundebug.runtime.context.context import Context
from pyservicelib_gorundebug.runtime.environment import ServiceEnvironment


class ReceiveEventSource:
    """Decode payload, register before collect, and individually ACK confirmed publication."""

    def concurrency(
        self,
        sc: StreamContext[Event, PublicationOutcome, Exception],
    ) -> int:
        del sc
        return 1

    async def on_error(
        self,
        sc: StreamContext[Event, PublicationOutcome, Exception],
        err: Exception,
    ) -> None:
        # Transport errors have no message state and do not select retry policy.
        print(f"Pulsar source error: {err!r}", flush=True)
        await sc.error_collect(err)

    async def begin_request(
        self,
        sc: StreamContext[Event, PublicationOutcome, Exception],
    ) -> None:
        del sc

    async def consume_message(
        self,
        sc: StreamContext[Event, PublicationOutcome, Exception],
        handler_state: None,
        message: ConsumerMessage,
        result_ctx: ResultContext[None, Event, PublicationOutcome, Exception],
    ) -> None:
        event = Event(**json.loads(message.data))

        async def completed(_sc, _state, outcome):
            if outcome.Accepted and outcome.MessageID:
                await message.ack()
            # Failed/unknown publication leaves input pending; Done is only local completion.
            print(json.dumps(asdict(outcome)), flush=True)
            result_ctx.done()
            return True

        result_ctx.set_result_callback(event.ID, completed)
        await sc.collect(event)

    def get_message_id(
        self,
        sc: StreamContext[Event, PublicationOutcome, Exception],
        handler_state: None,
        value: PublicationOutcome,
    ) -> str:
        return value.EventID

    async def end_request(
        self,
        sc: StreamContext[Event, PublicationOutcome, Exception],
        err: Exception | None,
        handler_state: None,
    ) -> None:
        if err:
            print(f"Request failed: {err!r}", flush=True)
        del sc, err, handler_state


class ReceiveEventSourceDependencies:
    pass


async def make_receive_event_source(
    ctx: Context,
    config: PulsarEndpointConfig,
    environment: ServiceEnvironment,
    dependencies: ReceiveEventSourceDependencies | None,
) -> ReceiveEventSource:
    """Construct ReceiveEventSource asynchronously while the graph is initialized."""
    del ctx, environment
    return ReceiveEventSource()
