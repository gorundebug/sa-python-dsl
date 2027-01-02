"""User-owned function implementation. The generator never overwrites this file."""

from dataclasses import dataclass

from quote_worker.models.price_generated import Price

from pyservicelib_gorundebug.runtime.config.stream_types import CallGroupStreamConfig
from pyservicelib_gorundebug.runtime.context.context import Context
from pyservicelib_gorundebug.runtime.environment import ServiceEnvironment
from pyservicelib_gorundebug.runtime.common import Collect

from .negotiate_prices_group_generated import NegotiatePricesResults
class NegotiatePrices:
    """Request the second offer using the first successful offer as its reference, otherwise use the original reference. Return the lowest positive successful offer, or zero when neither is acceptable."""

    async def secondary_request(self, value: Price, done: NegotiatePricesResults) -> Price:
        if done.primary.ok() and done.primary.value is not None and done.primary.value > 0:
            return done.primary.value
        return value


    async def results(self, value: Price, results: NegotiatePricesResults, out: Collect[Price]) -> None:
        offers = [offer.value for offer in (results.primary, results.secondary)
                  if offer.ok() and offer.value is not None and offer.value > 0]
        await out.out(min(offers, default=0))



@dataclass
class NegotiatePricesDependencies:
    """Application-owned dependencies, populated by the registered maker.

    Declared fields are supplied only by application wiring: the generated
    default injects nothing and refuses to build this function instead.
    """


async def make_negotiate_prices(
    ctx: Context,
    config: CallGroupStreamConfig,
    environment: ServiceEnvironment,
    dependencies: NegotiatePricesDependencies | None,
) -> NegotiatePrices:
    """Construct NegotiatePrices asynchronously while the graph is initialized."""
    del ctx, config, environment, dependencies
    return NegotiatePrices()
