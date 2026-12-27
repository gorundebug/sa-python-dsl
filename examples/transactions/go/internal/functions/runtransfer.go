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

var _ transformation.ProcessFunction[*types.TransferRequest, *types.TransferResult, error] = (*RunTransfer)(nil)

// RunTransfer decides how the transaction ends and answers after it has ended.
type RunTransfer struct {
	transfer runtime.Transaction[*types.TransferRequest, *types.TransferResult]
}

func (f *RunTransfer) Process(ctx context.Context, _ runtime.Stream, value *types.TransferRequest, out runtime.Collect[*types.TransferResult], _ runtime.Collect[error]) {
	var answer *types.TransferResult
	err := f.transfer.Consume(ctx, value, runtime.TransactionCollectorFunc[*types.TransferResult](func(_ context.Context, result *types.TransferResult) runtime.TxDecision {
		answer = result
		if result.Kind == types.TransferCompleted {
			return runtime.TxCommit
		}
		return runtime.TxRollback
	}))
	// Without an error the transaction ended as decided. With one, a completed
	// result is not an answer: the commit did not happen or is not confirmed.
	if err != nil {
		answer = &types.TransferResult{
			Kind:   types.TransferFailed,
			Detail: err.Error(),
		}
	}
	answer.RequestID = value.RequestID
	out.Out(ctx, answer)
}

type RunTransferDependencies struct {
	Transfer runtime.Transaction[*types.TransferRequest, *types.TransferResult]
}

func MakeRunTransfer(_ context.Context, _ *runtimecfg.ProcessStreamConfig, _ environment.ServiceEnvironment, deps *RunTransferDependencies) (*RunTransfer, error) {
	if deps == nil || deps.Transfer == nil {
		return nil, errors.New("RunTransfer requires Transfer")
	}
	return &RunTransfer{
		transfer: deps.Transfer,
	}, nil
}
