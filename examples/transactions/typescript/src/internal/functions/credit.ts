import type { StatementStreamConfig } from "@gorundebug/tsservicelib/runtime/config/workflow";
import type { MessageContext, ServiceEnvironment } from "@gorundebug/tsservicelib/runtime/graph";
import type { BeginRequest, StreamContext } from "@gorundebug/tsservicelib/dataquery";
import type { RowsHandler } from "@gorundebug/tsservicelib/dataquery/postgresqlkysely";
import { sql, type CompiledQuery, type Kysely } from "kysely";

import type { TransferRequest, TransferResult } from "#internal/types/index.generated.js";

export type Database = Record<string, never>;
type CreditContext = StreamContext<TransferRequest, TransferResult, Error>;
/** The driver returns bigint as a string. */
interface Row {
  readonly balance: string;
}
interface CreditState {
  requestId: string;
  found: boolean;
}

/** Add the amount and read the balance of the source account. */
export class Credit implements RowsHandler<
  Database,
  CreditState,
  TransferRequest,
  Row,
  TransferResult,
  Error
> {
  public beginRequest(context: MessageContext): BeginRequest<CreditState> {
    return { context, state: { requestId: "", found: false } };
  }

  public buildQuery(
    _context: MessageContext,
    _sc: CreditContext,
    state: CreditState,
    value: TransferRequest,
    db: Kysely<Database>
  ): CompiledQuery<Row> {
    state.requestId = value.requestId;
    return sql<Row>`WITH credited AS (
        UPDATE accounts SET balance = balance + ${value.amount}
        WHERE id = ${value.destination} RETURNING id
      ) SELECT source.balance FROM credited, accounts AS source
      WHERE source.id = ${value.source}`.compile(db);
  }

  public handleRow(
    context: MessageContext,
    sc: CreditContext,
    state: CreditState,
    row: Row
  ): void | Promise<void> {
    state.found = true;
    return sc.collect(context, {
      kind: "completed",
      requestId: state.requestId,
      balance: Number(row.balance),
      detail: ""
    });
  }

  public endRequest(
    context: MessageContext,
    sc: CreditContext,
    error: Error | undefined,
    state: CreditState | undefined
  ): void | Promise<void> {
    // The debit is rolled back by the caller, who receives this error as a result.
    if (error === undefined && state?.found === false)
      error = new Error("the destination account does not exist");
    if (error !== undefined) return sc.errorCollect(context, error);
  }
}

export class CreditDependencies {}

export function makeCredit(
  _context: MessageContext,
  _config: StatementStreamConfig,
  _environment: ServiceEnvironment,
  _dependencies: CreditDependencies | undefined
): Promise<Credit> {
  return Promise.resolve(new Credit());
}
