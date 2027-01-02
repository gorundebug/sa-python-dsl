package functions

import (
	"context"

	"example.com/accountsnapshots/snapshotworker/internal/types"

	"github.com/gorundebug/servicelib/runtime"
	runtimecfg "github.com/gorundebug/servicelib/runtime/config"
	"github.com/gorundebug/servicelib/runtime/environment"
	"github.com/gorundebug/servicelib/transformation"
)

var _ transformation.MapFunction[error, types.BalanceSnapshot] = (*SnapshotFailed)(nil)

type SnapshotFailed struct{}

func (f *SnapshotFailed) Map(ctx context.Context, _ runtime.Stream, value error, out runtime.Collect[types.BalanceSnapshot]) {
	out.Out(ctx, types.BalanceSnapshot{Failure: value.Error()})
}

// SnapshotFailedDependencies contains application-owned dependencies for this maker.
type SnapshotFailedDependencies struct{}

// MakeSnapshotFailed is called independently for each node at application startup.
// The returned instance has no built-in synchronization. Protect shared
// mutable state accessed by its handlers with external synchronization.
func MakeSnapshotFailed(ctx context.Context, cfg *runtimecfg.MapStreamConfig, env environment.ServiceEnvironment, _ *SnapshotFailedDependencies) (*SnapshotFailed, error) {
	return &SnapshotFailed{}, nil
}
