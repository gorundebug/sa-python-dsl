package functions

import (
	"context"

	"example.com/measurementstreams/measurementapi/pkg/generated/proto/measurementapi/exchange"
	"example.com/measurementstreams/measurementworker/internal/types"

	datasinkgrpc "github.com/gorundebug/servicelib/datasink/grpc"
	"github.com/gorundebug/servicelib/runtime"
	runtimecfg "github.com/gorundebug/servicelib/runtime/config"
	"github.com/gorundebug/servicelib/runtime/environment"
)

// exchangeMeasurementsSinkHandler is a type alias for the EndpointHandler generic instantiation used throughout this file.
type exchangeMeasurementsSinkHandler = datasinkgrpc.EndpointHandler[ExchangeMeasurementsSinkHandlerState, *exchange.ExchangeRequest, *exchange.ExchangeResponse, types.Measurement, types.Measurement, error]

var _ exchangeMeasurementsSinkHandler = (*ExchangeMeasurementsSink)(nil)

func MakeEndpointConsumerExchangeMeasurementsSink(stream runtime.TypedSinkStreamWithResult[types.Measurement, types.Measurement, error], handler exchangeMeasurementsSinkHandler, streamFactory datasinkgrpc.BidiStreamingClientFunction[*exchange.ExchangeRequest, *exchange.ExchangeResponse]) (runtime.Consumer[types.Measurement], error) {
	return datasinkgrpc.MakeGRPCBidiStreamingEndpointConsumer[ExchangeMeasurementsSinkHandlerState, *exchange.ExchangeRequest, *exchange.ExchangeResponse, types.Measurement, types.Measurement, error](stream, handler, streamFactory)
}

// ExchangeMeasurementsSinkHandlerState holds per-request state created by BeginRequest for each outgoing gRPC call.
// Enables safe concurrent processing — no synchronization needed between requests.
// Add fields here to carry data across BeginRequest → ConsumeMessage → HandleResponse → EndRequest.
type ExchangeMeasurementsSinkHandlerState = *MeasurementState

// ExchangeMeasurementsSink
// Return the processed reading corresponding to each received reading.
type ExchangeMeasurementsSink struct{}

// BeginRequest is called once per gRPC stream/call, before any ConsumeMessage.
// MUST:
//   - Attach outgoing metadata (trace ID, auth) to ctx via metadata.AppendToOutgoingContext
//   - Initialize ExchangeMeasurementsSinkHandlerState with per-stream state
//   - Return non-nil error to abort — framework will NOT call ConsumeMessage,
//     HandleResponse, or EndRequest; release any acquired resources here.
func (ep *ExchangeMeasurementsSink) BeginRequest(ctx context.Context, _ datasinkgrpc.StreamContext[types.Measurement, types.Measurement, error]) (context.Context, ExchangeMeasurementsSinkHandlerState, error) {
	return ctx, &MeasurementState{}, nil
}

// ConsumeMessage converts value types.Measurement into a gRPC request and sends it.
// Map value to *exchange.ExchangeRequest, call sender.Send. Return non-nil error to abort.
// For bidi/client-streaming: call resultCtx.Done() on the LAST message to close the send
// side and let the framework await responses. For unary/server-streaming Done() is a no-op.
func (ep *ExchangeMeasurementsSink) ConsumeMessage(ctx context.Context, _ datasinkgrpc.StreamContext[types.Measurement, types.Measurement, error], _ ExchangeMeasurementsSinkHandlerState, value types.Measurement, sender datasinkgrpc.Sender[*exchange.ExchangeRequest], resultCtx datasinkgrpc.ResultContext) error {
	if err := validateMeasurement(value); err != nil {
		return err
	}
	for index := int32(1); index <= value.Count; index++ {
		if err := sender.Send(ctx, &exchange.ExchangeRequest{Id: value.ID, Count: value.Count, Index: index, Value: index}); err != nil {
			return err
		}
	}
	resultCtx.Done()
	return nil
}

// HandleResponse is called for each response received from the gRPC server.
// For unary: called once. For server-streaming/bidi: called per response message.
// Map response to types.Measurement and push downstream via sc.Collect. Return non-nil error to abort.
//
// Thread safety: for bidi-streaming HandleResponse may be called CONCURRENTLY
// with ConsumeMessage — synchronise access to ExchangeMeasurementsSinkHandlerState accordingly.
func (ep *ExchangeMeasurementsSink) HandleResponse(ctx context.Context, sc datasinkgrpc.StreamContext[types.Measurement, types.Measurement, error], state ExchangeMeasurementsSinkHandlerState, response *exchange.ExchangeResponse) error {
	state.aggregate.ID = response.Id
	state.aggregate.Value += response.Value
	state.aggregate.Count += 1
	return nil
}

// EndRequest finalises the stream after all responses are received (or on error).
// err is the first non-nil error from any earlier stage; nil on the happy path.
// Does NOT return an error — log or record metrics here; release resources.
func (ep *ExchangeMeasurementsSink) EndRequest(ctx context.Context, sc datasinkgrpc.StreamContext[types.Measurement, types.Measurement, error], err error, state ExchangeMeasurementsSinkHandlerState) {
	if err == nil {
		sc.Collect(ctx, state.aggregate)
	}
}

// ExchangeMeasurementsSinkDependencies contains application-owned dependencies for this maker.
type ExchangeMeasurementsSinkDependencies struct{}

// MakeExchangeMeasurementsSink implements the handler for the ExchangeMeasurementsSink gRPC sink endpoint.
// It sends outgoing gRPC calls for each message received from the stream.
// Instantiated once at application startup via its maker function.
// The returned instance has no built-in synchronization. Protect shared
// mutable state accessed by its handlers with external synchronization.
func MakeExchangeMeasurementsSink(ctx context.Context, cfg *runtimecfg.GrpcEndpointConfig, env environment.ServiceEnvironment, _ *ExchangeMeasurementsSinkDependencies) (*ExchangeMeasurementsSink, error) {
	return &ExchangeMeasurementsSink{}, nil
}
