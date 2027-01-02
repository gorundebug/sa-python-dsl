package functions

import (
	"context"

	"example.com/supplierquotes/quoteworker/types"

	"github.com/gorundebug/servicelib/runtime"
	runtimecfg "github.com/gorundebug/servicelib/runtime/config"
	"github.com/gorundebug/servicelib/runtime/environment"
)

var _ FindAcceptablePriceFunction = (*FindAcceptablePrice)(nil)

type FindAcceptablePrice struct{}

// Done tells whether the calls that have not finished are no longer needed.
func (f *FindAcceptablePrice) Done(_ context.Context, in types.Price, results *FindAcceptablePriceResults) bool {
	return (results.Primary.OK() && results.Primary.Value > 0 && results.Primary.Value <= in) ||
		(results.Secondary.OK() && results.Secondary.Value > 0 && results.Secondary.Value <= in)
}

func (f *FindAcceptablePrice) Results(ctx context.Context, in types.Price, results *FindAcceptablePriceResults, out runtime.Collect[types.Price]) {
	var best types.Price
	for _, offer := range []runtime.CallResult[types.Price]{results.Primary, results.Secondary} {
		if offer.OK() && offer.Value > 0 && offer.Value <= in && (best == 0 || offer.Value < best) {
			best = offer.Value
		}
	}
	out.Out(ctx, best)
}

// FindAcceptablePriceDependencies contains application-owned dependencies for this maker.
type FindAcceptablePriceDependencies struct{}

// MakeFindAcceptablePrice is called independently for each node at application startup.
// The returned instance has no built-in synchronization. Protect shared
// mutable state accessed by its handlers with external synchronization.
func MakeFindAcceptablePrice(ctx context.Context, cfg *runtimecfg.CallGroupStreamConfig, env environment.ServiceEnvironment, _ *FindAcceptablePriceDependencies) (*FindAcceptablePrice, error) {
	return &FindAcceptablePrice{}, nil
}
