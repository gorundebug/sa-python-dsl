"""User-owned function implementation. The generator never overwrites this file."""

from dataclasses import dataclass

from quote_worker.models.price_generated import Price

from pyservicelib_gorundebug.runtime.config.stream_types import CallGroupStreamConfig
from pyservicelib_gorundebug.runtime.context.context import Context
from pyservicelib_gorundebug.runtime.environment import ServiceEnvironment
from pyservicelib_gorundebug.runtime.common import Collect

from .find_acceptable_price_group_generated import FindAcceptablePriceResults
class FindAcceptablePrice:
    """End the group early after any positive successful offer at or below the requested price. Return the lowest positive successful offer available when the group ends, or zero when none is acceptable."""

    def done(self, value: Price, results: FindAcceptablePriceResults) -> bool:
        return any(offer.ok() and offer.value is not None and 0 < offer.value <= value
                   for offer in (results.primary, results.secondary))


    async def results(self, value: Price, results: FindAcceptablePriceResults, out: Collect[Price]) -> None:
        offers = [offer.value for offer in (results.primary, results.secondary)
                  if offer.ok() and offer.value is not None and offer.value > 0 and offer.value <= value]
        await out.out(min(offers, default=0))



@dataclass
class FindAcceptablePriceDependencies:
    """Application-owned dependencies, populated by the registered maker.

    Declared fields are supplied only by application wiring: the generated
    default injects nothing and refuses to build this function instead.
    """


async def make_find_acceptable_price(
    ctx: Context,
    config: CallGroupStreamConfig,
    environment: ServiceEnvironment,
    dependencies: FindAcceptablePriceDependencies | None,
) -> FindAcceptablePrice:
    """Construct FindAcceptablePrice asynchronously while the graph is initialized."""
    del ctx, config, environment, dependencies
    return FindAcceptablePrice()
