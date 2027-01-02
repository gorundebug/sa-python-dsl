package functions

import (
	"context"

	"example.com/confirmationjoins/reconciliationworker/types"

	"github.com/gorundebug/servicelib/runtime"
	runtimecfg "github.com/gorundebug/servicelib/runtime/config"
	"github.com/gorundebug/servicelib/runtime/datastruct"
	"github.com/gorundebug/servicelib/runtime/environment"
	"github.com/gorundebug/servicelib/transformation"
)

var _ transformation.KeyByFunction[types.ConfirmationReference, types.ConfirmationReference, types.ConfirmationReference] = (*CorrelateConfirmation)(nil)

type CorrelateConfirmation struct{}

func (f *CorrelateConfirmation) KeyBy(ctx context.Context, _ runtime.Stream, value types.ConfirmationReference, out runtime.Collect[datastruct.KeyValue[types.ConfirmationReference, types.ConfirmationReference]]) {
	out.Out(ctx, datastruct.KeyValue[types.ConfirmationReference, types.ConfirmationReference]{Key: value, Value: value})
}

// CorrelateConfirmationDependencies contains application-owned dependencies for this maker.
type CorrelateConfirmationDependencies struct{}

// MakeCorrelateConfirmation is called independently for each node at application startup.
// The returned instance has no built-in synchronization. Protect shared
// mutable state accessed by its handlers with external synchronization.
func MakeCorrelateConfirmation(ctx context.Context, cfg *runtimecfg.KeyByStreamConfig, env environment.ServiceEnvironment, _ *CorrelateConfirmationDependencies) (*CorrelateConfirmation, error) {
	return &CorrelateConfirmation{}, nil
}
