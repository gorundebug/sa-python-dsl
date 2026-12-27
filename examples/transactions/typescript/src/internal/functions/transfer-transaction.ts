import type { QueryEndpointConfig } from "@gorundebug/tsservicelib/runtime/config/workflow";
import type { MessageContext, ServiceEnvironment } from "@gorundebug/tsservicelib/runtime/graph";
import type { BeginTransaction, TransactionContext } from "@gorundebug/tsservicelib/dataquery";
import type { TransactionHandler } from "@gorundebug/tsservicelib/dataquery/postgresqlkysely";

import type { TransferRequest } from "#internal/types/index.generated.js";

/** Refuse a transfer with a non-positive amount before a transaction is opened. */
export class TransferTransaction implements TransactionHandler<undefined, TransferRequest> {
  public beginRequest(
    context: MessageContext,
    _tc: TransactionContext,
    value: TransferRequest
  ): BeginTransaction<undefined> {
    if (value.amount <= 0) throw new Error("the amount of a transfer must be positive");
    return { context, state: undefined };
  }

  public endRequest(): void {
    // Nothing to record: the caller receives the same outcome.
  }
}

export class TransferTransactionDependencies {}

export function makeTransferTransaction(
  _context: MessageContext,
  _config: QueryEndpointConfig,
  _environment: ServiceEnvironment,
  _dependencies: TransferTransactionDependencies | undefined
): Promise<TransferTransaction> {
  return Promise.resolve(new TransferTransaction());
}
