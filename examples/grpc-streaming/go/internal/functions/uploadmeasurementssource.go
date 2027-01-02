package functions

import (
	"context"

	"example.com/measurementstreams/measurementapi/pkg/generated/proto/measurementapi/upload"
	"example.com/measurementstreams/measurementworker/internal/types"

	datasourcegrpc "github.com/gorundebug/servicelib/datasource/grpc"
	"github.com/gorundebug/servicelib/runtime"
	runtimecfg "github.com/gorundebug/servicelib/runtime/config"
	"github.com/gorundebug/servicelib/runtime/environment"
	"github.com/gorundebug/servicelib/runtime/environment/log"
)

// UploadMeasurementsSourceType is the typed handler function for the UploadMeasurementsSource gRPC endpoint.
type UploadMeasurementsSourceType = datasourcegrpc.ClientStreamingHandler[*upload.UploadRequest, *upload.UploadResponse]

// uploadMeasurementsSourceHandler is a type alias for the EndpointHandler generic instantiation used throughout this file.
type uploadMeasurementsSourceHandler = datasourcegrpc.EndpointHandler[UploadMeasurementsSourceHandlerState, *upload.UploadRequest, *upload.UploadResponse, types.Measurement, types.Measurement, error]

var _ uploadMeasurementsSourceHandler = (*UploadMeasurementsSource)(nil)

func MakeEndpointConsumerUploadMeasurementsSource(stream runtime.TypedInputStream[types.Measurement, types.Measurement, error], handler uploadMeasurementsSourceHandler) (runtime.Consumer[types.Measurement], UploadMeasurementsSourceType, error) {
	return datasourcegrpc.MakeGRPCClientStreamingEndpointConsumer[UploadMeasurementsSourceHandlerState, *upload.UploadRequest, *upload.UploadResponse, types.Measurement, types.Measurement, error](stream, handler)
}

// UploadMeasurementsSourceHandlerState holds per-request state created by BeginRequest for each incoming gRPC request.
// Enables safe concurrent processing — no synchronization needed between requests.
// Add fields here to carry data across BeginRequest → ConsumeMessage → Eof → EndRequest.
type UploadMeasurementsSourceHandlerState = *MeasurementState

// UploadMeasurementsSource
// Sum uploaded readings and return one aggregate.
type UploadMeasurementsSource struct{}

// BeginRequest is called once per RPC, before any ConsumeMessage calls.
// It is the first line of defence: use it to enforce routing rules, apply rate limiting,
// check auth tokens, or extract trace IDs from gRPC metadata — anything that should
// gate the RPC before it enters the pipeline.
// Store whatever ConsumeMessage will need (e.g. auth context, parsed metadata) in UploadMeasurementsSourceHandlerState.
// Return non-nil error to reject the RPC immediately with a gRPC status error.
//
// IMPORTANT: if a non-nil error is returned, the framework does NOT call
// ConsumeMessage, Eof, or EndRequest. Release any acquired resources here.
func (ep *UploadMeasurementsSource) BeginRequest(ctx context.Context, _ datasourcegrpc.StreamContext[types.Measurement, types.Measurement, error]) (context.Context, UploadMeasurementsSourceHandlerState, error) {
	// Optional: if the downstream link uses a priority task pool and you need
	// per-request priority (e.g. based on customer tier or SLA level), wrap ctx:
	//   ctx = runtime.WithPriority(ctx, priority)
	// Otherwise the pool uses the priority configured in the link settings.
	return ctx, &MeasurementState{}, nil
}

// ConsumeMessage is called once per inbound gRPC message.
// Pattern: map *upload.UploadRequest → types.Measurement, emit via sc.Collect, register SetResultCallback.
// If a non-nil error is returned, Eof will NOT be called; EndRequest is called with that error.
// You MAY still write to sender before returning the error.
//
// Done() semantics:
//   - Unary: no-op; the framework waits for a reply written to sender.
//   - Client-streaming: closes the send side (no further responses); framework sends a zero
//     response via SendAndClose if sender.Send was never called.
//   - Server-streaming / bidi-streaming: stops the pipeline (no further results expected).
func (ep *UploadMeasurementsSource) ConsumeMessage(ctx context.Context, sc datasourcegrpc.StreamContext[types.Measurement, types.Measurement, error], state UploadMeasurementsSourceHandlerState, req *upload.UploadRequest, resultCtx datasourcegrpc.ResultContext[UploadMeasurementsSourceHandlerState, types.Measurement, *upload.UploadResponse, types.Measurement, error], sender datasourcegrpc.Sender[types.Measurement, *upload.UploadResponse]) (context.Context, error) {
	value := types.Measurement{ID: req.Id, Count: req.Count, Index: req.Index, Value: req.Value}
	if err := validateMeasurement(value); err != nil {
		return ctx, err
	}
	reading := value
	resultCtx.SetResultCallback(measurementKey(reading), func(ctx context.Context, sc datasourcegrpc.StreamContext[types.Measurement, types.Measurement, error], _ UploadMeasurementsSourceHandlerState, result types.Measurement, sender datasourcegrpc.Sender[types.Measurement, *upload.UploadResponse]) bool {
		state.received++
		state.aggregate.ID = result.ID
		state.aggregate.Value += result.Value
		state.aggregate.Count = state.received
		if state.received < result.Count {
			return true
		}
		result = state.aggregate
		if err := sender.Send(ctx, &upload.UploadResponse{Id: result.ID, Count: result.Count, Index: result.Index, Value: result.Value}); err != nil {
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
func (ep *UploadMeasurementsSource) GetMessageID(_ context.Context, _ datasourcegrpc.StreamContext[types.Measurement, types.Measurement, error], _ UploadMeasurementsSourceHandlerState, value types.Measurement) string {
	return measurementKey(value)
}

// Eof signals the end of the inbound message stream. Called for ALL RPC types:
//   - Unary / server-streaming: called once, immediately after the single ConsumeMessage
//   - Client-streaming / bidi: called when the client closes its send side (last Recv → io.EOF)
//
// NOT called if ConsumeMessage returned an error.
// Use it to finalise aggregation or flush buffered state before EndRequest.
func (ep *UploadMeasurementsSource) Eof(_ context.Context, _ datasourcegrpc.StreamContext[types.Measurement, types.Measurement, error], _ UploadMeasurementsSourceHandlerState) {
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
func (ep *UploadMeasurementsSource) EndRequest(_ context.Context, _ datasourcegrpc.StreamContext[types.Measurement, types.Measurement, error], err error, _ UploadMeasurementsSourceHandlerState) error {
	return err
}

// UploadMeasurementsSourceDependencies contains application-owned dependencies for this maker.
type UploadMeasurementsSourceDependencies struct{}

// MakeUploadMeasurementsSource implements the handler for the UploadMeasurementsSource gRPC source endpoint.
// It processes incoming gRPC requests and produces messages into the stream.
// Instantiated once at application startup via its maker function.
// The returned instance has no built-in synchronization. Protect shared
// mutable state accessed by its handlers with external synchronization.
func MakeUploadMeasurementsSource(ctx context.Context, cfg *runtimecfg.GrpcEndpointConfig, env environment.ServiceEnvironment, _ *UploadMeasurementsSourceDependencies) (*UploadMeasurementsSource, error) {
	return &UploadMeasurementsSource{}, nil
}
