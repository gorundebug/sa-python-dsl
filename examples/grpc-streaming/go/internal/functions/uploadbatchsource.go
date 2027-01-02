package functions

import (
	"context"

	"example.com/measurementstreams/measurementapi/pkg/generated/proto/measurementapi/uploadbatch"
	"example.com/measurementstreams/measurementworker/internal/types"

	datasourcegrpc "github.com/gorundebug/servicelib/datasource/grpc"
	"github.com/gorundebug/servicelib/runtime"
	runtimecfg "github.com/gorundebug/servicelib/runtime/config"
	"github.com/gorundebug/servicelib/runtime/environment"
	"github.com/gorundebug/servicelib/runtime/environment/log"
)

// UploadBatchSourceType is the typed handler function for the UploadBatchSource gRPC endpoint.
type UploadBatchSourceType = datasourcegrpc.UnaryHandler[*uploadbatch.UploadBatchRequest, *uploadbatch.UploadBatchResponse]

// uploadBatchSourceHandler is a type alias for the EndpointHandler generic instantiation used throughout this file.
type uploadBatchSourceHandler = datasourcegrpc.EndpointHandler[UploadBatchSourceHandlerState, *uploadbatch.UploadBatchRequest, *uploadbatch.UploadBatchResponse, types.Measurement, types.Measurement, error]

var _ uploadBatchSourceHandler = (*UploadBatchSource)(nil)

func MakeEndpointConsumerUploadBatchSource(stream runtime.TypedInputStream[types.Measurement, types.Measurement, error], handler uploadBatchSourceHandler) (runtime.Consumer[types.Measurement], UploadBatchSourceType, error) {
	return datasourcegrpc.MakeGRPCNoStreamingEndpointConsumer[UploadBatchSourceHandlerState, *uploadbatch.UploadBatchRequest, *uploadbatch.UploadBatchResponse, types.Measurement, types.Measurement, error](stream, handler)
}

// UploadBatchSourceHandlerState holds per-request state created by BeginRequest for each incoming gRPC request.
// Enables safe concurrent processing — no synchronization needed between requests.
// Add fields here to carry data across BeginRequest → ConsumeMessage → Eof → EndRequest.
type UploadBatchSourceHandlerState = *MeasurementState

// UploadBatchSource
// Request a sequence of readings through the streaming client and return the aggregate result.
type UploadBatchSource struct{}

// BeginRequest is called once per RPC, before any ConsumeMessage calls.
// It is the first line of defence: use it to enforce routing rules, apply rate limiting,
// check auth tokens, or extract trace IDs from gRPC metadata — anything that should
// gate the RPC before it enters the pipeline.
// Store whatever ConsumeMessage will need (e.g. auth context, parsed metadata) in UploadBatchSourceHandlerState.
// Return non-nil error to reject the RPC immediately with a gRPC status error.
//
// IMPORTANT: if a non-nil error is returned, the framework does NOT call
// ConsumeMessage, Eof, or EndRequest. Release any acquired resources here.
func (ep *UploadBatchSource) BeginRequest(ctx context.Context, _ datasourcegrpc.StreamContext[types.Measurement, types.Measurement, error]) (context.Context, UploadBatchSourceHandlerState, error) {
	// Optional: if the downstream link uses a priority task pool and you need
	// per-request priority (e.g. based on customer tier or SLA level), wrap ctx:
	//   ctx = runtime.WithPriority(ctx, priority)
	// Otherwise the pool uses the priority configured in the link settings.
	return ctx, &MeasurementState{}, nil
}

// ConsumeMessage is called once per inbound gRPC message.
// Pattern: map *uploadbatch.UploadBatchRequest → types.Measurement, emit via sc.Collect, register SetResultCallback.
// If a non-nil error is returned, Eof will NOT be called; EndRequest is called with that error.
// You MAY still write to sender before returning the error.
//
// Done() semantics:
//   - Unary: no-op; the framework waits for a reply written to sender.
//   - Client-streaming: closes the send side (no further responses); framework sends a zero
//     response via SendAndClose if sender.Send was never called.
//   - Server-streaming / bidi-streaming: stops the pipeline (no further results expected).
func (ep *UploadBatchSource) ConsumeMessage(ctx context.Context, sc datasourcegrpc.StreamContext[types.Measurement, types.Measurement, error], state UploadBatchSourceHandlerState, req *uploadbatch.UploadBatchRequest, resultCtx datasourcegrpc.ResultContext[UploadBatchSourceHandlerState, types.Measurement, *uploadbatch.UploadBatchResponse, types.Measurement, error], sender datasourcegrpc.Sender[types.Measurement, *uploadbatch.UploadBatchResponse]) (context.Context, error) {
	value := types.Measurement{ID: req.Id, Count: req.Count, Index: req.Index, Value: req.Value}
	if err := validateMeasurement(value); err != nil {
		return ctx, err
	}
	reading := value
	resultCtx.SetResultCallback(measurementKey(reading), func(ctx context.Context, sc datasourcegrpc.StreamContext[types.Measurement, types.Measurement, error], _ UploadBatchSourceHandlerState, result types.Measurement, sender datasourcegrpc.Sender[types.Measurement, *uploadbatch.UploadBatchResponse]) bool {
		if err := sender.Send(ctx, &uploadbatch.UploadBatchResponse{Id: result.ID, Count: result.Count, Index: result.Index, Value: result.Value}); err != nil {
			sc.Logger.Error(ctx, "failed to send response", log.Err(err))
		}
		resultCtx.Done()
		return true
	})
	sc.Collect(ctx, reading)
	return ctx, nil
}

// GetMessageID returns a stable correlation ID from types.Measurement so the framework can
// route async pipeline results back to the correct ResultContext callback.
// Return "" if this endpoint does not use async result routing.
func (ep *UploadBatchSource) GetMessageID(_ context.Context, _ datasourcegrpc.StreamContext[types.Measurement, types.Measurement, error], _ UploadBatchSourceHandlerState, value types.Measurement) string {
	return measurementKey(value)
}

// Eof signals the end of the inbound message stream. Called for ALL RPC types:
//   - Unary / server-streaming: called once, immediately after the single ConsumeMessage
//   - Client-streaming / bidi: called when the client closes its send side (last Recv → io.EOF)
//
// NOT called if ConsumeMessage returned an error.
// Use it to finalise aggregation or flush buffered state before EndRequest.
func (ep *UploadBatchSource) Eof(_ context.Context, _ datasourcegrpc.StreamContext[types.Measurement, types.Measurement, error], _ UploadBatchSourceHandlerState) {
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
func (ep *UploadBatchSource) EndRequest(_ context.Context, _ datasourcegrpc.StreamContext[types.Measurement, types.Measurement, error], err error, _ UploadBatchSourceHandlerState) error {
	return err
}

// UploadBatchSourceDependencies contains application-owned dependencies for this maker.
type UploadBatchSourceDependencies struct{}

// MakeUploadBatchSource implements the handler for the UploadBatchSource gRPC source endpoint.
// It processes incoming gRPC requests and produces messages into the stream.
// Instantiated once at application startup via its maker function.
// The returned instance has no built-in synchronization. Protect shared
// mutable state accessed by its handlers with external synchronization.
func MakeUploadBatchSource(ctx context.Context, cfg *runtimecfg.GrpcEndpointConfig, env environment.ServiceEnvironment, _ *UploadBatchSourceDependencies) (*UploadBatchSource, error) {
	return &UploadBatchSource{}, nil
}
