package functions

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"net/http"

	"example.com/quotehttp/quoteapi/pkg/generated/openapi/quoteapi/submitquoteendpoint"
	"example.com/quotehttp/quoteworker/internal/types"

	datasinkhttp "github.com/gorundebug/servicelib/datasink/http"
	"github.com/gorundebug/servicelib/runtime"
	runtimecfg "github.com/gorundebug/servicelib/runtime/config"
	"github.com/gorundebug/servicelib/runtime/environment"
)

// submitQuoteSinkHandler is a type alias for the EndpointHandler generic instantiation used throughout this file.
type submitQuoteSinkHandler = datasinkhttp.EndpointHandler[SubmitQuoteSinkHandlerState, *submitquoteendpoint.SubmitQuoteEndpointRequest, *submitquoteendpoint.SubmitQuoteEndpointResponse, types.QuoteMessage, types.QuoteMessage, error]

var _ submitQuoteSinkHandler = (*SubmitQuoteSink)(nil)

func MakeEndpointConsumerSubmitQuoteSink(stream runtime.TypedSinkStreamWithResult[types.QuoteMessage, types.QuoteMessage, error], client datasinkhttp.Client, handler submitQuoteSinkHandler) (runtime.Consumer[types.QuoteMessage], error) {
	return datasinkhttp.MakeNetHTTPEndpointConsumer[SubmitQuoteSinkHandlerState, *submitquoteendpoint.SubmitQuoteEndpointRequest, *submitquoteendpoint.SubmitQuoteEndpointResponse, types.QuoteMessage, types.QuoteMessage, error](stream, client, handler)
}

// SubmitQuoteSinkHandlerState holds per-request state created by BeginRequest for each outgoing HTTP request.
// Enables safe concurrent processing — no synchronization needed between requests.
// Add fields here to carry data across BeginRequest → ConsumeMessage → HandleResponse → EndRequest.
type SubmitQuoteSinkHandlerState struct {
}

// SubmitQuoteSink
// Read the quote from the HTTP query parameter (GET) or request body (POST); return the normalized quote. The client
// sends the same data and collects the response, preserving the invocation context.
type SubmitQuoteSink struct{ url string }

// BeginRequest is called once before the outgoing HTTP request is sent.
// MUST:
//   - Prepare per-request state (auth token, trace ID, etc.) and store in SubmitQuoteSinkHandlerState
//   - Return non-nil error to abort — framework will NOT call ConsumeMessage,
//     HandleResponse, or EndRequest; release any acquired resources here.
func (ep *SubmitQuoteSink) BeginRequest(ctx context.Context, _ datasinkhttp.StreamContext[types.QuoteMessage, types.QuoteMessage, error]) (context.Context, SubmitQuoteSinkHandlerState, error) {
	return ctx, SubmitQuoteSinkHandlerState{}, nil
}

// ConsumeMessage builds the outgoing HTTP request from value types.QuoteMessage.
// Map value to *submitquoteendpoint.SubmitQuoteEndpointRequest, marshal it, call req.NewRequest to construct the request.
// The framework sends the request AFTER this method returns.
// Return non-nil error to skip the HTTP call and go directly to EndRequest.
func (ep *SubmitQuoteSink) ConsumeMessage(ctx context.Context, sc datasinkhttp.StreamContext[types.QuoteMessage, types.QuoteMessage, error], _ SubmitQuoteSinkHandlerState, value types.QuoteMessage, req *datasinkhttp.Requester) error {
	body, err := json.Marshal(value)
	if err != nil {
		return err
	}
	request, err := req.NewRequest(ctx, http.MethodPost, ep.url, bytes.NewReader(body))
	if err != nil {
		return err
	}
	request.Header.Set("Content-Type", "application/json")
	return nil
}

// HandleResponse processes the HTTP response received from the server.
// Check the status code, deserialize *submitquoteendpoint.SubmitQuoteEndpointResponse from resp.Body, map to types.QuoteMessage, push downstream.
// resp.Body is automatically closed by the framework after this method returns.
func (ep *SubmitQuoteSink) HandleResponse(ctx context.Context, sc datasinkhttp.StreamContext[types.QuoteMessage, types.QuoteMessage, error], _ SubmitQuoteSinkHandlerState, resp datasinkhttp.Response) error {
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
func (ep *SubmitQuoteSink) EndRequest(_ context.Context, _ datasinkhttp.StreamContext[types.QuoteMessage, types.QuoteMessage, error], err error, _ SubmitQuoteSinkHandlerState) {
}

// SubmitQuoteSinkDependencies contains application-owned dependencies for this maker.
type SubmitQuoteSinkDependencies struct{}

// MakeSubmitQuoteSink implements the handler for the SubmitQuoteSink HTTP sink endpoint.
// It sends outgoing HTTP requests for each message received from the stream.
// Instantiated once at application startup via its maker function.
// The returned instance has no built-in synchronization. Protect shared
// mutable state accessed by its handlers with external synchronization.
func MakeSubmitQuoteSink(ctx context.Context, cfg *runtimecfg.HttpEndpointConfig, env environment.ServiceEnvironment, _ *SubmitQuoteSinkDependencies) (*SubmitQuoteSink, error) {
	baseURL, err := cfg.Properties().StringOr("base_url", "http://127.0.0.1:8080")
	if err != nil {
		return nil, err
	}
	return &SubmitQuoteSink{url: baseURL + cfg.Path}, nil
}
