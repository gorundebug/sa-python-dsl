import type { QueryEndpointConfig } from "@gorundebug/tsservicelib/runtime/config/workflow";
/** User-owned Query implementation. The generator preserves this file. */
import type { MessageContext, RuntimeEnvironment } from "@gorundebug/tsservicelib/runtime/graph";
import type { BeginRequest, StreamContext } from "@gorundebug/tsservicelib/dataquery";
import type { ExecuteHandler } from "@gorundebug/tsservicelib/dataquery/postgresqlkysely";
import type { CompiledQuery, Kysely, QueryResult } from "kysely";

import type { StorageRequest, StorageResult } from "#internal/types/index.generated.js";

/** Define the database tables, selected row and per-request state here. */
import type { Database } from "./query-state.js";
export type { Database } from "./query-state.js";
type Row = import("kysely").InsertResult;
import { finish, type HandlerState } from "./query-state.js";

/** Build and execute Execute using the connector's native request contract. Use the supplied context and maker-owned shared client. Map native results to StorageResult, preserving RequestID. EndRequest emits Kind=completed only on success; failures go to the error collector. Never retry unknown writes or partial output. No schema/bucket creation. */
export class ExecuteQuery implements ExecuteHandler<Database, HandlerState, StorageRequest, Row, StorageResult, Error> {
  public beginRequest(context: MessageContext, _sc: StreamContext<StorageRequest, StorageResult, Error>): BeginRequest<HandlerState> {
    return { context, state: { requestId: "" } };
  }

  public buildQuery(context: MessageContext, _sc: StreamContext<StorageRequest, StorageResult, Error>, state: HandlerState, value: StorageRequest, db: Kysely<Database>): CompiledQuery<Row> {
    state.requestId = value.requestId;
    return db.insertInto("query_example_items").values({ key: value.key, value: value.value })
      .onConflict((conflict) => conflict.column("key").doUpdateSet({ value: value.value })).compile();
  }
  public async handleResult(context: MessageContext, sc: StreamContext<StorageRequest, StorageResult, Error>, state: HandlerState, result: QueryResult<Row>): Promise<void> {
    await sc.collect(context, { requestId: state.requestId, kind: "command", value: Buffer.from(String(result.numAffectedRows ?? 0n)) });
  }

  /** Map errors and optionally emit application completion through StreamContext. */
  public async endRequest(context: MessageContext, sc: StreamContext<StorageRequest, StorageResult, Error>, error: Error | undefined, state: HandlerState | undefined): Promise<void> {
    await finish(context, sc, state, error);
  }
}

export class ExecuteQueryDependencies {}

export function makeExecuteQuery(
    context: MessageContext,
    _config: QueryEndpointConfig,
    environment: RuntimeEnvironment,
    _dependencies: ExecuteQueryDependencies | undefined,
): Promise<ExecuteQuery> {
  void context; void environment;
  return Promise.resolve(new ExecuteQuery());
}
