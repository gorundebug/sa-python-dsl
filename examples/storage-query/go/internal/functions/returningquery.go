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

type returningQueryHandler = postgresqlbun.RowsHandler[ReturningQueryHandlerState, *types.StorageRequest, *types.StorageResult, error]

var _ returningQueryHandler = (*ReturningQuery)(nil)

type ReturningQueryHandlerState = *requestState
type ReturningQuery struct{}

type ReturningQueryDependencies struct{}

func MakeEndpointConsumerReturningQuery(stream runtime.TypedQueryStream[*types.StorageRequest, *types.StorageResult, error], db *bun.DB, handler returningQueryHandler, options ...dataquery.Options) (runtime.Consumer[*types.StorageRequest], error) {
	return postgresqlbun.MakeRowsEndpointConsumer[ReturningQueryHandlerState, *types.StorageRequest, *types.StorageResult, error](stream, db, handler, options...)
}

// BeginRequest creates state for this invocation, never shared between requests.
func (ep *ReturningQuery) BeginRequest(ctx context.Context, _ dataquery.StreamContext[*types.StorageRequest, *types.StorageResult, error]) (context.Context, ReturningQueryHandlerState, error) {
	return ctx, &requestState{}, nil
}

// BuildQuery builds a Bun query using request data and separate SQL parameters.
// The SDK executes it once; it never replays writes or partially emitted results.
func (ep *ReturningQuery) BuildQuery(ctx context.Context, _ dataquery.StreamContext[*types.StorageRequest, *types.StorageResult, error], state ReturningQueryHandlerState, value *types.StorageRequest, db *bun.DB) (postgresqlbun.RowsQuery, error) {
	state.requestID = value.RequestID
	return postgresqlbun.RawRows(db, "INSERT INTO query_example_items (key, value) VALUES (?, ?) RETURNING value", value.Key, value.Value), nil
}

func (ep *ReturningQuery) HandleRow(ctx context.Context, sc dataquery.StreamContext[*types.StorageRequest, *types.StorageResult, error], state ReturningQueryHandlerState, rows *sql.Rows, db *bun.DB) error {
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
func (ep *ReturningQuery) EndRequest(ctx context.Context, sc dataquery.StreamContext[*types.StorageRequest, *types.StorageResult, error], err error, state ReturningQueryHandlerState) {
	finishQuery(ctx, sc, state, err)
}

func MakeReturningQuery(_ context.Context, cfg *runtimecfg.QueryEndpointConfig, _ environment.ServiceEnvironment, _ *ReturningQueryDependencies) (*ReturningQuery, error) {
	return &ReturningQuery{}, nil
}
