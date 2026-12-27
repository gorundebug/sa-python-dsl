import type { MapStreamConfig } from "@gorundebug/tsservicelib/runtime/config/workflow";
import type {
  Collector,
  MessageContext,
  ServiceEnvironment,
  Stream
} from "@gorundebug/tsservicelib/runtime/graph";
import type { MapFunction } from "@gorundebug/tsservicelib/transformation";

import type { TransferResult } from "#internal/types/index.generated.js";
import { failed } from "#internal/types/transfer-result.js";

/** Bring an error to the result, where the caller decides. */
export class FailedTransfer implements MapFunction<Error, TransferResult> {
  public map(
    context: MessageContext,
    _stream: Stream,
    value: Readonly<Error>,
    out: Collector<TransferResult>
  ): void | Promise<void> {
    return out.out(context, failed(value.message));
  }
}

export class FailedTransferDependencies {}

export function makeFailedTransfer(
  _context: MessageContext,
  _config: MapStreamConfig,
  _environment: ServiceEnvironment,
  _dependencies: FailedTransferDependencies | undefined
): Promise<FailedTransfer> {
  return Promise.resolve(new FailedTransfer());
}
