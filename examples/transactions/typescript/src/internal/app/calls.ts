import {
  makeRecord,
  makeRunTransfer,
  RecordDependencies,
  RunTransferDependencies
} from "../functions/index.generated.js";
import type { ServiceMakers, ServiceSubStreams } from "./graph.generated.js";

/**
 * Supply the entries that business functions call.
 *
 * Call it from customMakersInit in service.ts: installCallMakers(this, this.makers).
 */
export function installCallMakers(entries: ServiceSubStreams, makers: ServiceMakers): void {
  makers.runTransfer = (context, config, environment) => {
    const transfer = entries.getTransferTransaction();
    environment.registerSubStreamCall(transfer);
    return makeRunTransfer(context, config, environment, new RunTransferDependencies(transfer));
  };
  makers.record = (context, config, environment) => {
    const journal = entries.getJournalSubStream();
    environment.registerSubStreamCall(journal);
    return makeRecord(context, config, environment, new RecordDependencies(journal));
  };
}
