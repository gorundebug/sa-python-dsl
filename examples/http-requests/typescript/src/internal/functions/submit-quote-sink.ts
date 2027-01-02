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

export type SubmitQuoteSinkHandlerState = undefined;

/** Read the quote from the HTTP query parameter (GET) or request body (POST); return the normalized quote. The client sends the same data and collects the response, preserving the invocation context. */
export class SubmitQuoteSink implements HttpSinkEndpointHandler<SubmitQuoteSinkHandlerState, http.quoteApi.SubmitQuoteEndpointRequest, http.quoteApi.SubmitQuoteEndpointResponse, QuoteMessage, QuoteMessage, Error> {
  public constructor(private readonly url: string) {}

  public beginRequest(context: MessageContext, _stream: HttpSinkStreamContext<QuoteMessage, QuoteMessage, Error>): { readonly context: MessageContext; readonly state: SubmitQuoteSinkHandlerState } {
    return { context, state: undefined };
  }

  public consumeMessage(_context: MessageContext, _stream: HttpSinkStreamContext<QuoteMessage, QuoteMessage, Error>, _state: SubmitQuoteSinkHandlerState, _value: Readonly<QuoteMessage>, _requester: Requester): void {
    const request = _requester.newRequest(_context, "POST", this.url, JSON.stringify(_value));
    request.headers.set("Content-Type", "application/json");
  }

  public async handleResponse(_context: MessageContext, _stream: HttpSinkStreamContext<QuoteMessage, QuoteMessage, Error>, _state: SubmitQuoteSinkHandlerState, _response: Readonly<Response>): Promise<void> {
    if (_response.statusCode !== 200) throw new Error(`unexpected HTTP status ${_response.statusCode}`);
    await _stream.collect(_context, parseQuote(await _response.text()));
  }

  public endRequest(_context: MessageContext, _stream: HttpSinkStreamContext<QuoteMessage, QuoteMessage, Error>, _error: Error | undefined, _state: SubmitQuoteSinkHandlerState): void {}
}

/** Construct SubmitQuoteSink asynchronously while the service graph is initialized. */
export class SubmitQuoteSinkDependencies {}

export function makeSubmitQuoteSink(
  _context: MessageContext,
  config: HttpEndpointConfig,
  _environment: ServiceEnvironment,
  _dependencies: SubmitQuoteSinkDependencies | undefined,
): Promise<SubmitQuoteSink> {
  return new Promise((resolve) => {
    resolve(new SubmitQuoteSink(config.properties.string("base_url", "http://127.0.0.1:8080") + config.path));
  });
}
