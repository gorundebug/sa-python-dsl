package functions

import (
	"context"

	"example.com/transfers/transferworker/internal/types"

	"github.com/gorundebug/servicelib/runtime"
	runtimecfg "github.com/gorundebug/servicelib/runtime/config"
	"github.com/gorundebug/servicelib/runtime/environment"
	"github.com/gorundebug/servicelib/transformation"
)

var _ transformation.MapFunction[error, *types.TransferResult] = (*FailedTransfer)(nil)

// FailedTransfer brings an error to the result, where the caller decides.
type FailedTransfer struct{}

func (f *FailedTransfer) Map(ctx context.Context, _ runtime.Stream, value error, out runtime.Collect[*types.TransferResult]) {
	out.Out(ctx, &types.TransferResult{
		Kind:   types.TransferFailed,
		Detail: value.Error(),
	})
}

type FailedTransferDependencies struct{}

func MakeFailedTransfer(context.Context, *runtimecfg.MapStreamConfig, environment.ServiceEnvironment, *FailedTransferDependencies) (*FailedTransfer, error) {
	return &FailedTransfer{}, nil
}
