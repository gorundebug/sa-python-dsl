package functions

import (
	"context"
	"errors"

	"example.com/transfers/transferworker/internal/types"

	"github.com/gorundebug/servicelib/runtime"
	runtimecfg "github.com/gorundebug/servicelib/runtime/config"
	"github.com/gorundebug/servicelib/runtime/environment"
	"github.com/gorundebug/servicelib/transformation"
)

var _ transformation.ProcessFunction[*types.TransferResult, *types.TransferResult, error] = (*Record)(nil)

// Record calls Journal. ctx carries the transaction, so Journal joins it.
type Record struct {
	journal runtime.SubStream[*types.TransferResult, *types.TransferResult]
}

func (f *Record) Process(ctx context.Context, _ runtime.Stream, value *types.TransferResult, out runtime.Collect[*types.TransferResult], _ runtime.Collect[error]) {
	var entry *types.TransferResult
	err := f.journal.Consume(ctx, value, runtime.SubStreamCollectorFunc[*types.TransferResult](func(_ context.Context, result *types.TransferResult) bool {
		entry = result
		return true
	}))
	if err != nil {
		entry = &types.TransferResult{
			Kind:   types.TransferFailed,
			Detail: err.Error(),
		}
	}
	out.Out(ctx, entry)
}

type RecordDependencies struct {
	Journal runtime.SubStream[*types.TransferResult, *types.TransferResult]
}

func MakeRecord(_ context.Context, _ *runtimecfg.ProcessStreamConfig, _ environment.ServiceEnvironment, deps *RecordDependencies) (*Record, error) {
	if deps == nil || deps.Journal == nil {
		return nil, errors.New("Record requires Journal")
	}
	return &Record{
		journal: deps.Journal,
	}, nil
}
