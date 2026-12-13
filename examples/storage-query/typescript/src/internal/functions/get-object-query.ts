import type { QueryEndpointConfig } from "@gorundebug/tsservicelib/runtime/config/workflow";
import { Readable } from "node:stream";
/** User-owned Query implementation. The generator preserves this file. */
import type { MessageContext, RuntimeEnvironment } from "@gorundebug/tsservicelib/runtime/graph";
import type { BeginRequest, StreamContext } from "@gorundebug/tsservicelib/dataquery";
import type { GetObjectHandler } from "@gorundebug/tsservicelib/dataquery/s3aws";
import type { GetObjectCommandInput, GetObjectCommandOutput } from "@aws-sdk/client-s3";

import type { StorageRequest, StorageResult } from "#internal/types/index.generated.js";

/** Define the per-request state here. */
import { finish, type HandlerState } from "./query-state.js";

/** Build and execute GetObject using the connector's native request contract. Use the supplied context and maker-owned shared client. Map native results to StorageResult, preserving RequestID. EndRequest emits Kind=completed only on success; failures go to the error collector. Never retry unknown writes or partial output. No schema/bucket creation. */
export class GetObjectQuery implements GetObjectHandler<HandlerState, StorageRequest, StorageResult, Error> {
  public beginRequest(context: MessageContext, _sc: StreamContext<StorageRequest, StorageResult, Error>): BeginRequest<HandlerState> {
    return { context, state: { requestId: "" } };
  }

  public buildRequest(context: MessageContext, _sc: StreamContext<StorageRequest, StorageResult, Error>, state: HandlerState, value: StorageRequest): GetObjectCommandInput {
    state.requestId = value.requestId;
    return { Bucket: "query-example", Key: value.key };
  }

  /** Consume native response resources within this call; do not retain them. */
  public async handleResult(context: MessageContext, sc: StreamContext<StorageRequest, StorageResult, Error>, state: HandlerState, result: GetObjectCommandOutput): Promise<void> {
    if (!(result.Body instanceof Readable)) throw new Error("Expected a Node S3 response body");
    for await (const chunk of result.Body) {
      context.signal().throwIfAborted();
      await sc.collect(context, { requestId: state.requestId, kind: "object", value: Buffer.from(chunk) });
    }
  }

  /** Map errors and optionally emit application completion through StreamContext. */
  public async endRequest(context: MessageContext, sc: StreamContext<StorageRequest, StorageResult, Error>, error: Error | undefined, state: HandlerState | undefined): Promise<void> {
    await finish(context, sc, state, error);
  }
}

export class GetObjectQueryDependencies {}

export function makeGetObjectQuery(
    context: MessageContext,
    _config: QueryEndpointConfig,
    environment: RuntimeEnvironment,
    _dependencies: GetObjectQueryDependencies | undefined,
): Promise<GetObjectQuery> {
  void context; void environment;
  return Promise.resolve(new GetObjectQuery());
}
