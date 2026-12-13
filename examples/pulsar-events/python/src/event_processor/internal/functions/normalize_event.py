from pyservicelib_gorundebug.runtime.config.stream_types import MapStreamConfig
"""User-owned function implementation. The generator never overwrites this file."""

from event_processor.models.event import Event
from pyservicelib_gorundebug.runtime.common import Collect, Stream
from pyservicelib_gorundebug.runtime.context.context import Context
from pyservicelib_gorundebug.runtime.environment import ServiceEnvironment


class NormalizeEvent:
    """Preserve Event.ID and normalize Event.Value. One input produces one event; no broker I/O."""

    async def map(
        self,
        stream: Stream,
        value: Event,
        out: Collect[Event],
    ) -> None:
        await out.out(Event(value.ID, value.Value.strip().upper()))


class NormalizeEventDependencies:
    pass


async def make_normalize_event(
    ctx: Context,
    config: MapStreamConfig,
    environment: ServiceEnvironment,
    dependencies: NormalizeEventDependencies | None,
) -> NormalizeEvent:
    """Construct NormalizeEvent asynchronously while the graph is initialized."""
    del ctx, environment
    return NormalizeEvent()
