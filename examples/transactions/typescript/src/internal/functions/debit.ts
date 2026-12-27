import type { StatementStreamConfig } from "@gorundebug/tsservicelib/runtime/config/workflow";
import type { MessageContext, ServiceEnvironment } from "@gorundebug/tsservicelib/runtime/graph";
import type { BeginRequest, StreamContext } from "@gorundebug/tsservicelib/dataquery";
import type { ExecuteHandler } from "@gorundebug/tsservicelib/dataquery/postgresqlkysely";
import { sql, type CompiledQuery, type Kysely, type QueryResult } from "kysely";

import type { TransferRequest } from "#internal/types/index.generated.js";

export type Database = Record<string, never>;
type DebitContext = StreamContext<TransferRequest, TransferRequest, Error>;
interface DebitState {
  request?: TransferRequest;
}

/** Subtract the amount when the balance allows it. */
export class Debit implements ExecuteHandler<
  Database,
  DebitState,
  TransferRequest,
  unknown,
  TransferRequest,
  Error
> {
  public beginRequest(context: MessageContext): BeginRequest<DebitState> {
    return { context, state: {} };
  }

  public buildQuery(
    _context: MessageContext,
    _sc: DebitContext,
    state: DebitState,
    value: TransferRequest,
    db: Kysely<Database>
  ): CompiledQuery {
    state.request = value;
    return sql`UPDATE accounts SET balance = balance - ${value.amount}
      WHERE id = ${value.source} AND balance >= ${value.amount}`.compile(db);
  }

  public handleResult(
    context: MessageContext,
    sc: DebitContext,
    state: DebitState,
    result: QueryResult<unknown>
  ): void | Promise<void> {
    // Also covers an unknown source account.
    if (!result.numAffectedRows || state.request === undefined)
      throw new Error("the source account has insufficient funds");
    // A value collected here reaches Credit after Debit has freed the connection.
    return sc.collect(context, state.request);
  }

  public endRequest(
    context: MessageContext,
    sc: DebitContext,
    error: Error | undefined
  ): void | Promise<void> {
    if (error !== undefined) return sc.errorCollect(context, error);
  }
}

export class DebitDependencies {}

export function makeDebit(
  _context: MessageContext,
  _config: StatementStreamConfig,
  _environment: ServiceEnvironment,
  _dependencies: DebitDependencies | undefined
): Promise<Debit> {
  return Promise.resolve(new Debit());
}
