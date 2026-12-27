import type { ProcessStreamConfig } from "@gorundebug/tsservicelib/runtime/config/workflow";
import type {
  Collector,
  MessageContext,
  ServiceEnvironment,
  Stream,
  SubStream
} from "@gorundebug/tsservicelib/runtime/graph";
import { SubStreamCollectorFunc } from "@gorundebug/tsservicelib/runtime/graph";
import type { ProcessFunction } from "@gorundebug/tsservicelib/transformation";

import type { TransferResult } from "#internal/types/index.generated.js";

/** Call Journal. The context carries the transaction, so Journal joins it. */
export class Record implements ProcessFunction<TransferResult, TransferResult, Error> {
  public constructor(private readonly journal: SubStream<TransferResult, TransferResult>) {}

  public async process(
    context: MessageContext,
    _stream: Stream,
    value: Readonly<TransferResult>,
    out: Collector<TransferResult>
  ): Promise<void> {
    let entry: TransferResult | undefined;
    await this.journal.consume(
      context,
      value,
      new SubStreamCollectorFunc((_context, result) => {
        entry = result;
        return true;
      })
    );
    if (entry !== undefined) await out.out(context, entry);
  }
}

export class RecordDependencies {
  public constructor(public readonly journal: SubStream<TransferResult, TransferResult>) {}
}

export function makeRecord(
  _context: MessageContext,
  _config: ProcessStreamConfig,
  _environment: ServiceEnvironment,
  dependencies: RecordDependencies | undefined
): Promise<Record> {
  if (dependencies === undefined) throw new Error("Record requires journal");
  return Promise.resolve(new Record(dependencies.journal));
}
