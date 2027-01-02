/** User-owned Statement implementation. The generator preserves this file. */
import type { StatementStreamConfig } from "@gorundebug/tsservicelib/runtime/config/workflow";
import type { MessageContext, ServiceEnvironment } from "@gorundebug/tsservicelib/runtime/graph";
import type { BeginRequest, StreamContext } from "@gorundebug/tsservicelib/dataquery";
import type { RowsHandler } from "@gorundebug/tsservicelib/dataquery/postgresqlkysely";
import { sql, type CompiledQuery, type Kysely } from "kysely";

import type { AccountIdentifier, BalanceSnapshot } from "#internal/types/index.generated.js";

/** Define the database tables, selected row and per-request state here. */
export type Database = Record<string, never>;
interface Row {
  readonly account_id: string;
  readonly found: boolean;
  readonly balance: string;
  readonly isolation: string;
  readonly read_only: boolean;
}
type HandlerState = Record<string, unknown>;

/** Read the requested account's balance and the actual PostgreSQL transaction isolation and read-only state. Return a result even when the account does not exist. */
export class ReadBalance implements RowsHandler<Database, HandlerState, AccountIdentifier, Row, BalanceSnapshot, Error> {
  // One operation on the connection of the enclosing Transaction. A failed one
  // does not end the call: send its error to the error output and let the graph
  // bring the caller to a decision.
  public beginRequest(context: MessageContext, sc: StreamContext<AccountIdentifier, BalanceSnapshot, Error>): BeginRequest<HandlerState> {
    void sc;
    return { context, state: {} };
  }

  public buildQuery(context: MessageContext, sc: StreamContext<AccountIdentifier, BalanceSnapshot, Error>, state: HandlerState, value: AccountIdentifier, db: Kysely<Database>): CompiledQuery<Row> {
    void context; void sc; void state;
    return sql<Row>`SELECT requested.id AS account_id, account.id IS NOT NULL AS found, COALESCE(account.balance, 0) AS balance, current_setting('transaction_isolation') AS isolation, current_setting('transaction_read_only') = 'on' AS read_only FROM (SELECT ${value}::text AS id) requested LEFT JOIN accounts account ON account.id = requested.id`.compile(db);
  }
  public handleRow(context: MessageContext, sc: StreamContext<AccountIdentifier, BalanceSnapshot, Error>, state: HandlerState, row: Row): void | Promise<void> {
    void state;
    return sc.collect(context, {accountId: row.account_id, found: row.found, balance: BigInt(row.balance), isolation: row.isolation, readOnly: row.read_only, failure: ""});
  }

  /** Map errors and optionally emit application completion through sc.collect. */
  public endRequest(context: MessageContext, sc: StreamContext<AccountIdentifier, BalanceSnapshot, Error>, error: Error | undefined, state: HandlerState | undefined): void | Promise<void> {
    void state;
    if (error !== undefined) return sc.errorCollect(context, error);
  }
}

export class ReadBalanceDependencies {}

export function makeReadBalance(context: MessageContext, _config: StatementStreamConfig, environment: ServiceEnvironment, _dependencies: ReadBalanceDependencies | undefined): Promise<ReadBalance> {
  void context; void environment;
  return Promise.resolve(new ReadBalance());
}
