package functions

import (
	"context"
	"encoding/json"
	"fmt"
	"net/http"
	"net/url"

	"example.com/quotehttp/quoteapi/pkg/generated/openapi/quoteapi/readquoteendpoint"
	"example.com/quotehttp/quoteworker/internal/types"

	datasinkhttp "github.com/gorundebug/servicelib/datasink/http"
	"github.com/gorundebug/servicelib/runtime"
	runtimecfg "github.com/gorundebug/servicelib/runtime/config"
	"github.com/gorundebug/servicelib/runtime/environment"
)

// readQuoteSinkHandler is a type alias for the EndpointHandler generic instantiation used throughout this file.
type readQuoteSinkHandler = datasinkhttp.EndpointHandler[ReadQuoteSinkHandlerState, *readquoteendpoint.ReadQuoteEndpointRequest, *readquoteendpoint.ReadQuoteEndpointResponse, types.QuoteMessage, types.QuoteMessage, error]

var _ readQuoteSinkHandler = (*ReadQuoteSink)(nil)

func MakeEndpointConsumerReadQuoteSink(stream runtime.TypedSinkStreamWithResult[types.QuoteMessage, types.QuoteMessage, error], client datasinkhttp.Client, handler readQuoteSinkHandler) (runtime.Consumer[types.QuoteMessage], error) {
	return datasinkhttp.MakeNetHTTPEndpointConsumer[ReadQuoteSinkHandlerState, *readquoteendpoint.ReadQuoteEndpointRequest, *readquoteendpoint.ReadQuoteEndpointResponse, types.QuoteMessage, types.QuoteMessage, error](stream, client, handler)
}

// ReadQuoteSinkHandlerState holds per-request state created by BeginRequest for each outgoing HTTP request.
// Enables safe concurrent processing — no synchronization needed between requests.
// Add fields here to carry data across BeginRequest → ConsumeMessage → HandleResponse → EndRequest.
type ReadQuoteSinkHandlerState struct {
}

// ReadQuoteSink
// Read the quote from the HTTP query parameter (GET) or request body (POST); return the normalized quote. The client
// sends the same data and collects the response, preserving the invocation context.
type ReadQuoteSink struct{ url string }

// BeginRequest is called once before the outgoing HTTP request is sent.
// MUST:
//   - Prepare per-request state (auth token, trace ID, etc.) and store in ReadQuoteSinkHandlerState
//   - Return non-nil error to abort — framework will NOT call ConsumeMessage,
//     HandleResponse, or EndRequest; release any acquired resources here.
func (ep *ReadQuoteSink) BeginRequest(ctx context.Context, _ datasinkhttp.StreamContext[types.QuoteMessage, types.QuoteMessage, error]) (context.Context, ReadQuoteSinkHandlerState, error) {
	return ctx, ReadQuoteSinkHandlerState{}, nil
}

// ConsumeMessage builds the outgoing HTTP request from value types.QuoteMessage.
// Map value to *readquoteendpoint.ReadQuoteEndpointRequest, marshal it, call req.NewRequest to construct the request.
// The framework sends the request AFTER this method returns.
// Return non-nil error to skip the HTTP call and go directly to EndRequest.
func (ep *ReadQuoteSink) ConsumeMessage(ctx context.Context, sc datasinkhttp.StreamContext[types.QuoteMessage, types.QuoteMessage, error], _ ReadQuoteSinkHandlerState, value types.QuoteMessage, req *datasinkhttp.Requester) error {
	target, err := url.Parse(ep.url)
	if err != nil {
		return err
	}
	query := target.Query()
	query.Set("request", value.ID)
	target.RawQuery = query.Encode()
	_, err = req.NewRequest(ctx, http.MethodGet, target.String(), nil)
	return err
}

// HandleResponse processes the HTTP response received from the server.
// Check the status code, deserialize *readquoteendpoint.ReadQuoteEndpointResponse from resp.Body, map to types.QuoteMessage, push downstream.
// resp.Body is automatically closed by the framework after this method returns.
func (ep *ReadQuoteSink) HandleResponse(ctx context.Context, sc datasinkhttp.StreamContext[types.QuoteMessage, types.QuoteMessage, error], _ ReadQuoteSinkHandlerState, resp datasinkhttp.Response) error {
	if resp.StatusCode != http.StatusOK {
		return fmt.Errorf("unexpected status: %s", resp.Status)
	}
	var result types.QuoteMessage
	if err := json.NewDecoder(resp.Body).Decode(&result); err != nil {
		return err
	}
	sc.Collect(ctx, result)
	return nil
}

// EndRequest finalises the request. Called after HandleResponse, or on any error.
// err is the first non-nil error from ConsumeMessage, the HTTP call, or HandleResponse.
// Does NOT return an error — log or record metrics here; release resources.
func (ep *ReadQuoteSink) EndRequest(_ context.Context, _ datasinkhttp.StreamContext[types.QuoteMessage, types.QuoteMessage, error], err error, _ ReadQuoteSinkHandlerState) {
}

// ReadQuoteSinkDependencies contains application-owned dependencies for this maker.
type ReadQuoteSinkDependencies struct{}

// MakeReadQuoteSink implements the handler for the ReadQuoteSink HTTP sink endpoint.
// It sends outgoing HTTP requests for each message received from the stream.
// Instantiated once at application startup via its maker function.
// The returned instance has no built-in synchronization. Protect shared
// mutable state accessed by its handlers with external synchronization.
func MakeReadQuoteSink(ctx context.Context, cfg *runtimecfg.HttpEndpointConfig, env environment.ServiceEnvironment, _ *ReadQuoteSinkDependencies) (*ReadQuoteSink, error) {
	baseURL, err := cfg.Properties().StringOr("base_url", "http://127.0.0.1:8080")
	if err != nil {
		return nil, err
	}
	return &ReadQuoteSink{url: baseURL + cfg.Path}, nil
}
