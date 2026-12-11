package functions

import (
	"context"
	"example.com/storage-query/storageworker/internal/types"
	"github.com/gorundebug/servicelib/dataquery"
)

// Allocated by BeginRequest, never shared across invocations.
type requestState struct{ requestID string }

func finishQuery(ctx context.Context, sc dataquery.StreamContext[*types.StorageRequest, *types.StorageResult, error], state *requestState, err error) {
	if err != nil {
		sc.ErrorCollect(ctx, err)
		return
	}
	sc.Collect(ctx, &types.StorageResult{
		RequestID: state.requestID,
		Kind:      "completed",
	})
}
