package functions

import (
	"context"
	"database/sql"

	"example.com/transfers/transferworker/internal/types"
	"github.com/uptrace/bun"

	"github.com/gorundebug/servicelib/dataquery/postgresqlbun"
	runtimecfg "github.com/gorundebug/servicelib/runtime/config"
	"github.com/gorundebug/servicelib/runtime/environment"
)

type appendEntryContext = postgresqlbun.StreamContext[*types.TransferResult, *types.TransferResult, error]
type appendEntryHandler = postgresqlbun.ExecHandler[AppendEntryHandlerState, *types.TransferResult, *types.TransferResult, error]

var _ appendEntryHandler = (*AppendEntry)(nil)

type AppendEntryHandlerState = *appendEntryState
type appendEntryState struct{ entry *types.TransferResult }

// AppendEntry records a transfer. The primary key rejects a repeated request.
type AppendEntry struct{}

func (ep *AppendEntry) BeginRequest(ctx context.Context, _ appendEntryContext) (context.Context, AppendEntryHandlerState, error) {
	return ctx, &appendEntryState{}, nil
}

func (ep *AppendEntry) BuildQuery(_ context.Context, _ appendEntryContext, state AppendEntryHandlerState, value *types.TransferResult, db bun.IDB) (postgresqlbun.ExecQuery, error) {
	state.entry = value
	return db.NewRaw("INSERT INTO journal (request_id, source_balance) VALUES (?, ?)", value.RequestID, value.Balance), nil
}

func (ep *AppendEntry) HandleResult(ctx context.Context, sc appendEntryContext, state AppendEntryHandlerState, _ sql.Result) error {
	sc.Collect(ctx, state.entry)
	return nil
}

func (ep *AppendEntry) EndRequest(ctx context.Context, sc appendEntryContext, err error, _ AppendEntryHandlerState) {
	if err != nil {
		sc.ErrorCollect(ctx, err)
	}
}

type AppendEntryDependencies struct{}

func MakeAppendEntry(context.Context, *runtimecfg.StatementStreamConfig, environment.ServiceEnvironment, *AppendEntryDependencies) (*AppendEntry, error) {
	return &AppendEntry{}, nil
}
