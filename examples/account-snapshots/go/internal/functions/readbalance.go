package functions

import (
	"context"
	"database/sql"

	"example.com/accountsnapshots/snapshotworker/internal/types"
	types2 "example.com/accountsnapshots/snapshotworker/types"
	"github.com/uptrace/bun"

	"github.com/gorundebug/servicelib/dataquery/postgresqlbun"
	runtimecfg "github.com/gorundebug/servicelib/runtime/config"
	"github.com/gorundebug/servicelib/runtime/environment"
)

type readBalanceHandler = postgresqlbun.RowsHandler[ReadBalanceHandlerState, types2.AccountIdentifier, types.BalanceSnapshot, error]

var _ readBalanceHandler = (*ReadBalance)(nil)

type ReadBalanceHandlerState struct{}

// ReadBalance runs one operation on the connection of the enclosing Transaction.
// A failed operation does not end the call: send its error to the error output
// and let the graph bring the caller to a decision.
//
// Read the requested account's balance and the actual PostgreSQL transaction isolation and read-only state. Return a
// result even when the account does not exist.
type ReadBalance struct{}

// BeginRequest creates business state for this invocation.
// The SDK supplies sc in every callback; do not retain streams or collectors in state.
func (ep *ReadBalance) BeginRequest(ctx context.Context, sc postgresqlbun.StreamContext[types2.AccountIdentifier, types.BalanceSnapshot, error]) (context.Context, ReadBalanceHandlerState, error) {
	return ctx, ReadBalanceHandlerState{}, nil
}

// BuildQuery builds a Bun query using request data and separate SQL parameters.
// The SDK executes it once; it never replays writes or partially emitted results.
func (ep *ReadBalance) BuildQuery(ctx context.Context, sc postgresqlbun.StreamContext[types2.AccountIdentifier, types.BalanceSnapshot, error], state ReadBalanceHandlerState, value types2.AccountIdentifier, db bun.IDB) (postgresqlbun.RowsQuery, error) {
	return postgresqlbun.RawRows(db, "SELECT requested.id AS account_id, account.id IS NOT NULL AS found, COALESCE(account.balance, 0) AS balance, current_setting('transaction_isolation') AS isolation, current_setting('transaction_read_only') = 'on' AS read_only FROM (SELECT ?::text AS id) requested LEFT JOIN accounts account ON account.id = requested.id", value), nil
}

func (ep *ReadBalance) HandleRow(ctx context.Context, sc postgresqlbun.StreamContext[types2.AccountIdentifier, types.BalanceSnapshot, error], state ReadBalanceHandlerState, rows *sql.Rows, db bun.IDB) error {
	var snapshot types.BalanceSnapshot
	if err := rows.Scan(&snapshot.AccountID, &snapshot.Found, &snapshot.Balance, &snapshot.Isolation, &snapshot.ReadOnly); err != nil {
		return err
	}
	sc.Collect(ctx, snapshot)
	return nil
}

// EndRequest runs after successful BeginRequest and native resource cleanup.
// sc.Collect is the ordinary result collector: emit a completion value only if needed.
func (ep *ReadBalance) EndRequest(ctx context.Context, sc postgresqlbun.StreamContext[types2.AccountIdentifier, types.BalanceSnapshot, error], err error, state ReadBalanceHandlerState) {
	if err != nil {
		sc.ErrorCollect(ctx, err)
	}
}

// ReadBalanceDependencies contains application-owned dependencies for this maker.
type ReadBalanceDependencies struct{}

func MakeReadBalance(ctx context.Context, cfg *runtimecfg.StatementStreamConfig, env environment.ServiceEnvironment, _ *ReadBalanceDependencies) (*ReadBalance, error) {
	return &ReadBalance{}, nil
}
