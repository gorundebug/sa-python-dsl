import { parseQuote } from "./quote-json.js";
/** User-owned endpoint implementation. The generator preserves this file. */
import type { HttpEndpointConfig } from "@gorundebug/tsservicelib/runtime/config/workflow";

import type {
  MessageContext,
  ServiceEnvironment,
} from "@gorundebug/tsservicelib/runtime/graph";
import type {
  EndpointHandler as HttpSinkEndpointHandler,
  Requester,
  Response,
  StreamContext as HttpSinkStreamContext,
} from "@gorundebug/tsservicelib/datasink/http";

import type { QuoteMessage } from "#internal/types/index.generated.js";
import type { http } from "@gorundebug/quote-api";

export type ReadQuoteSinkHandlerState = undefined;

/** Read the quote from the HTTP query parameter (GET) or request body (POST); return the normalized quote. The client sends the same data and collects the response, preserving the invocation context. */
export class ReadQuoteSink implements HttpSinkEndpointHandler<ReadQuoteSinkHandlerState, http.quoteApi.ReadQuoteEndpointRequest, http.quoteApi.ReadQuoteEndpointResponse, QuoteMessage, QuoteMessage, Error> {
  public constructor(private readonly url: string) {}

  public beginRequest(context: MessageContext, _stream: HttpSinkStreamContext<QuoteMessage, QuoteMessage, Error>): { readonly context: MessageContext; readonly state: ReadQuoteSinkHandlerState } {
    return { context, state: undefined };
  }

  public consumeMessage(_context: MessageContext, _stream: HttpSinkStreamContext<QuoteMessage, QuoteMessage, Error>, _state: ReadQuoteSinkHandlerState, _value: Readonly<QuoteMessage>, _requester: Requester): void {
    const target = new URL(this.url);
    target.searchParams.set("request", _value.id);
    _requester.newRequest(_context, "GET", target);
  }

  public async handleResponse(_context: MessageContext, _stream: HttpSinkStreamContext<QuoteMessage, QuoteMessage, Error>, _state: ReadQuoteSinkHandlerState, _response: Readonly<Response>): Promise<void> {
    if (_response.statusCode !== 200) throw new Error(`unexpected HTTP status ${_response.statusCode}`);
    await _stream.collect(_context, parseQuote(await _response.text()));
  }

  public endRequest(_context: MessageContext, _stream: HttpSinkStreamContext<QuoteMessage, QuoteMessage, Error>, _error: Error | undefined, _state: ReadQuoteSinkHandlerState): void {}
}

/** Construct ReadQuoteSink asynchronously while the service graph is initialized. */
export class ReadQuoteSinkDependencies {}

export function makeReadQuoteSink(
  _context: MessageContext,
  config: HttpEndpointConfig,
  _environment: ServiceEnvironment,
  _dependencies: ReadQuoteSinkDependencies | undefined,
): Promise<ReadQuoteSink> {
  return new Promise((resolve) => {
    resolve(new ReadQuoteSink(config.properties.string("base_url", "http://127.0.0.1:8080") + config.path));
  });
}
