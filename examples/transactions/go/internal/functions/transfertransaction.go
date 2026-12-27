package functions

import (
	"context"
	"errors"

	"example.com/transfers/transferworker/internal/types"
	"github.com/uptrace/bun"

	"github.com/gorundebug/servicelib/dataquery"
	"github.com/gorundebug/servicelib/dataquery/postgresqlbun"
	"github.com/gorundebug/servicelib/runtime"
	runtimecfg "github.com/gorundebug/servicelib/runtime/config"
	"github.com/gorundebug/servicelib/runtime/environment"
)

// ErrInvalidAmount refuses a transfer before a transaction is opened.
var ErrInvalidAmount = errors.New("the amount of a transfer must be positive")

type transferTransactionHandler = postgresqlbun.TransactionHandler[TransferTransactionHandlerState, *types.TransferRequest]

var _ transferTransactionHandler = (*TransferTransaction)(nil)

type TransferTransactionHandlerState struct{}
type TransferTransaction struct{}

func MakeTransactionEndpointTransferTransaction[R any](stream runtime.TypedTransaction[*types.TransferRequest, R], db *bun.DB, handler transferTransactionHandler, options ...dataquery.Options) (runtime.TransactionEndpoint[*types.TransferRequest], error) {
	return postgresqlbun.MakeTransactionEndpoint(stream, db, handler, options...)
}

func (ep *TransferTransaction) BeginRequest(ctx context.Context, _ postgresqlbun.TransactionContext, value *types.TransferRequest, _ *postgresqlbun.TransactionOptions) (context.Context, TransferTransactionHandlerState, error) {
	if value.Amount <= 0 {
		return ctx, TransferTransactionHandlerState{}, ErrInvalidAmount
	}
	return ctx, TransferTransactionHandlerState{}, nil
}

// EndRequest has nothing to record: the caller receives the same outcome.
func (ep *TransferTransaction) EndRequest(context.Context, postgresqlbun.TransactionContext, runtime.TxOutcome, error, TransferTransactionHandlerState) {
}

type TransferTransactionDependencies struct{}

func MakeTransferTransaction(context.Context, *runtimecfg.QueryEndpointConfig, environment.ServiceEnvironment, *TransferTransactionDependencies) (*TransferTransaction, error) {
	return &TransferTransaction{}, nil
}
