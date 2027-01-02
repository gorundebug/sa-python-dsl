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

var _ transformation.JoinFunction[types.ConfirmationReference, types.ConfirmationReference, types.ConfirmationReference, types.ConfirmationCount] = (*CountConfirmationPair)(nil)

type CountConfirmationPair struct{ logger log.Logger }

func (f *CountConfirmationPair) Join(ctx context.Context, _ runtime.Stream, key types.ConfirmationReference, leftValue []types.ConfirmationReference, rightValue []types.ConfirmationReference, out runtime.Collect[types.ConfirmationCount], err error) bool {
	if err != nil {
		f.logger.Error(ctx, "confirmation storage failed", log.Err(err))
		out.Out(ctx, 0)
		return true
	}
	var count types.ConfirmationCount
	if len(leftValue) > 0 {
		count++
	}
	if len(rightValue) > 0 {
		count++
	}
	out.Out(ctx, count)
	return count == 2
}

// CountConfirmationPairDependencies contains application-owned dependencies for this maker.
type CountConfirmationPairDependencies struct{}

// MakeCountConfirmationPair is called independently for each node at application startup.
// The returned instance has no built-in synchronization. Protect shared
// mutable state accessed by its handlers with external synchronization.
func MakeCountConfirmationPair(ctx context.Context, cfg *runtimecfg.JoinStreamConfig, env environment.ServiceEnvironment, _ *CountConfirmationPairDependencies) (*CountConfirmationPair, error) {
	return &CountConfirmationPair{logger: env.Log()}, nil
}
