import { parseQuote } from "./quote-json.js";
/** User-owned endpoint implementation. The generator preserves this file. */
import type { HttpEndpointConfig } from "@gorundebug/tsservicelib/runtime/config/workflow";

import type {
  MessageContext,
  ServiceEnvironment,
  StreamContext,
} from "@gorundebug/tsservicelib/runtime/graph";
import type {
  EndpointHandler as HttpSourceEndpointHandler,
  HandlerData,
  ResultContext as HttpResultContext,
} from "@gorundebug/tsservicelib/datasource/http";

import type { QuoteMessage } from "#internal/types/index.generated.js";
import type { http } from "@gorundebug/quote-api";

export type SubmitQuoteClientSourceHandlerState = undefined;

/** Read the quote from the HTTP query parameter (GET) or request body (POST); return the normalized quote. The client sends the same data and collects the response, preserving the invocation context. */
export class SubmitQuoteClientSource implements HttpSourceEndpointHandler<SubmitQuoteClientSourceHandlerState, http.quoteApi.SubmitQuoteClientEndpointRequest, http.quoteApi.SubmitQuoteClientEndpointResponse, QuoteMessage, QuoteMessage, Error> {
  public beginRequest(context: MessageContext, _stream: StreamContext<QuoteMessage, QuoteMessage, Error>, _data: HandlerData): { readonly context: MessageContext; readonly state: SubmitQuoteClientSourceHandlerState } {
    return { context, state: undefined };
  }

  public async consumeMessage(_context: MessageContext, _stream: StreamContext<QuoteMessage, QuoteMessage, Error>, _state: SubmitQuoteClientSourceHandlerState, _data: HandlerData, _result: HttpResultContext<SubmitQuoteClientSourceHandlerState, http.quoteApi.SubmitQuoteClientEndpointRequest, http.quoteApi.SubmitQuoteClientEndpointResponse, QuoteMessage, QuoteMessage, Error>): Promise<void> {
    const chunks: Buffer[] = [];
    for await (const chunk of _data.request) { chunks.push(Buffer.from(chunk)); }
    const value = parseQuote(Buffer.concat(chunks).toString("utf8"));
    if (!/^[A-Za-z0-9]+$/.test(value.id)) {
      _data.response.statusCode = 400;
      _data.response.end("invalid quote identifier");
      throw new Error("invalid quote identifier");
    }
    _result.setResultCallback(value.id, (_ctx, _sc, _state, result, data) => {
      data.response.statusCode = 200;
      data.response.setHeader("Content-Type", "application/json");
      data.response.end(JSON.stringify(result));
      _result.done();
      return true;
    });
    await _stream.collect(_context, value);
  }

  public getMessageId(_context: MessageContext, _stream: StreamContext<QuoteMessage, QuoteMessage, Error>, _state: SubmitQuoteClientSourceHandlerState, _value: Readonly<QuoteMessage>): string {
    return _value.id;
  }

  public endRequest(_context: MessageContext, _stream: StreamContext<QuoteMessage, QuoteMessage, Error>, _error: Error | undefined, _state: SubmitQuoteClientSourceHandlerState, _data: HandlerData): void {}
}

/** Construct SubmitQuoteClientSource asynchronously while the service graph is initialized. */
export class SubmitQuoteClientSourceDependencies {}

export function makeSubmitQuoteClientSource(
  _context: MessageContext,
  _config: HttpEndpointConfig,
  _environment: ServiceEnvironment,
  _dependencies: SubmitQuoteClientSourceDependencies | undefined,
): Promise<SubmitQuoteClientSource> {
  return new Promise((resolve) => {
    resolve(new SubmitQuoteClientSource());
  });
}
