package functions

import (
	"context"

	"example.com/supplierquotes/quoteworker/types"

	"github.com/gorundebug/servicelib/runtime"
	runtimecfg "github.com/gorundebug/servicelib/runtime/config"
	"github.com/gorundebug/servicelib/runtime/environment"
)

var _ NegotiatePricesFunction = (*NegotiatePrices)(nil)

type NegotiatePrices struct{}

// SecondaryRequest builds the argument of the call to Secondary.
func (f *NegotiatePrices) SecondaryRequest(ctx context.Context, in types.Price, done *NegotiatePricesResults) (types.Price, error) {
	if done.Primary.OK() && done.Primary.Value > 0 {
		return done.Primary.Value, nil
	}
	return in, nil
}

func (f *NegotiatePrices) Results(ctx context.Context, in types.Price, results *NegotiatePricesResults, out runtime.Collect[types.Price]) {
	var best types.Price
	for _, offer := range []runtime.CallResult[types.Price]{results.Primary, results.Secondary} {
		if offer.OK() && offer.Value > 0 && (best == 0 || offer.Value < best) {
			best = offer.Value
		}
	}
	out.Out(ctx, best)
}

// NegotiatePricesDependencies contains application-owned dependencies for this maker.
type NegotiatePricesDependencies struct{}

// MakeNegotiatePrices is called independently for each node at application startup.
// The returned instance has no built-in synchronization. Protect shared
// mutable state accessed by its handlers with external synchronization.
func MakeNegotiatePrices(ctx context.Context, cfg *runtimecfg.CallGroupStreamConfig, env environment.ServiceEnvironment, _ *NegotiatePricesDependencies) (*NegotiatePrices, error) {
	return &NegotiatePrices{}, nil
}
