package functions

import (
	"context"
	"encoding/json"
	"fmt"
	"net/http"
	"regexp"

	"example.com/quotehttp/quoteapi/pkg/generated/openapi/quoteapi/submitquoteclientendpoint"
	"example.com/quotehttp/quoteworker/internal/types"

	datasourcehttp "github.com/gorundebug/servicelib/datasource/http"
	"github.com/gorundebug/servicelib/runtime"
	runtimecfg "github.com/gorundebug/servicelib/runtime/config"
	"github.com/gorundebug/servicelib/runtime/environment"
	"github.com/gorundebug/servicelib/runtime/environment/log"
)

// SubmitQuoteClientSourceType is the typed handler function for the SubmitQuoteClientSource HTTP endpoint.
type SubmitQuoteClientSourceType = datasourcehttp.HTTPHandler

// submitQuoteClientSourceHandler is a type alias for the EndpointHandler generic instantiation used throughout this file.
type submitQuoteClientSourceHandler = datasourcehttp.EndpointHandler[SubmitQuoteClientSourceHandlerState, *submitquoteclientendpoint.SubmitQuoteClientEndpointRequest, *submitquoteclientendpoint.SubmitQuoteClientEndpointResponse, types.QuoteMessage, types.QuoteMessage, error]

var _ submitQuoteClientSourceHandler = (*SubmitQuoteClientSource)(nil)

func MakeEndpointConsumerSubmitQuoteClientSource(stream runtime.TypedInputStream[types.QuoteMessage, types.QuoteMessage, error], handler submitQuoteClientSourceHandler) (runtime.Consumer[types.QuoteMessage], SubmitQuoteClientSourceType, error) {
	return datasourcehttp.MakeNetHTTPEndpointConsumer[SubmitQuoteClientSourceHandlerState, *submitquoteclientendpoint.SubmitQuoteClientEndpointRequest, *submitquoteclientendpoint.SubmitQuoteClientEndpointResponse, types.QuoteMessage, types.QuoteMessage, error](stream, handler)
}

// SubmitQuoteClientSourceHandlerState holds per-request state created by BeginRequest for each incoming HTTP request.
// Enables safe concurrent processing — no synchronization needed between requests.
// Add fields here to carry data across BeginRequest → ConsumeMessage → EndRequest.
type SubmitQuoteClientSourceHandlerState struct {
}

// SubmitQuoteClientSource
// Read the quote from the HTTP query parameter (GET) or request body (POST); return the normalized quote. The client
// sends the same data and collects the response, preserving the invocation context.
type SubmitQuoteClientSource struct{}

// BeginRequest is called once per HTTP request, before ConsumeMessage.
// It is the first line of defence: use it to enforce routing rules, validate
// the request type, apply rate limiting, check auth tokens, or extract trace IDs
// from headers — anything that should gate the request before it enters the pipeline.
// Store whatever ConsumeMessage will need (e.g. auth context, parsed headers) in SubmitQuoteClientSourceHandlerState.
// Return non-nil error to reject the request immediately.
//
// IMPORTANT: if a non-nil error is returned, the framework does NOT call
// ConsumeMessage or EndRequest. You MUST write the error HTTP response to
// data.Writer yourself before returning the error, and release any acquired resources.
func (ep *SubmitQuoteClientSource) BeginRequest(ctx context.Context, _ datasourcehttp.StreamContext[types.QuoteMessage, types.QuoteMessage, error], data datasourcehttp.HandlerData) (context.Context, SubmitQuoteClientSourceHandlerState, error) {
	// Optional: if the downstream link uses a priority task pool and you need
	// per-request priority (e.g. based on customer tier or SLA level), wrap ctx:
	//   ctx = runtime.WithPriority(ctx, priority)
	// Otherwise the pool uses the priority configured in the link settings.
	return ctx, SubmitQuoteClientSourceHandlerState{}, nil
}

// ConsumeMessage is called once per HTTP request to push messages into the pipeline.
// Pattern: map *submitquoteclientendpoint.SubmitQuoteClientEndpointRequest → types.QuoteMessage, emit via sc.Collect, register SetResultCallback.
// If a non-nil error is returned, EndRequest is called with that error.
func (ep *SubmitQuoteClientSource) ConsumeMessage(ctx context.Context, sc datasourcehttp.StreamContext[types.QuoteMessage, types.QuoteMessage, error], _ SubmitQuoteClientSourceHandlerState, data datasourcehttp.HandlerData, resultCtx datasourcehttp.ResultContext[SubmitQuoteClientSourceHandlerState, *submitquoteclientendpoint.SubmitQuoteClientEndpointRequest, *submitquoteclientendpoint.SubmitQuoteClientEndpointResponse, types.QuoteMessage, types.QuoteMessage, error]) error {
	var value types.QuoteMessage
	if err := json.NewDecoder(data.Request.Body).Decode(&value); err != nil {
		http.Error(data.Writer, "invalid JSON body", http.StatusBadRequest)
		return err
	}
	if !regexp.MustCompile(`^[A-Za-z0-9]+$`).MatchString(value.ID) {
		http.Error(data.Writer, "invalid quote identifier", http.StatusBadRequest)
		return fmt.Errorf("invalid quote identifier")
	}
	id := value.ID
	resultCtx.SetResultCallback(id, func(ctx context.Context, sc datasourcehttp.StreamContext[types.QuoteMessage, types.QuoteMessage, error], _ SubmitQuoteClientSourceHandlerState, result types.QuoteMessage, data datasourcehttp.HandlerData) bool {
		b, err := json.Marshal(result)
		if err != nil {
			sc.Logger.Error(ctx, "failed to marshal response", log.Err(err))
			http.Error(data.Writer, "internal server error", http.StatusInternalServerError)
			// Done signals the HTTP handler to finish and release the connection.
			resultCtx.Done()
			return true // deregister callback — no more results expected
		}
		data.Writer.Header().Set("Content-Type", "application/json")
		data.Writer.WriteHeader(http.StatusOK)
		if _, err := data.Writer.Write(b); err != nil {
			sc.Logger.Error(ctx, "failed to write response", log.Err(err))
		}
		// Done signals the HTTP handler to finish and release the connection.
		// Call it after writing the full response to the client (or on error).
		resultCtx.Done()
		// Return true to deregister this callback — no more results are expected for this request.
		// Return false if the pipeline may emit additional results that this callback should handle.
		return true
	})
	sc.Collect(ctx, value)
	return nil
}

// GetMessageID returns a stable correlation ID from types.QuoteMessage so the framework can
// route async pipeline results back to the correct ResultContext callback.
// Return "" if this endpoint does not use async result routing (SetResultCallback).
func (ep *SubmitQuoteClientSource) GetMessageID(_ context.Context, _ datasourcehttp.StreamContext[types.QuoteMessage, types.QuoteMessage, error], _ SubmitQuoteClientSourceHandlerState, value types.QuoteMessage) string {
	return value.ID
}

// EndRequest finalises the HTTP request. Called in all exit paths: after Done() is signalled,
// after a ConsumeMessage error, or after context cancellation.
//
//   - err == nil: happy path — response was already written inside SetResultCallback.
//     Use EndRequest for cleanup and resource release only; do NOT write to data.Writer again.
//   - err != nil: ConsumeMessage failed. It already wrote an error response to
//     data.Writer — do NOT write again. Use EndRequest only for cleanup and
//     resource release (cancel context, close connections, log outcome).
func (ep *SubmitQuoteClientSource) EndRequest(_ context.Context, _ datasourcehttp.StreamContext[types.QuoteMessage, types.QuoteMessage, error], err error, _ SubmitQuoteClientSourceHandlerState, data datasourcehttp.HandlerData) {
}

// SubmitQuoteClientSourceDependencies contains application-owned dependencies for this maker.
type SubmitQuoteClientSourceDependencies struct{}

// MakeSubmitQuoteClientSource implements the handler for the SubmitQuoteClientSource HTTP source endpoint.
// It processes incoming HTTP requests and produces messages into the stream.
// Instantiated once at application startup via its maker function.
// The returned instance has no built-in synchronization. Protect shared
// mutable state accessed by its handlers with external synchronization.
func MakeSubmitQuoteClientSource(ctx context.Context, cfg *runtimecfg.HttpEndpointConfig, env environment.ServiceEnvironment, _ *SubmitQuoteClientSourceDependencies) (*SubmitQuoteClientSource, error) {
	return &SubmitQuoteClientSource{}, nil
}
