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

// ErrInsufficientFunds also covers an unknown source account.
var ErrInsufficientFunds = errors.New("the source account has insufficient funds")

type debitContext = postgresqlbun.StreamContext[*types.TransferRequest, *types.TransferRequest, error]
type debitHandler = postgresqlbun.ExecHandler[DebitHandlerState, *types.TransferRequest, *types.TransferRequest, error]

var _ debitHandler = (*Debit)(nil)

type DebitHandlerState = *debitState
type debitState struct{ request *types.TransferRequest }

// Debit subtracts the amount when the balance allows it.
type Debit struct{}

func (ep *Debit) BeginRequest(ctx context.Context, _ debitContext) (context.Context, DebitHandlerState, error) {
	return ctx, &debitState{}, nil
}

func (ep *Debit) BuildQuery(_ context.Context, _ debitContext, state DebitHandlerState, value *types.TransferRequest, db bun.IDB) (postgresqlbun.ExecQuery, error) {
	state.request = value
	return db.NewRaw("UPDATE accounts SET balance = balance - ? WHERE id = ? AND balance >= ?", value.Amount, value.Source, value.Amount), nil
}

// HandleResult runs before the connection accepts the next operation, so a
// value collected here reaches Credit after Debit has ended.
func (ep *Debit) HandleResult(ctx context.Context, sc debitContext, state DebitHandlerState, result sql.Result) error {
	count, err := result.RowsAffected()
	if err != nil {
		return err
	}
	if count == 0 {
		return ErrInsufficientFunds
	}
	sc.Collect(ctx, state.request)
	return nil
}

func (ep *Debit) EndRequest(ctx context.Context, sc debitContext, err error, _ DebitHandlerState) {
	if err != nil {
		sc.ErrorCollect(ctx, err)
	}
}

type DebitDependencies struct{}

func MakeDebit(context.Context, *runtimecfg.StatementStreamConfig, environment.ServiceEnvironment, *DebitDependencies) (*Debit, error) {
	return &Debit{}, nil
}
