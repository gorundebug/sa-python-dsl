package functions

import (
	"context"

	"example.com/measurementstreams/measurementapi/pkg/generated/proto/measurementapi/download"
	"example.com/measurementstreams/measurementworker/internal/types"

	datasourcegrpc "github.com/gorundebug/servicelib/datasource/grpc"
	"github.com/gorundebug/servicelib/runtime"
	runtimecfg "github.com/gorundebug/servicelib/runtime/config"
	"github.com/gorundebug/servicelib/runtime/environment"
	"github.com/gorundebug/servicelib/runtime/environment/log"
)

// DownloadMeasurementsSourceType is the typed handler function for the DownloadMeasurementsSource gRPC endpoint.
type DownloadMeasurementsSourceType = datasourcegrpc.ServerStreamingHandler[*download.DownloadRequest, *download.DownloadResponse]

// downloadMeasurementsSourceHandler is a type alias for the EndpointHandler generic instantiation used throughout this file.
type downloadMeasurementsSourceHandler = datasourcegrpc.EndpointHandler[DownloadMeasurementsSourceHandlerState, *download.DownloadRequest, *download.DownloadResponse, types.Measurement, types.Measurement, error]

var _ downloadMeasurementsSourceHandler = (*DownloadMeasurementsSource)(nil)

func MakeEndpointConsumerDownloadMeasurementsSource(stream runtime.TypedInputStream[types.Measurement, types.Measurement, error], handler downloadMeasurementsSourceHandler) (runtime.Consumer[types.Measurement], DownloadMeasurementsSourceType, error) {
	return datasourcegrpc.MakeGRPCServerStreamingEndpointConsumer[DownloadMeasurementsSourceHandlerState, *download.DownloadRequest, *download.DownloadResponse, types.Measurement, types.Measurement, error](stream, handler)
}

// DownloadMeasurementsSourceHandlerState holds per-request state created by BeginRequest for each incoming gRPC request.
// Enables safe concurrent processing — no synchronization needed between requests.
// Add fields here to carry data across BeginRequest → ConsumeMessage → Eof → EndRequest.
type DownloadMeasurementsSourceHandlerState = *MeasurementState

// DownloadMeasurementsSource
// Return one reading for each requested sequence position.
type DownloadMeasurementsSource struct{}

// BeginRequest is called once per RPC, before any ConsumeMessage calls.
// It is the first line of defence: use it to enforce routing rules, apply rate limiting,
// check auth tokens, or extract trace IDs from gRPC metadata — anything that should
// gate the RPC before it enters the pipeline.
// Store whatever ConsumeMessage will need (e.g. auth context, parsed metadata) in DownloadMeasurementsSourceHandlerState.
// Return non-nil error to reject the RPC immediately with a gRPC status error.
//
// IMPORTANT: if a non-nil error is returned, the framework does NOT call
// ConsumeMessage, Eof, or EndRequest. Release any acquired resources here.
func (ep *DownloadMeasurementsSource) BeginRequest(ctx context.Context, _ datasourcegrpc.StreamContext[types.Measurement, types.Measurement, error]) (context.Context, DownloadMeasurementsSourceHandlerState, error) {
	// Optional: if the downstream link uses a priority task pool and you need
	// per-request priority (e.g. based on customer tier or SLA level), wrap ctx:
	//   ctx = runtime.WithPriority(ctx, priority)
	// Otherwise the pool uses the priority configured in the link settings.
	return ctx, &MeasurementState{}, nil
}

// ConsumeMessage is called once per inbound gRPC message.
// Pattern: map *download.DownloadRequest → types.Measurement, emit via sc.Collect, register SetResultCallback.
// If a non-nil error is returned, Eof will NOT be called; EndRequest is called with that error.
// You MAY still write to sender before returning the error.
//
// Done() semantics:
//   - Unary: no-op; the framework waits for a reply written to sender.
//   - Client-streaming: closes the send side (no further responses); framework sends a zero
//     response via SendAndClose if sender.Send was never called.
//   - Server-streaming / bidi-streaming: stops the pipeline (no further results expected).
func (ep *DownloadMeasurementsSource) ConsumeMessage(ctx context.Context, sc datasourcegrpc.StreamContext[types.Measurement, types.Measurement, error], state DownloadMeasurementsSourceHandlerState, req *download.DownloadRequest, resultCtx datasourcegrpc.ResultContext[DownloadMeasurementsSourceHandlerState, types.Measurement, *download.DownloadResponse, types.Measurement, error], sender datasourcegrpc.Sender[types.Measurement, *download.DownloadResponse]) (context.Context, error) {
	value := types.Measurement{ID: req.Id, Count: req.Count, Index: req.Index, Value: req.Value}
	if err := validateMeasurement(value); err != nil {
		return ctx, err
	}
	for index := int32(1); index <= value.Count; index++ {
		reading := types.Measurement{ID: value.ID, Count: value.Count, Index: index, Value: index}
		resultCtx.SetResultCallback(measurementKey(reading), func(ctx context.Context, sc datasourcegrpc.StreamContext[types.Measurement, types.Measurement, error], _ DownloadMeasurementsSourceHandlerState, result types.Measurement, sender datasourcegrpc.Sender[types.Measurement, *download.DownloadResponse]) bool {
			state.received++
			if err := sender.Send(ctx, &download.DownloadResponse{Id: result.ID, Count: result.Count, Index: result.Index, Value: result.Value}); err != nil {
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
	}
	return ctx, nil
}

// GetMessageID returns a stable correlation ID from types.Measurement so the framework can
// route async pipeline results back to the correct ResultContext callback.
// Return "" if this endpoint does not use async result routing.
func (ep *DownloadMeasurementsSource) GetMessageID(_ context.Context, _ datasourcegrpc.StreamContext[types.Measurement, types.Measurement, error], _ DownloadMeasurementsSourceHandlerState, value types.Measurement) string {
	return measurementKey(value)
}

// Eof signals the end of the inbound message stream. Called for ALL RPC types:
//   - Unary / server-streaming: called once, immediately after the single ConsumeMessage
//   - Client-streaming / bidi: called when the client closes its send side (last Recv → io.EOF)
//
// NOT called if ConsumeMessage returned an error.
// Use it to finalise aggregation or flush buffered state before EndRequest.
func (ep *DownloadMeasurementsSource) Eof(_ context.Context, _ datasourcegrpc.StreamContext[types.Measurement, types.Measurement, error], _ DownloadMeasurementsSourceHandlerState) {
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
func (ep *DownloadMeasurementsSource) EndRequest(_ context.Context, _ datasourcegrpc.StreamContext[types.Measurement, types.Measurement, error], err error, _ DownloadMeasurementsSourceHandlerState) error {
	return err
}

// DownloadMeasurementsSourceDependencies contains application-owned dependencies for this maker.
type DownloadMeasurementsSourceDependencies struct{}

// MakeDownloadMeasurementsSource implements the handler for the DownloadMeasurementsSource gRPC source endpoint.
// It processes incoming gRPC requests and produces messages into the stream.
// Instantiated once at application startup via its maker function.
// The returned instance has no built-in synchronization. Protect shared
// mutable state accessed by its handlers with external synchronization.
func MakeDownloadMeasurementsSource(ctx context.Context, cfg *runtimecfg.GrpcEndpointConfig, env environment.ServiceEnvironment, _ *DownloadMeasurementsSourceDependencies) (*DownloadMeasurementsSource, error) {
	return &DownloadMeasurementsSource{}, nil
}
