package functions

import (
	"context"
	"strings"

	"example.com/quotehttp/quoteworker/internal/types"

	"github.com/gorundebug/servicelib/runtime"
	runtimecfg "github.com/gorundebug/servicelib/runtime/config"
	"github.com/gorundebug/servicelib/runtime/environment"
	"github.com/gorundebug/servicelib/transformation"
)

var _ transformation.MapFunction[types.QuoteMessage, types.QuoteMessage] = (*NormalizeQuote)(nil)

type NormalizeQuote struct{ prefix string }

func (f *NormalizeQuote) Map(ctx context.Context, _ runtime.Stream, value types.QuoteMessage, out runtime.Collect[types.QuoteMessage]) {
	value.Text = f.prefix + strings.ToUpper(strings.TrimSpace(value.Text))
	out.Out(ctx, value)
}

// NormalizeQuoteDependencies contains application-owned dependencies for this maker.
type NormalizeQuoteDependencies struct{}

// MakeNormalizeQuote is called independently for each node at application startup.
// The returned instance has no built-in synchronization. Protect shared
// mutable state accessed by its handlers with external synchronization.
func MakeNormalizeQuote(ctx context.Context, cfg *runtimecfg.MapStreamConfig, env environment.ServiceEnvironment, _ *NormalizeQuoteDependencies) (*NormalizeQuote, error) {
	prefix, err := cfg.Properties().StringOr("prefix", "")
	if err != nil {
		return nil, err
	}
	return &NormalizeQuote{prefix: prefix}, nil
}
