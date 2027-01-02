package functions

import (
	"context"

	"example.com/measurementstreams/measurementworker/internal/types"

	"github.com/gorundebug/servicelib/runtime"
	runtimecfg "github.com/gorundebug/servicelib/runtime/config"
	"github.com/gorundebug/servicelib/runtime/environment"
	"github.com/gorundebug/servicelib/transformation"
)

var _ transformation.MapFunction[types.Measurement, types.Measurement] = (*CalibrateReading)(nil)

type CalibrateReading struct{}

func (f *CalibrateReading) Map(ctx context.Context, _ runtime.Stream, value types.Measurement, out runtime.Collect[types.Measurement]) {
	value.Value++
	out.Out(ctx, value)
}

// CalibrateReadingDependencies contains application-owned dependencies for this maker.
type CalibrateReadingDependencies struct{}

// MakeCalibrateReading is called independently for each node at application startup.
// The returned instance has no built-in synchronization. Protect shared
// mutable state accessed by its handlers with external synchronization.
func MakeCalibrateReading(ctx context.Context, cfg *runtimecfg.MapStreamConfig, env environment.ServiceEnvironment, _ *CalibrateReadingDependencies) (*CalibrateReading, error) {
	return &CalibrateReading{}, nil
}
