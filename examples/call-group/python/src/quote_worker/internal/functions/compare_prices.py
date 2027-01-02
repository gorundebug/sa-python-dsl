"""User-owned function implementation. The generator never overwrites this file."""

from dataclasses import dataclass

from quote_worker.models.price_generated import Price

from pyservicelib_gorundebug.runtime.config.stream_types import CallGroupStreamConfig
from pyservicelib_gorundebug.runtime.context.context import Context
from pyservicelib_gorundebug.runtime.environment import ServiceEnvironment
from pyservicelib_gorundebug.runtime.common import Collect

from .compare_prices_group_generated import ComparePricesResults
class ComparePrices:
    """Return the lowest positive successful offer. Return zero if no supplier returns an acceptable offer."""

    async def results(self, value: Price, results: ComparePricesResults, out: Collect[Price]) -> None:
        offers = [offer.value for offer in (results.primary, results.secondary)
                  if offer.ok() and offer.value is not None and offer.value > 0]
        await out.out(min(offers, default=0))



@dataclass
class ComparePricesDependencies:
    """Application-owned dependencies, populated by the registered maker.

    Declared fields are supplied only by application wiring: the generated
    default injects nothing and refuses to build this function instead.
    """


async def make_compare_prices(
    ctx: Context,
    config: CallGroupStreamConfig,
    environment: ServiceEnvironment,
    dependencies: ComparePricesDependencies | None,
) -> ComparePrices:
    """Construct ComparePrices asynchronously while the graph is initialized."""
    del ctx, config, environment, dependencies
    return ComparePrices()
