package app

import (
	"context"
	"os"
	"path/filepath"
	"testing"
	"time"

	"example.com/supplierquotes/quoteworker/internal/config"
	"example.com/supplierquotes/quoteworker/types"
	"github.com/gorundebug/servicelib/runtime"
	"github.com/stretchr/testify/require"
)

// Exercise the generated service's actual SubStreams, including the group-owned calls.
func TestSupplierQuotes(t *testing.T) {
	for _, flag := range []string{"SERVICELIB_NOOP_METRICS", "SERVICELIB_NOOP_TRACING", "SERVICELIB_NOOP_LOGS"} {
		t.Setenv(flag, "true")
	}
	ctx, cancel := context.WithTimeout(t.Context(), 5*time.Second)
	defer cancel()
	path := filepath.Join(t.TempDir(), "config.yaml")
	require.NoError(t, os.WriteFile(path, []byte("{}\n"), 0o600))
	service, err := runtime.MakeService[*Service, *config.Config](ctx, "Quote Worker", &serviceDependencies{}, &path, &path, func() *Service { return &Service{} }, config.MakeConfig)
	require.NoError(t, err)
	defer service.Release(ctx)
	require.NoError(t, service.buildRuntime(ctx))
	for _, test := range []struct {
		name            string
		entry           runtime.SubStreamHandle[types.Price, types.Price]
		input, expected types.Price
	}{
		{"compare", service.ComparePrices(), 100, 99},
		{"negotiate", service.NegotiatePrices(), 100, 101},
		{"early", service.FindAcceptablePrice(), 100, 99},
		{"no acceptable price", service.FindAcceptablePrice(), 1, 0},
	} {
		t.Run(test.name, func(t *testing.T) {
			var results []types.Price
			err := test.entry.Consume(ctx, test.input, runtime.SubStreamCollectorFunc[types.Price](func(_ context.Context, price types.Price) bool {
				results = append(results, price)
				return true
			}))
			require.NoError(t, err)
			require.Equal(t, []types.Price{test.expected}, results)
		})
	}
	references := types.PriceReferences{12, 4, 8}
	var expanded []types.Price
	require.NoError(t, service.ExpandQuoteReferences().Consume(ctx, references,
		runtime.SubStreamCollectorFunc[types.Price](func(_ context.Context, price types.Price) bool {
			expanded = append(expanded, price)
			return len(expanded) == len(references)
		})))
	require.Equal(t, []types.Price{12, 4, 8}, expanded)

}
