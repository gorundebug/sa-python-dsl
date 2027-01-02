"""User-owned function implementation. The generator never overwrites this file."""

from dataclasses import asdict, dataclass
import re

from aiohttp import web

from quote_worker.models.quote_message import QuoteMessage

from pyservicelib_gorundebug.runtime.config.endpoint_types import HttpEndpointConfig
from pyservicelib_gorundebug.runtime.context.context import Context
from pyservicelib_gorundebug.runtime.environment import ServiceEnvironment
from pyservicelib_gorundebug.datasource.http.aiohttpds import HandlerData, ResultContext
from pyservicelib_gorundebug.runtime.common import StreamContext
class SubmitQuoteClientSource:
    """Read the quote from the HTTP query parameter (GET) or request body (POST); return the normalized quote. The client sends the same data and collects the response, preserving the invocation context."""

    async def begin_request(
        self,
        sc: StreamContext[QuoteMessage, QuoteMessage, Exception],
        data: HandlerData,
    ) -> tuple[HandlerData, None]:
        del sc
        return data, None

    async def consume_message(
        self,
        sc: StreamContext[QuoteMessage, QuoteMessage, Exception],
        handler_state: None,
        data: HandlerData,
        result_ctx: ResultContext[None, QuoteMessage, QuoteMessage, Exception],
    ) -> None:
        payload = await data.request.json()
        if not isinstance(payload, dict) or not isinstance(payload.get("id"), str) or not isinstance(payload.get("text"), str):
            raise web.HTTPBadRequest(text="invalid quote")
        value = QuoteMessage(payload["id"], payload["text"])
        if not re.fullmatch(r"[A-Za-z0-9]+", value.id):
            raise web.HTTPBadRequest(text="invalid quote identifier")

        def reply(_stream, _state, result, handler_data):
            handler_data.set_response(web.json_response(asdict(result)))
            result_ctx.done()
            return True

        result_ctx.set_result_callback(value.id, reply)
        await sc.collect(value)

    def get_message_id(
        self,
        sc: StreamContext[QuoteMessage, QuoteMessage, Exception],
        handler_state: None,
        value: QuoteMessage,
    ) -> str:
        return value.id

    async def end_request(
        self,
        sc: StreamContext[QuoteMessage, QuoteMessage, Exception],
        err: Exception | None,
        handler_state: None,
        data: HandlerData,
    ) -> None:
        del sc, err, handler_state, data


@dataclass
class SubmitQuoteClientSourceDependencies:
    """Application-owned dependencies, populated by the registered maker.

    Declared fields are supplied only by application wiring: the generated
    default injects nothing and refuses to build this function instead.
    """


async def make_submit_quote_client_source(
    ctx: Context,
    config: HttpEndpointConfig,
    environment: ServiceEnvironment,
    dependencies: SubmitQuoteClientSourceDependencies | None,
) -> SubmitQuoteClientSource:
    """Construct SubmitQuoteClientSource asynchronously while the graph is initialized."""
    del ctx, config, environment, dependencies
    return SubmitQuoteClientSource()
