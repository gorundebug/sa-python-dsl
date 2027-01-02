package app

import (
	"context"
	"os"
	"testing"
	"time"

	"example.com/accountsnapshots/snapshotworker/internal/config"
	snapshot "example.com/accountsnapshots/snapshotworker/internal/types"
	"example.com/accountsnapshots/snapshotworker/types"
	"github.com/gorundebug/servicelib/runtime"
	"github.com/stretchr/testify/require"
)

func TestAccountSnapshots(t *testing.T) {
	if os.Getenv("SA_SNAPSHOT_LIVE") != "1" {
		t.Skip("requires the example PostgreSQL; run run-live.sh")
	}
	for _, flag := range []string{"SERVICELIB_NOOP_METRICS", "SERVICELIB_NOOP_TRACING", "SERVICELIB_NOOP_LOGS"} {
		t.Setenv(flag, "true")
	}
	ctx := t.Context()
	configPath, valuesPath := "../../config/config.yaml", "../../config/overrides.yaml"
	service, err := runtime.MakeService[*Service, *config.Config](ctx, "Snapshot Worker", &serviceDependencies{}, &configPath, &valuesPath, func() *Service { return &Service{} }, config.MakeConfig)
	require.NoError(t, err)
	defer service.Release(ctx)
	require.NoError(t, service.buildRuntime(ctx))
	defer service.Stop(ctx)
	require.NoError(t, service.StartGraph(ctx))
	for _, test := range []struct {
		isolation string
		entry     runtime.TransactionHandle[types.AccountIdentifier, snapshot.BalanceSnapshot]
	}{
		{"read committed", service.ReadCommittedBalance()},
		{"repeatable read", service.RepeatableReadBalance()},
	} {
		t.Run(test.isolation, func(t *testing.T) {
			for _, id := range []types.AccountIdentifier{"a", "a' OR 1=1 --"} {
				request, cancel := context.WithTimeout(ctx, 10*time.Second)
				var answers []snapshot.BalanceSnapshot
				err := test.entry.Consume(request, id, runtime.TransactionCollectorFunc[snapshot.BalanceSnapshot](func(_ context.Context, result snapshot.BalanceSnapshot) runtime.TxDecision {
					answers = append(answers, result)
					if result.Failure != "" {
						return runtime.TxRollback
					}
					return runtime.TxCommit
				}))
				cancel()
				require.NoError(t, err)
				balance := int64(0)
				if id == "a" {
					balance = 125
				}
				require.Equal(t, []snapshot.BalanceSnapshot{{AccountID: string(id), Found: id == "a", Balance: balance, Isolation: test.isolation, ReadOnly: true}}, answers)
			}
		})
	}
}
