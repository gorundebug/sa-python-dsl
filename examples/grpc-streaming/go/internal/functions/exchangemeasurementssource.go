package functions

import (
	"context"

	"example.com/measurementstreams/measurementapi/pkg/generated/proto/measurementapi/exchange"
	"example.com/measurementstreams/measurementworker/internal/types"

	datasourcegrpc "github.com/gorundebug/servicelib/datasource/grpc"
	"github.com/gorundebug/servicelib/runtime"
	runtimecfg "github.com/gorundebug/servicelib/runtime/config"
	"github.com/gorundebug/servicelib/runtime/environment"
	"github.com/gorundebug/servicelib/runtime/environment/log"
)

// ExchangeMeasurementsSourceType is the typed handler function for the ExchangeMeasurementsSource gRPC endpoint.
type ExchangeMeasurementsSourceType = datasourcegrpc.BidiStreamingHandler[*exchange.ExchangeRequest, *exchange.ExchangeResponse]

// exchangeMeasurementsSourceHandler is a type alias for the EndpointHandler generic instantiation used throughout this file.
type exchangeMeasurementsSourceHandler = datasourcegrpc.EndpointHandler[ExchangeMeasurementsSourceHandlerState, *exchange.ExchangeRequest, *exchange.ExchangeResponse, types.Measurement, types.Measurement, error]

var _ exchangeMeasurementsSourceHandler = (*ExchangeMeasurementsSource)(nil)

func MakeEndpointConsumerExchangeMeasurementsSource(stream runtime.TypedInputStream[types.Measurement, types.Measurement, error], handler exchangeMeasurementsSourceHandler) (runtime.Consumer[types.Measurement], ExchangeMeasurementsSourceType, error) {
	return datasourcegrpc.MakeGRPCBidiStreamingEndpointConsumer[ExchangeMeasurementsSourceHandlerState, *exchange.ExchangeRequest, *exchange.ExchangeResponse, types.Measurement, types.Measurement, error](stream, handler)
}

// ExchangeMeasurementsSourceHandlerState holds per-request state created by BeginRequest for each incoming gRPC request.
// Enables safe concurrent processing — no synchronization needed between requests.
// Add fields here to carry data across BeginRequest → ConsumeMessage → Eof → EndRequest.
type ExchangeMeasurementsSourceHandlerState = *MeasurementState

// ExchangeMeasurementsSource
// Return the processed reading corresponding to each received reading.
type ExchangeMeasurementsSource struct{}

// BeginRequest is called once per RPC, before any ConsumeMessage calls.
// It is the first line of defence: use it to enforce routing rules, apply rate limiting,
// check auth tokens, or extract trace IDs from gRPC metadata — anything that should
// gate the RPC before it enters the pipeline.
// Store whatever ConsumeMessage will need (e.g. auth context, parsed metadata) in ExchangeMeasurementsSourceHandlerState.
// Return non-nil error to reject the RPC immediately with a gRPC status error.
//
// IMPORTANT: if a non-nil error is returned, the framework does NOT call
// ConsumeMessage, Eof, or EndRequest. Release any acquired resources here.
func (ep *ExchangeMeasurementsSource) BeginRequest(ctx context.Context, _ datasourcegrpc.StreamContext[types.Measurement, types.Measurement, error]) (context.Context, ExchangeMeasurementsSourceHandlerState, error) {
	// Optional: if the downstream link uses a priority task pool and you need
	// per-request priority (e.g. based on customer tier or SLA level), wrap ctx:
	//   ctx = runtime.WithPriority(ctx, priority)
	// Otherwise the pool uses the priority configured in the link settings.
	return ctx, &MeasurementState{}, nil
}

// ConsumeMessage is called once per inbound gRPC message.
// Pattern: map *exchange.ExchangeRequest → types.Measurement, emit via sc.Collect, register SetResultCallback.
// If a non-nil error is returned, Eof will NOT be called; EndRequest is called with that error.
// You MAY still write to sender before returning the error.
//
// Done() semantics:
//   - Unary: no-op; the framework waits for a reply written to sender.
//   - Client-streaming: closes the send side (no further responses); framework sends a zero
//     response via SendAndClose if sender.Send was never called.
//   - Server-streaming / bidi-streaming: stops the pipeline (no further results expected).
func (ep *ExchangeMeasurementsSource) ConsumeMessage(ctx context.Context, sc datasourcegrpc.StreamContext[types.Measurement, types.Measurement, error], state ExchangeMeasurementsSourceHandlerState, req *exchange.ExchangeRequest, resultCtx datasourcegrpc.ResultContext[ExchangeMeasurementsSourceHandlerState, types.Measurement, *exchange.ExchangeResponse, types.Measurement, error], sender datasourcegrpc.Sender[types.Measurement, *exchange.ExchangeResponse]) (context.Context, error) {
	value := types.Measurement{ID: req.Id, Count: req.Count, Index: req.Index, Value: req.Value}
	if err := validateMeasurement(value); err != nil {
		return ctx, err
	}
	reading := value
	resultCtx.SetResultCallback(measurementKey(reading), func(ctx context.Context, sc datasourcegrpc.StreamContext[types.Measurement, types.Measurement, error], _ ExchangeMeasurementsSourceHandlerState, result types.Measurement, sender datasourcegrpc.Sender[types.Measurement, *exchange.ExchangeResponse]) bool {
		state.received++
		if err := sender.Send(ctx, &exchange.ExchangeResponse{Id: result.ID, Count: result.Count, Index: result.Index, Value: result.Value}); err != nil {
			sc.Logger.Error(ctx, "failed to send response", log.Err(err))
			resultCtx.Done()
			return true
		}
		if state.received == result.Count {
			resultCtx.Done()
		}
		return true
	})
	sc.Collect(ctx, reading)
	return ctx, nil
}

// GetMessageID returns a stable correlation ID from types.Measurement so the framework can
// route async pipeline results back to the correct ResultContext callback.
// Return "" if this endpoint does not use async result routing.
func (ep *ExchangeMeasurementsSource) GetMessageID(_ context.Context, _ datasourcegrpc.StreamContext[types.Measurement, types.Measurement, error], _ ExchangeMeasurementsSourceHandlerState, value types.Measurement) string {
	return measurementKey(value)
}

// Eof signals the end of the inbound message stream. Called for ALL RPC types:
//   - Unary / server-streaming: called once, immediately after the single ConsumeMessage
//   - Client-streaming / bidi: called when the client closes its send side (last Recv → io.EOF)
//
// NOT called if ConsumeMessage returned an error.
// Use it to finalise aggregation or flush buffered state before EndRequest.
func (ep *ExchangeMeasurementsSource) Eof(_ context.Context, _ datasourcegrpc.StreamContext[types.Measurement, types.Measurement, error], _ ExchangeMeasurementsSourceHandlerState) {
}

// EndRequest finalises the RPC. Called in all exit paths: after Eof, after a Recv or
// ConsumeMessage error, or after context cancellation.
// Its return value is propagated as the final gRPC status to the client.
//
//   - err == nil: happy path — response was already sent via sender in SetResultCallback.
//     Use EndRequest for cleanup only. Do NOT return a non-nil error here: it would
//     override the successful response already delivered to the client.
//   - err != nil: a stage failed or the context was cancelled.
//     Return a gRPC status error to signal failure to the client.
func (ep *ExchangeMeasurementsSource) EndRequest(_ context.Context, _ datasourcegrpc.StreamContext[types.Measurement, types.Measurement, error], err error, _ ExchangeMeasurementsSourceHandlerState) error {
	return err
}

// ExchangeMeasurementsSourceDependencies contains application-owned dependencies for this maker.
type ExchangeMeasurementsSourceDependencies struct{}

// MakeExchangeMeasurementsSource implements the handler for the ExchangeMeasurementsSource gRPC source endpoint.
// It processes incoming gRPC requests and produces messages into the stream.
// Instantiated once at application startup via its maker function.
// The returned instance has no built-in synchronization. Protect shared
// mutable state accessed by its handlers with external synchronization.
func MakeExchangeMeasurementsSource(ctx context.Context, cfg *runtimecfg.GrpcEndpointConfig, env environment.ServiceEnvironment, _ *ExchangeMeasurementsSourceDependencies) (*ExchangeMeasurementsSource, error) {
	return &ExchangeMeasurementsSource{}, nil
}
