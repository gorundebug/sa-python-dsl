package functions

import (
	"context"

	"example.com/measurementstreams/measurementapi/pkg/generated/proto/measurementapi/download"
	"example.com/measurementstreams/measurementworker/internal/types"

	datasinkgrpc "github.com/gorundebug/servicelib/datasink/grpc"
	"github.com/gorundebug/servicelib/runtime"
	runtimecfg "github.com/gorundebug/servicelib/runtime/config"
	"github.com/gorundebug/servicelib/runtime/environment"
)

// downloadMeasurementsSinkHandler is a type alias for the EndpointHandler generic instantiation used throughout this file.
type downloadMeasurementsSinkHandler = datasinkgrpc.EndpointHandler[DownloadMeasurementsSinkHandlerState, *download.DownloadRequest, *download.DownloadResponse, types.Measurement, types.Measurement, error]

var _ downloadMeasurementsSinkHandler = (*DownloadMeasurementsSink)(nil)

func MakeEndpointConsumerDownloadMeasurementsSink(stream runtime.TypedSinkStreamWithResult[types.Measurement, types.Measurement, error], handler downloadMeasurementsSinkHandler, callFn datasinkgrpc.ServerStreamingClientFunction[*download.DownloadRequest, *download.DownloadResponse]) (runtime.Consumer[types.Measurement], error) {
	return datasinkgrpc.MakeGRPCServerStreamingEndpointConsumer[DownloadMeasurementsSinkHandlerState, *download.DownloadRequest, *download.DownloadResponse, types.Measurement, types.Measurement, error](stream, handler, callFn)
}

// DownloadMeasurementsSinkHandlerState holds per-request state created by BeginRequest for each outgoing gRPC call.
// Enables safe concurrent processing — no synchronization needed between requests.
// Add fields here to carry data across BeginRequest → ConsumeMessage → HandleResponse → EndRequest.
type DownloadMeasurementsSinkHandlerState = *MeasurementState

// DownloadMeasurementsSink
// Return one reading for each requested sequence position.
type DownloadMeasurementsSink struct{}

// BeginRequest is called once per gRPC stream/call, before any ConsumeMessage.
// MUST:
//   - Attach outgoing metadata (trace ID, auth) to ctx via metadata.AppendToOutgoingContext
//   - Initialize DownloadMeasurementsSinkHandlerState with per-stream state
//   - Return non-nil error to abort — framework will NOT call ConsumeMessage,
//     HandleResponse, or EndRequest; release any acquired resources here.
func (ep *DownloadMeasurementsSink) BeginRequest(ctx context.Context, _ datasinkgrpc.StreamContext[types.Measurement, types.Measurement, error]) (context.Context, DownloadMeasurementsSinkHandlerState, error) {
	return ctx, &MeasurementState{}, nil
}

// ConsumeMessage converts value types.Measurement into a gRPC request and sends it.
// Map value to *download.DownloadRequest, call sender.Send. Return non-nil error to abort.
// For bidi/client-streaming: call resultCtx.Done() on the LAST message to close the send
// side and let the framework await responses. For unary/server-streaming Done() is a no-op.
func (ep *DownloadMeasurementsSink) ConsumeMessage(ctx context.Context, _ datasinkgrpc.StreamContext[types.Measurement, types.Measurement, error], _ DownloadMeasurementsSinkHandlerState, value types.Measurement, sender datasinkgrpc.Sender[*download.DownloadRequest], resultCtx datasinkgrpc.ResultContext) error {
	if err := validateMeasurement(value); err != nil {
		return err
	}
	if err := sender.Send(ctx, &download.DownloadRequest{Id: value.ID, Count: value.Count}); err != nil {
		return err
	}
	resultCtx.Done()
	return nil
}

// HandleResponse is called for each response received from the gRPC server.
// For unary: called once. For server-streaming/bidi: called per response message.
// Map response to types.Measurement and push downstream via sc.Collect. Return non-nil error to abort.
//
// Thread safety: for bidi-streaming HandleResponse may be called CONCURRENTLY
// with ConsumeMessage — synchronise access to DownloadMeasurementsSinkHandlerState accordingly.
func (ep *DownloadMeasurementsSink) HandleResponse(ctx context.Context, sc datasinkgrpc.StreamContext[types.Measurement, types.Measurement, error], state DownloadMeasurementsSinkHandlerState, response *download.DownloadResponse) error {
	state.aggregate.ID = response.Id
	state.aggregate.Value += response.Value
	state.aggregate.Count += 1
	return nil
}

// EndRequest finalises the stream after all responses are received (or on error).
// err is the first non-nil error from any earlier stage; nil on the happy path.
// Does NOT return an error — log or record metrics here; release resources.
func (ep *DownloadMeasurementsSink) EndRequest(ctx context.Context, sc datasinkgrpc.StreamContext[types.Measurement, types.Measurement, error], err error, state DownloadMeasurementsSinkHandlerState) {
	if err == nil {
		sc.Collect(ctx, state.aggregate)
	}
}

// DownloadMeasurementsSinkDependencies contains application-owned dependencies for this maker.
type DownloadMeasurementsSinkDependencies struct{}

// MakeDownloadMeasurementsSink implements the handler for the DownloadMeasurementsSink gRPC sink endpoint.
// It sends outgoing gRPC calls for each message received from the stream.
// Instantiated once at application startup via its maker function.
// The returned instance has no built-in synchronization. Protect shared
// mutable state accessed by its handlers with external synchronization.
func MakeDownloadMeasurementsSink(ctx context.Context, cfg *runtimecfg.GrpcEndpointConfig, env environment.ServiceEnvironment, _ *DownloadMeasurementsSinkDependencies) (*DownloadMeasurementsSink, error) {
	return &DownloadMeasurementsSink{}, nil
}
