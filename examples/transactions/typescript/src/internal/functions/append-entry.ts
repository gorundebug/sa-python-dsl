import type { StatementStreamConfig } from "@gorundebug/tsservicelib/runtime/config/workflow";
import type { MessageContext, ServiceEnvironment } from "@gorundebug/tsservicelib/runtime/graph";
import type { BeginRequest, StreamContext } from "@gorundebug/tsservicelib/dataquery";
import type { ExecuteHandler } from "@gorundebug/tsservicelib/dataquery/postgresqlkysely";
import { sql, type CompiledQuery, type Kysely } from "kysely";

import type { TransferResult } from "#internal/types/index.generated.js";

export type Database = Record<string, never>;
type AppendEntryContext = StreamContext<TransferResult, TransferResult, Error>;
interface AppendEntryState {
  entry?: TransferResult;
}

/** Record a transfer. The primary key rejects a repeated request. */
export class AppendEntry implements ExecuteHandler<
  Database,
  AppendEntryState,
  TransferResult,
  unknown,
  TransferResult,
  Error
> {
  public beginRequest(context: MessageContext): BeginRequest<AppendEntryState> {
    return { context, state: {} };
  }

  public buildQuery(
    _context: MessageContext,
    _sc: AppendEntryContext,
    state: AppendEntryState,
    value: TransferResult,
    db: Kysely<Database>
  ): CompiledQuery {
    state.entry = value;
    return sql`INSERT INTO journal (request_id, source_balance)
      VALUES (${value.requestId}, ${value.balance})`.compile(db);
  }

  public handleResult(
    context: MessageContext,
    sc: AppendEntryContext,
    state: AppendEntryState
  ): void | Promise<void> {
    if (state.entry !== undefined) return sc.collect(context, state.entry);
  }

  public endRequest(
    context: MessageContext,
    sc: AppendEntryContext,
    error: Error | undefined
  ): void | Promise<void> {
    if (error !== undefined) return sc.errorCollect(context, error);
  }
}

export class AppendEntryDependencies {}

export function makeAppendEntry(
  _context: MessageContext,
  _config: StatementStreamConfig,
  _environment: ServiceEnvironment,
  _dependencies: AppendEntryDependencies | undefined
): Promise<AppendEntry> {
  return Promise.resolve(new AppendEntry());
}
