"""User-owned function implementation. The generator never overwrites this file."""

from dataclasses import asdict, dataclass

from quote_worker.models.quote_message import QuoteMessage

from pyservicelib_gorundebug.runtime.config.endpoint_types import HttpEndpointConfig
from pyservicelib_gorundebug.runtime.context.context import Context
from pyservicelib_gorundebug.runtime.environment import ServiceEnvironment
from pyservicelib_gorundebug.datasink.http.aiohttpds import Requester, Response
from pyservicelib_gorundebug.runtime.common import SinkStreamContext
class SubmitQuoteSink:
    def __init__(self, url: str) -> None:
        self._url = url
    """Read the quote from the HTTP query parameter (GET) or request body (POST); return the normalized quote. The client sends the same data and collects the response, preserving the invocation context."""

    async def begin_request(
        self,
        sc: SinkStreamContext[QuoteMessage, QuoteMessage, Exception],
    ) -> None:
        del sc
        return None

    async def consume_message(
        self,
        sc: SinkStreamContext[QuoteMessage, QuoteMessage, Exception],
        handler_state: None,
        value: QuoteMessage,
        requester: Requester,
    ) -> None:
        requester.new_request("POST", self._url, json=asdict(value))

    async def handle_response(
        self,
        sc: SinkStreamContext[QuoteMessage, QuoteMessage, Exception],
        handler_state: None,
        response: Response,
    ) -> None:
        if response.status != 200:
            raise ValueError(f"unexpected HTTP status {response.status}")
        result = await response.json()
        await sc.collect(QuoteMessage(result["id"], result["text"]))

    async def end_request(
        self,
        sc: SinkStreamContext[QuoteMessage, QuoteMessage, Exception],
        err: Exception | None,
        handler_state: None,
    ) -> None:
        del sc, err, handler_state


@dataclass
class SubmitQuoteSinkDependencies:
    """Application-owned dependencies, populated by the registered maker.

    Declared fields are supplied only by application wiring: the generated
    default injects nothing and refuses to build this function instead.
    """


async def make_submit_quote_sink(
    ctx: Context,
    config: HttpEndpointConfig,
    environment: ServiceEnvironment,
    dependencies: SubmitQuoteSinkDependencies | None,
) -> SubmitQuoteSink:
    """Construct SubmitQuoteSink asynchronously while the graph is initialized."""
    del ctx, environment, dependencies
    return SubmitQuoteSink(config.properties.string("base_url", "http://127.0.0.1:8080") + (config.path or ""))
