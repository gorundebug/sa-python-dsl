import type { ProcessStreamConfig } from "@gorundebug/tsservicelib/runtime/config/workflow";
import type {
  Collector,
  MessageContext,
  ServiceEnvironment,
  Stream,
  Transaction
} from "@gorundebug/tsservicelib/runtime/graph";
import {
  TransactionCollectorFunc,
  TransactionDecision,
  TransactionError
} from "@gorundebug/tsservicelib/runtime/graph";
import type { ProcessFunction } from "@gorundebug/tsservicelib/transformation";

import type { TransferRequest, TransferResult } from "#internal/types/index.generated.js";
import { failed } from "#internal/types/transfer-result.js";

/** Decide how the transaction ends and answer after it has ended. */
export class RunTransfer implements ProcessFunction<TransferRequest, TransferResult, Error> {
  public constructor(private readonly transfer: Transaction<TransferRequest, TransferResult>) {}

  public async process(
    context: MessageContext,
    _stream: Stream,
    value: Readonly<TransferRequest>,
    out: Collector<TransferResult>
  ): Promise<void> {
    let answer = failed("");
    try {
      await this.transfer.consume(
        context,
        value,
        new TransactionCollectorFunc((_context, result) => {
          answer = result;
          return result.kind === "completed"
            ? TransactionDecision.Commit
            : TransactionDecision.Rollback;
        })
      );
    } catch (error) {
      if (!(error instanceof TransactionError)) throw error;
      // A completed result is not an answer here: the commit did not happen or
      // is not confirmed.
      answer = failed(error.message);
    }
    await out.out(context, { ...answer, requestId: value.requestId });
  }
}

export class RunTransferDependencies {
  public constructor(public readonly transfer: Transaction<TransferRequest, TransferResult>) {}
}

export function makeRunTransfer(
  _context: MessageContext,
  _config: ProcessStreamConfig,
  _environment: ServiceEnvironment,
  dependencies: RunTransferDependencies | undefined
): Promise<RunTransfer> {
  if (dependencies === undefined) throw new Error("RunTransfer requires transfer");
  return Promise.resolve(new RunTransfer(dependencies.transfer));
}
