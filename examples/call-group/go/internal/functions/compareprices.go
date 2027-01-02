package functions

import (
	"context"

	"example.com/supplierquotes/quoteworker/types"

	"github.com/gorundebug/servicelib/runtime"
	runtimecfg "github.com/gorundebug/servicelib/runtime/config"
	"github.com/gorundebug/servicelib/runtime/environment"
)

var _ ComparePricesFunction = (*ComparePrices)(nil)

type ComparePrices struct{}

func (f *ComparePrices) Results(ctx context.Context, in types.Price, results *ComparePricesResults, out runtime.Collect[types.Price]) {
	var best types.Price
	for _, offer := range []runtime.CallResult[types.Price]{results.Primary, results.Secondary} {
		if offer.OK() && offer.Value > 0 && (best == 0 || offer.Value < best) {
			best = offer.Value
		}
	}
	out.Out(ctx, best)
}

// ComparePricesDependencies contains application-owned dependencies for this maker.
type ComparePricesDependencies struct{}

// MakeComparePrices is called independently for each node at application startup.
// The returned instance has no built-in synchronization. Protect shared
// mutable state accessed by its handlers with external synchronization.
func MakeComparePrices(ctx context.Context, cfg *runtimecfg.CallGroupStreamConfig, env environment.ServiceEnvironment, _ *ComparePricesDependencies) (*ComparePrices, error) {
	return &ComparePrices{}, nil
}
