/** User-owned Transaction implementation. The generator preserves this file. */
import type { QueryEndpointConfig } from "@gorundebug/tsservicelib/runtime/config/workflow";
import type { MessageContext, ServiceEnvironment, TransactionOutcome } from "@gorundebug/tsservicelib/runtime/graph";
import type { BeginTransaction, TransactionContext } from "@gorundebug/tsservicelib/dataquery";
import type { TransactionHandler, TransactionOptions } from "@gorundebug/tsservicelib/dataquery/postgresqlkysely";

import type { AccountIdentifier } from "#internal/types/index.generated.js";

/** Define the per-call state here. */
type HandlerState = Record<string, unknown>;

/** Reject an empty account identifier before opening a read-only transaction. */
export class BeginSnapshotTransaction implements TransactionHandler<HandlerState, AccountIdentifier> {
  /**
   * Runs before BEGIN. Return a bounded context to set the deadline of this call
   * and change options when it needs another isolation level. An error starts nothing.
   */
  public beginRequest(context: MessageContext, tc: TransactionContext, value: AccountIdentifier, options: TransactionOptions): BeginTransaction<HandlerState> {
    void tc; void options;
    if (!value) throw new Error("account identifier is required");
    return { context, state: {} };
  }

  /**
   * Runs after COMMIT or ROLLBACK. The caller receives the same outcome from
   * consume, so record it here only when the endpoint itself needs it.
   */
  public endRequest(context: MessageContext, tc: TransactionContext, outcome: TransactionOutcome, error: Error | undefined, state: HandlerState): void | Promise<void> {
    void context; void tc; void outcome; void error; void state;
  }
}

export class BeginSnapshotTransactionDependencies {}

export function makeBeginSnapshotTransaction(context: MessageContext, _config: QueryEndpointConfig, environment: ServiceEnvironment, _dependencies: BeginSnapshotTransactionDependencies | undefined): Promise<BeginSnapshotTransaction> {
  void context; void environment;
  return Promise.resolve(new BeginSnapshotTransaction());
}
