package app

import (
	"context"
	"fmt"
	"os"
	"testing"
	"time"

	"example.com/confirmationjoins/reconciliationworker/internal/config"
	"example.com/confirmationjoins/reconciliationworker/types"
	"github.com/gorundebug/servicelib/runtime"
	"github.com/stretchr/testify/require"
)

func TestConfirmationJoins(t *testing.T) {
	if os.Getenv("SA_CONFIRMATION_LIVE") != "1" {
		t.Skip("requires the example Aerospike service; run run-live.sh")
	}
	for _, flag := range []string{"SERVICELIB_NOOP_METRICS", "SERVICELIB_NOOP_TRACING", "SERVICELIB_NOOP_LOGS"} {
		t.Setenv(flag, "true")
	}
	ctx := t.Context()
	configPath, valuesPath := "../../config/config.yaml", "../../config/overrides.yaml"
	service, err := runtime.MakeService[*Service, *config.Config](ctx, "Reconciliation Worker", &serviceDependencies{}, &configPath, &valuesPath, func() *Service { return &Service{} }, config.MakeConfig)
	require.NoError(t, err)
	defer service.Release(ctx)
	require.NoError(t, service.buildRuntime(ctx))
	defer service.Stop(ctx)
	require.NoError(t, service.StartGraph(ctx))

	for _, test := range []struct {
		name     string
		entry    runtime.SubStreamHandle[types.ConfirmationReference, types.ConfirmationCount]
		expected []types.ConfirmationCount
	}{
		{"inner", service.BothConfirmations(), []types.ConfirmationCount{2}},
		{"left rocksdb", service.OrderFirst(), []types.ConfirmationCount{1, 2}},
		{"right aerospike", service.PaymentFirst(), []types.ConfirmationCount{1, 2}},
		{"outer", service.AnyConfirmation(), []types.ConfirmationCount{1, 2}},
		{"multi dispatched", service.AllConfirmations(), []types.ConfirmationCount{3}},
		{"multi rocksdb", service.DiskConfirmations(), []types.ConfirmationCount{3}},
		{"multi aerospike", service.RemoteConfirmations(), []types.ConfirmationCount{3}},
	} {
		t.Run(test.name, func(t *testing.T) {
			for i := 0; i < 3; i++ {
				request, cancel := context.WithTimeout(ctx, 10*time.Second)
				reference := types.ConfirmationReference(fmt.Sprintf("%s-%d-%d", test.name, time.Now().UnixNano(), i))
				var answers []types.ConfirmationCount
				err := test.entry.Consume(request, reference, runtime.SubStreamCollectorFunc[types.ConfirmationCount](func(_ context.Context, count types.ConfirmationCount) bool {
					answers = append(answers, count)
					return count == 0 || count == test.expected[len(test.expected)-1]
				}))
				cancel()
				require.NoError(t, err)
				require.Equal(t, test.expected, answers)
			}
		})
	}
}
