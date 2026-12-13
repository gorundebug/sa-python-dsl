package functions

import (
	"context"
	"database/sql"
	runtimecfg "github.com/gorundebug/servicelib/runtime/config"

	"example.com/storage-query/storageworker/internal/types"
	"github.com/uptrace/bun"

	"github.com/gorundebug/servicelib/dataquery"
	"github.com/gorundebug/servicelib/dataquery/postgresqlbun"
	"github.com/gorundebug/servicelib/runtime"
	"github.com/gorundebug/servicelib/runtime/environment"
)

type rowsQueryHandler = postgresqlbun.RowsHandler[RowsQueryHandlerState, *types.StorageRequest, *types.StorageResult, error]

var _ rowsQueryHandler = (*RowsQuery)(nil)

type RowsQueryHandlerState = *requestState
type RowsQuery struct{}

type RowsQueryDependencies struct{}

func MakeEndpointConsumerRowsQuery(stream runtime.TypedQueryStream[*types.StorageRequest, *types.StorageResult, error], db *bun.DB, handler rowsQueryHandler, options ...dataquery.Options) (runtime.Consumer[*types.StorageRequest], error) {
	return postgresqlbun.MakeRowsEndpointConsumer[RowsQueryHandlerState, *types.StorageRequest, *types.StorageResult, error](stream, db, handler, options...)
}

// BeginRequest creates state for this invocation, never shared between requests.
func (ep *RowsQuery) BeginRequest(ctx context.Context, _ dataquery.StreamContext[*types.StorageRequest, *types.StorageResult, error]) (context.Context, RowsQueryHandlerState, error) {
	return ctx, &requestState{}, nil
}

// BuildQuery builds a Bun query using request data and separate SQL parameters.
// The SDK executes it once; it never replays writes or partially emitted results.
func (ep *RowsQuery) BuildQuery(ctx context.Context, _ dataquery.StreamContext[*types.StorageRequest, *types.StorageResult, error], state RowsQueryHandlerState, value *types.StorageRequest, db *bun.DB) (postgresqlbun.RowsQuery, error) {
	state.requestID = value.RequestID
	return postgresqlbun.RawRows(db, "SELECT value FROM query_example_items WHERE key = ?", value.Key), nil
}

func (ep *RowsQuery) HandleRow(ctx context.Context, sc dataquery.StreamContext[*types.StorageRequest, *types.StorageResult, error], state RowsQueryHandlerState, rows *sql.Rows, db *bun.DB) error {
	var value []byte
	if err := rows.Scan(&value); err != nil {
		return err
	}
	sc.Collect(ctx, &types.StorageResult{
		RequestID: state.requestID,
		Kind:      "record",
		Value:     value,
	})
	return nil
}

// EndRequest runs after native resources close, including on initial failure.
// StreamContext supplies the ordinary result and error collectors.
func (ep *RowsQuery) EndRequest(ctx context.Context, sc dataquery.StreamContext[*types.StorageRequest, *types.StorageResult, error], err error, state RowsQueryHandlerState) {
	finishQuery(ctx, sc, state, err)
}

func MakeRowsQuery(_ context.Context, cfg *runtimecfg.QueryEndpointConfig, _ environment.ServiceEnvironment, _ *RowsQueryDependencies) (*RowsQuery, error) {
	return &RowsQuery{}, nil
}
