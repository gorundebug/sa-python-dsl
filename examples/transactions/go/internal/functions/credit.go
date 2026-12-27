package functions

import (
	"context"
	"database/sql"
	"errors"

	"example.com/transfers/transferworker/internal/types"
	"github.com/uptrace/bun"

	"github.com/gorundebug/servicelib/dataquery/postgresqlbun"
	runtimecfg "github.com/gorundebug/servicelib/runtime/config"
	"github.com/gorundebug/servicelib/runtime/environment"
)

// ErrUnknownDestination leaves the debit to be rolled back by the caller.
var ErrUnknownDestination = errors.New("the destination account does not exist")

type creditContext = postgresqlbun.StreamContext[*types.TransferRequest, *types.TransferResult, error]
type creditHandler = postgresqlbun.RowsHandler[CreditHandlerState, *types.TransferRequest, *types.TransferResult, error]

var _ creditHandler = (*Credit)(nil)

type CreditHandlerState = *creditState
type creditState struct{ result *types.TransferResult }

// Credit adds the amount and reads the balance of the source account.
type Credit struct{}

func (ep *Credit) BeginRequest(ctx context.Context, _ creditContext) (context.Context, CreditHandlerState, error) {
	return ctx, &creditState{
		result: &types.TransferResult{
			Kind: types.TransferCompleted,
		},
	}, nil
}

func (ep *Credit) BuildQuery(_ context.Context, _ creditContext, state CreditHandlerState, value *types.TransferRequest, db bun.IDB) (postgresqlbun.RowsQuery, error) {
	state.result.RequestID = value.RequestID
	return postgresqlbun.RawRows(db,
		"WITH credited AS (UPDATE accounts SET balance = balance + ? WHERE id = ? RETURNING id) "+
			"SELECT source.balance FROM credited, accounts AS source WHERE source.id = ?",
		value.Amount, value.Destination, value.Source), nil
}

func (ep *Credit) HandleRow(ctx context.Context, sc creditContext, state CreditHandlerState, rows *sql.Rows, _ bun.IDB) error {
	if err := rows.Scan(&state.result.Balance); err != nil {
		return err
	}
	sc.Collect(ctx, state.result)
	state.result = nil
	return nil
}

func (ep *Credit) EndRequest(ctx context.Context, sc creditContext, err error, state CreditHandlerState) {
	if err == nil && state.result != nil {
		err = ErrUnknownDestination
	}
	if err != nil {
		sc.ErrorCollect(ctx, err)
	}
}

type CreditDependencies struct{}

func MakeCredit(context.Context, *runtimecfg.StatementStreamConfig, environment.ServiceEnvironment, *CreditDependencies) (*Credit, error) {
	return &Credit{}, nil
}
