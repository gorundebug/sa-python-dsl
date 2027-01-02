package functions

import (
	"context"

	"example.com/supplierquotes/quoteworker/types"

	"github.com/gorundebug/servicelib/runtime"
	runtimecfg "github.com/gorundebug/servicelib/runtime/config"
	"github.com/gorundebug/servicelib/runtime/environment"
	"github.com/gorundebug/servicelib/transformation"
)

var _ transformation.MapFunction[types.Price, types.Price] = (*PrimaryOffer)(nil)

type PrimaryOffer struct{}

func (f *PrimaryOffer) Map(ctx context.Context, _ runtime.Stream, value types.Price, out runtime.Collect[types.Price]) {
	out.Out(ctx, value+2)
}

// PrimaryOfferDependencies contains application-owned dependencies for this maker.
type PrimaryOfferDependencies struct{}

// MakePrimaryOffer is called independently for each node at application startup.
// The returned instance has no built-in synchronization. Protect shared
// mutable state accessed by its handlers with external synchronization.
func MakePrimaryOffer(ctx context.Context, cfg *runtimecfg.MapStreamConfig, env environment.ServiceEnvironment, _ *PrimaryOfferDependencies) (*PrimaryOffer, error) {
	return &PrimaryOffer{}, nil
}
