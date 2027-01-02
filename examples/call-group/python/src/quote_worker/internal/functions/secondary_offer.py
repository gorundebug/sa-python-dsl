"""User-owned function implementation. The generator never overwrites this file."""

from dataclasses import dataclass

from quote_worker.models.price_generated import Price

from pyservicelib_gorundebug.runtime.config.stream_types import MapStreamConfig
from pyservicelib_gorundebug.runtime.context.context import Context
from pyservicelib_gorundebug.runtime.environment import ServiceEnvironment
from pyservicelib_gorundebug.runtime.common import Collect, Stream
class SecondaryOffer:
    """Return the requested reference price minus one cent."""

    async def map(
        self,
        stream: Stream,
        value: Price,
        out: Collect[Price],
    ) -> None:
        await out.out(value - 1)


@dataclass
class SecondaryOfferDependencies:
    """Application-owned dependencies, populated by the registered maker.

    Declared fields are supplied only by application wiring: the generated
    default injects nothing and refuses to build this function instead.
    """


async def make_secondary_offer(
    ctx: Context,
    config: MapStreamConfig,
    environment: ServiceEnvironment,
    dependencies: SecondaryOfferDependencies | None,
) -> SecondaryOffer:
    """Construct SecondaryOffer asynchronously while the graph is initialized."""
    del ctx, config, environment, dependencies
    return SecondaryOffer()
