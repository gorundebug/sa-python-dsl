package app

import (
	"context"

	"example.com/transfers/transferworker/internal/functions"

	runtimecfg "github.com/gorundebug/servicelib/runtime/config"
	"github.com/gorundebug/servicelib/runtime/environment"
)

// installCallMakers supplies the entries that business functions call. Call it
// from customMakersInit in service.go.
func (s *Service) installCallMakers() {
	s.makers.runTransferMaker = func(ctx context.Context, cfg *runtimecfg.ProcessStreamConfig, env environment.ServiceEnvironment) (*functions.RunTransfer, error) {
		env.RegisterSubStreamCall(s.Transfer())
		return functions.MakeRunTransfer(ctx, cfg, env, &functions.RunTransferDependencies{
			Transfer: s.Transfer(),
		})
	}
	s.makers.recordMaker = func(ctx context.Context, cfg *runtimecfg.ProcessStreamConfig, env environment.ServiceEnvironment) (*functions.Record, error) {
		env.RegisterSubStreamCall(s.Journal())
		return functions.MakeRecord(ctx, cfg, env, &functions.RecordDependencies{
			Journal: s.Journal(),
		})
	}
}
