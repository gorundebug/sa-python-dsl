/** User-owned function implementation. The generator preserves this file. */
import type { MapStreamConfig } from "@gorundebug/tsservicelib/runtime/config/workflow";

import type {
  Collector,
  MessageContext,
  ServiceEnvironment,
  Stream,
} from "@gorundebug/tsservicelib/runtime/graph";
import type {
  MapFunction,
} from "@gorundebug/tsservicelib/transformation";

import type { BalanceSnapshot } from "#internal/types/index.generated.js";

/** Represent a failed SQL statement as a snapshot failure so the transaction caller can roll back. */
export class SnapshotFailed implements MapFunction<Error, BalanceSnapshot> {
  public map(context: MessageContext, stream: Stream, value: Readonly<Error>, out: Collector<BalanceSnapshot>): void | Promise<void> {
    void stream;
    return out.out(context, {accountId: "", found: false, balance: 0n, isolation: "", readOnly: false, failure: value.message});
  }
}

/** Construct SnapshotFailed asynchronously while the service graph is initialized. */
export class SnapshotFailedDependencies {}

export function makeSnapshotFailed(
  context: MessageContext,
  _config: MapStreamConfig,
  environment: ServiceEnvironment,
  dependencies: SnapshotFailedDependencies | undefined,
): Promise<SnapshotFailed> {
  void context; void environment; void dependencies;
  return new Promise((resolve) => {
    resolve(new SnapshotFailed());
  });
}
