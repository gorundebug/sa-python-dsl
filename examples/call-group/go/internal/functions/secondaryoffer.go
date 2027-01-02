package functions

import (
	"context"

	"example.com/supplierquotes/quoteworker/types"

	"github.com/gorundebug/servicelib/runtime"
	runtimecfg "github.com/gorundebug/servicelib/runtime/config"
	"github.com/gorundebug/servicelib/runtime/environment"
	"github.com/gorundebug/servicelib/transformation"
)

var _ transformation.MapFunction[types.Price, types.Price] = (*SecondaryOffer)(nil)

type SecondaryOffer struct{}

func (f *SecondaryOffer) Map(ctx context.Context, _ runtime.Stream, value types.Price, out runtime.Collect[types.Price]) {
	out.Out(ctx, value-1)
}

// SecondaryOfferDependencies contains application-owned dependencies for this maker.
type SecondaryOfferDependencies struct{}

// MakeSecondaryOffer is called independently for each node at application startup.
// The returned instance has no built-in synchronization. Protect shared
// mutable state accessed by its handlers with external synchronization.
func MakeSecondaryOffer(ctx context.Context, cfg *runtimecfg.MapStreamConfig, env environment.ServiceEnvironment, _ *SecondaryOfferDependencies) (*SecondaryOffer, error) {
	return &SecondaryOffer{}, nil
}
