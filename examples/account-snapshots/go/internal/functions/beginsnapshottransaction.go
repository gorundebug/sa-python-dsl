package functions

import (
	"context"
	"errors"

	"example.com/accountsnapshots/snapshotworker/types"
	"github.com/uptrace/bun"

	"github.com/gorundebug/servicelib/dataquery"
	"github.com/gorundebug/servicelib/dataquery/postgresqlbun"
	"github.com/gorundebug/servicelib/runtime"
	runtimecfg "github.com/gorundebug/servicelib/runtime/config"
	"github.com/gorundebug/servicelib/runtime/environment"
)

type beginSnapshotTransactionHandler = postgresqlbun.TransactionHandler[BeginSnapshotTransactionHandlerState, types.AccountIdentifier]

var _ beginSnapshotTransactionHandler = (*BeginSnapshotTransaction)(nil)

type BeginSnapshotTransactionHandlerState struct{}
type BeginSnapshotTransaction struct{}

func MakeTransactionEndpointBeginSnapshotTransaction[R any](stream runtime.TypedTransaction[types.AccountIdentifier, R], db *bun.DB, handler beginSnapshotTransactionHandler, options ...dataquery.Options) (runtime.TransactionEndpoint[types.AccountIdentifier], error) {
	return postgresqlbun.MakeTransactionEndpoint(stream, db, handler, options...)
}

// BeginRequest runs before BEGIN. Set a deadline of the call here and change
// options when this call needs another isolation level. An error starts nothing.
func (ep *BeginSnapshotTransaction) BeginRequest(ctx context.Context, tc postgresqlbun.TransactionContext, value types.AccountIdentifier, options *postgresqlbun.TransactionOptions) (context.Context, BeginSnapshotTransactionHandlerState, error) {
	if value == "" {
		return ctx, BeginSnapshotTransactionHandlerState{}, errors.New("account identifier is required")
	}
	return ctx, BeginSnapshotTransactionHandlerState{}, nil
}

// EndRequest runs after COMMIT or ROLLBACK. The caller receives the same outcome
// from Consume, so record it here only when the endpoint itself needs it.
func (ep *BeginSnapshotTransaction) EndRequest(ctx context.Context, tc postgresqlbun.TransactionContext, outcome runtime.TxOutcome, err error, state BeginSnapshotTransactionHandlerState) {
}

// BeginSnapshotTransactionDependencies contains application-owned dependencies for this maker.
type BeginSnapshotTransactionDependencies struct{}

func MakeBeginSnapshotTransaction(ctx context.Context, cfg *runtimecfg.QueryEndpointConfig, env environment.ServiceEnvironment, _ *BeginSnapshotTransactionDependencies) (*BeginSnapshotTransaction, error) {
	return &BeginSnapshotTransaction{}, nil
}
