"""User-owned function implementation. The generator never overwrites this file."""

from dataclasses import dataclass

from quote_worker.models.quote_message import QuoteMessage

from pyservicelib_gorundebug.runtime.config.stream_types import MapStreamConfig
from pyservicelib_gorundebug.runtime.context.context import Context
from pyservicelib_gorundebug.runtime.environment import ServiceEnvironment
from pyservicelib_gorundebug.runtime.common import Collect, Stream
class NormalizeQuote:
    def __init__(self, prefix: str = "") -> None:
        self._prefix = prefix
    """Remove surrounding whitespace and convert ASCII letters to upper case."""

    async def map(
        self,
        stream: Stream,
        value: QuoteMessage,
        out: Collect[QuoteMessage],
    ) -> None:
        await out.out(QuoteMessage(value.id, self._prefix + value.text.strip().upper()))


@dataclass
class NormalizeQuoteDependencies:
    """Application-owned dependencies, populated by the registered maker.

    Declared fields are supplied only by application wiring: the generated
    default injects nothing and refuses to build this function instead.
    """


async def make_normalize_quote(
    ctx: Context,
    config: MapStreamConfig,
    environment: ServiceEnvironment,
    dependencies: NormalizeQuoteDependencies | None,
) -> NormalizeQuote:
    """Construct NormalizeQuote asynchronously while the graph is initialized."""
    del ctx, environment, dependencies
    return NormalizeQuote(config.properties.string("prefix", ""))
