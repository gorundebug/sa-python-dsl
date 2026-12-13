package functions

import (
	"context"
	runtimecfg "github.com/gorundebug/servicelib/runtime/config"
	"strings"

	"example.com/redis-streams-events/eventprocessor/internal/types"

	"github.com/gorundebug/servicelib/runtime"
	"github.com/gorundebug/servicelib/runtime/environment"
	"github.com/gorundebug/servicelib/transformation"
)

var _ transformation.MapFunction[types.Event, types.Event] = (*NormalizeEvent)(nil)

// NormalizeEvent
type NormalizeEvent struct{}

func (f *NormalizeEvent) Map(ctx context.Context, _ runtime.Stream, value types.Event, out runtime.Collect[types.Event]) {
	value.Value = strings.ToUpper(strings.TrimSpace(value.Value))
	out.Out(ctx, value)
}

// MakeNormalizeEvent creates a separate instance for each node at application startup.
// Fields of this struct are not protected by any synchronization — do not use
// shared mutable state here without external synchronization.
type NormalizeEventDependencies struct{}

func MakeNormalizeEvent(ctx context.Context, cfg *runtimecfg.MapStreamConfig, env environment.ServiceEnvironment, _ *NormalizeEventDependencies) (*NormalizeEvent, error) {
	return &NormalizeEvent{}, nil
}
