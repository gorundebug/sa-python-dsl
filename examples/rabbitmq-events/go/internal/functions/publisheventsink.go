package functions

import (
	"context"
	"encoding/json"
	runtimecfg "github.com/gorundebug/servicelib/runtime/config"

	"example.com/rabbitmq-events/eventprocessor/internal/types"

	datasinkrabbitmq "github.com/gorundebug/servicelib/datasink/rabbitmq"
	"github.com/gorundebug/servicelib/runtime"
	"github.com/gorundebug/servicelib/runtime/environment"
)

type publishEventSinkHandler = datasinkrabbitmq.EndpointHandler[PublishEventSinkHandlerState, types.Event, types.PublicationOutcome]

var _ publishEventSinkHandler = (*PublishEventSink)(nil)

type PublishEventSinkHandlerState struct {
}

type PublishEventSink struct{}

func (ep *PublishEventSink) OnError(ctx context.Context, stream runtime.Stream, err error) {
	if err != nil {
		stream.GetEnvironment().Log().Error(ctx, err.Error())
	}
}

func (ep *PublishEventSink) GetStreamID(ctx context.Context, value types.Event) string {
	if id, ok := runtime.StreamIdFromContext(ctx); ok {
		return id.GetID()
	}
	return value.ID
}

func (ep *PublishEventSink) BeginRequest(ctx context.Context, _ runtime.Stream) (context.Context, PublishEventSinkHandlerState, error) {
	return ctx, PublishEventSinkHandlerState{}, nil
}

func (ep *PublishEventSink) ConsumeMessage(ctx context.Context, _ runtime.Stream, _ PublishEventSinkHandlerState, value types.Event, msg *datasinkrabbitmq.SinkMessage[types.PublicationOutcome]) error {
	data, err := json.Marshal(value)
	if err != nil {
		msg.Out(ctx, types.PublicationOutcome{EventID: value.ID, Reason: err.Error()})
		return nil
	}
	msg.Message.Data = [][]byte{data}
	// Native callback can outlive EndRequest; capture only this value.
	msg.Send(ctx, func(delivery datasinkrabbitmq.Delivery, err error) types.PublicationOutcome {
		result := types.PublicationOutcome{EventID: value.ID, Accepted: err == nil && delivery.Outcome == datasinkrabbitmq.Accepted}
		if err != nil {
			result.Reason = err.Error()
		}
		if !result.Accepted && result.Reason == "" {
			result.Reason = string(delivery.Outcome)
		}
		return result
	})
	return nil
}

func (ep *PublishEventSink) EndRequest(_ context.Context, _ runtime.Stream, err error, _ PublishEventSinkHandlerState) {
}

type PublishEventSinkDependencies struct{}

func MakePublishEventSink(ctx context.Context, cfg *runtimecfg.RabbitMQEndpointConfig, env environment.ServiceEnvironment, _ *PublishEventSinkDependencies) (*PublishEventSink, error) {
	return &PublishEventSink{}, nil
}
