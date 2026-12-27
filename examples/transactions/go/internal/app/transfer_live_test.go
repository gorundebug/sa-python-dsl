package app

import (
	"context"
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"testing"
	"time"

	"example.com/transfers/transferworker/internal/config"
	"example.com/transfers/transferworker/internal/types"
	"github.com/gorundebug/servicelib/dataquery/postgresqlbun"
	"github.com/gorundebug/servicelib/runtime"
)

// Runs the generated graph on a disposable PostgreSQL with schema.sql applied.
func TestLiveTransfers(t *testing.T) {
	dsn := os.Getenv("SA_TRANSACTION_PG_DSN")
	if dsn == "" {
		t.Skip("requires a disposable PostgreSQL")
	}
	for _, flag := range []string{"SERVICELIB_NOOP_METRICS", "SERVICELIB_NOOP_TRACING", "SERVICELIB_NOOP_LOGS"} {
		t.Setenv(flag, "true")
	}
	cfg := config.MakeConfig()
	cfg.DataConnectors.Accounts.ConnectionString = dsn
	path := filepath.Join(t.TempDir(), "config.yaml")
	if err := os.WriteFile(path, []byte("{}\n"), 0o600); err != nil {
		t.Fatal(err)
	}
	ctx, cancel := context.WithTimeout(t.Context(), 30*time.Second)
	defer cancel()
	service, err := runtime.MakeService[*Service, *config.Config](ctx, "TransferWorker", &serviceDependencies{}, &path, &path, func() *Service { return &Service{} }, func() *config.Config { return cfg })
	if err != nil {
		t.Fatal(err)
	}
	defer service.Release(ctx)
	service.installCallMakers()
	if err := service.buildRuntime(ctx); err != nil {
		t.Fatal(err)
	}
	store := service.GetManagedDataConnector(1).(*postgresqlbun.Connector)
	defer store.Stop(ctx)
	if err := store.Start(ctx); err != nil {
		t.Fatal(err)
	}
	db := store.DB()
	if _, err := db.ExecContext(ctx, "INSERT INTO accounts VALUES ('a', 100), ('b', 0), ('full', 9223372036854775807)"); err != nil {
		t.Fatal(err)
	}

	transfer := func(id, source, destination string, amount int64) *types.TransferResult {
		var answer *types.TransferResult
		err := service.TransferMoney().Consume(ctx, &types.TransferRequest{
			RequestID:   id,
			Source:      source,
			Destination: destination,
			Amount:      amount,
		},
			runtime.SubStreamCollectorFunc[*types.TransferResult](func(_ context.Context, result *types.TransferResult) bool {
				answer = result
				return true
			}))
		if err != nil {
			t.Error(err)
			return &types.TransferResult{}
		}
		return answer
	}
	state := func() string {
		t.Helper()
		var a, b, entries int64
		if err := db.NewRaw("SELECT (SELECT balance FROM accounts WHERE id = 'a'), (SELECT balance FROM accounts WHERE id = 'b'), (SELECT count(*) FROM journal)").Scan(ctx, &a, &b, &entries); err != nil {
			t.Fatal(err)
		}
		return fmt.Sprintf("a=%d b=%d journal=%d", a, b, entries)
	}
	expect := func(name string, answer *types.TransferResult, kind, detail, want string) {
		t.Helper()
		if answer.Kind != kind || !strings.Contains(answer.Detail, detail) {
			t.Fatalf("%s: %+v", name, answer)
		}
		if got := state(); got != want {
			t.Fatalf("%s left %s, want %s", name, got, want)
		}
	}

	first := transfer("one", "a", "b", 30)
	expect("a transfer", first, types.TransferCompleted, "", "a=70 b=30 journal=1")
	if first.Balance != 70 || first.RequestID != "one" {
		t.Fatalf("result %+v", first)
	}
	// Refused before opening, by a handler, by missing data, by the store in
	// the middle of the body, and in a nested SubStream.
	expect("a refused amount", transfer("zero", "a", "b", 0), types.TransferFailed, "must be positive", "a=70 b=30 journal=1")
	expect("insufficient funds", transfer("two", "a", "b", 71), types.TransferFailed, "insufficient funds", "a=70 b=30 journal=1")
	expect("an unknown destination", transfer("three", "a", "nobody", 10), types.TransferFailed, "does not exist", "a=70 b=30 journal=1")
	expect("an overflow", transfer("four", "a", "full", 10), types.TransferFailed, "22003", "a=70 b=30 journal=1")
	expect("a repeated request", transfer("one", "a", "b", 10), types.TransferFailed, "23505", "a=70 b=30 journal=1")

	// Serializable transfers in both directions: a conflict is a failed result
	// that the client repeats, and no money appears or disappears.
	var clients sync.WaitGroup
	for client := range 8 {
		clients.Go(func() {
			source, destination := "a", "b"
			if client%2 == 1 {
				source, destination = destination, source
			}
			for attempt := range 200 {
				answer := transfer(fmt.Sprintf("client-%d", client), source, destination, 1)
				if answer.Kind == types.TransferCompleted {
					return
				}
				if !strings.Contains(answer.Detail, "40001") && !strings.Contains(answer.Detail, "40P01") {
					t.Errorf("client %d, attempt %d: %+v", client, attempt, answer)
					return
				}
			}
			t.Errorf("client %d never succeeded", client)
		})
	}
	clients.Wait()
	if got, want := state(), "a=70 b=30 journal=9"; got != want {
		t.Fatalf("concurrent transfers left %s, want %s", got, want)
	}

	// Outside a transaction the same Statement has no connection to use.
	var outside *types.TransferResult
	if err := service.Journal().Consume(ctx, &types.TransferResult{
		RequestID: "outside",
	}, runtime.SubStreamCollectorFunc[*types.TransferResult](func(_ context.Context, result *types.TransferResult) bool {
		outside = result
		return true
	})); err != nil {
		t.Fatal(err)
	}
	expect("a statement outside", outside, types.TransferFailed, "Append entry", "a=70 b=30 journal=9")

	if used := db.DB.Stats().InUse; used != 0 {
		t.Fatalf("%d connections were not returned", used)
	}
	var open int
	if err := db.NewRaw("SELECT count(*) FROM pg_stat_activity WHERE datname = current_database() AND state LIKE 'idle in transaction%'").Scan(ctx, &open); err != nil {
		t.Fatal(err)
	}
	if open != 0 {
		t.Fatalf("%d transactions are still open", open)
	}
}
