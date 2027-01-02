package functions

import (
	"context"

	"example.com/confirmationjoins/reconciliationworker/types"

	"github.com/gorundebug/servicelib/runtime"
	runtimecfg "github.com/gorundebug/servicelib/runtime/config"
	"github.com/gorundebug/servicelib/runtime/environment"
	"github.com/gorundebug/servicelib/runtime/environment/log"
	"github.com/gorundebug/servicelib/transformation"
)

var _ transformation.MultiJoinFunction[types.ConfirmationReference, any, types.ConfirmationCount] = (*CountConfirmationTriple)(nil)

type CountConfirmationTriple struct{ logger log.Logger }

func (f *CountConfirmationTriple) MultiJoin(ctx context.Context, _ runtime.Stream, key types.ConfirmationReference, values [][]interface{}, out runtime.Collect[types.ConfirmationCount], err error) bool {
	if err != nil {
		f.logger.Error(ctx, "confirmation storage failed", log.Err(err))
		out.Out(ctx, 0)
		return true
	}
	if len(values) < 3 || len(values[0]) == 0 || len(values[1]) == 0 || len(values[2]) == 0 {
		return false
	}
	out.Out(ctx, 3)
	return true
}

// CountConfirmationTripleDependencies contains application-owned dependencies for this maker.
type CountConfirmationTripleDependencies struct{}

// MakeCountConfirmationTriple is called independently for each node at application startup.
// The returned instance has no built-in synchronization. Protect shared
// mutable state accessed by its handlers with external synchronization.
func MakeCountConfirmationTriple(ctx context.Context, cfg *runtimecfg.MultiJoinStreamConfig, env environment.ServiceEnvironment, _ *CountConfirmationTripleDependencies) (*CountConfirmationTriple, error) {
	return &CountConfirmationTriple{logger: env.Log()}, nil
}
