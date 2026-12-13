import type { QueryEndpointConfig } from "@gorundebug/tsservicelib/runtime/config/workflow";
/** User-owned Query implementation. The generator preserves this file. */
import type { MessageContext, RuntimeEnvironment } from "@gorundebug/tsservicelib/runtime/graph";
import type { BeginRequest, StreamContext } from "@gorundebug/tsservicelib/dataquery";
import type { HeadObjectHandler } from "@gorundebug/tsservicelib/dataquery/s3aws";
import type { HeadObjectCommandInput, HeadObjectCommandOutput } from "@aws-sdk/client-s3";

import type { StorageRequest, StorageResult } from "#internal/types/index.generated.js";

/** Define the per-request state here. */
import { finish, type HandlerState } from "./query-state.js";

/** Build and execute HeadObject using the connector's native request contract. Use the supplied context and maker-owned shared client. Map native results to StorageResult, preserving RequestID. EndRequest emits Kind=completed only on success; failures go to the error collector. Never retry unknown writes or partial output. No schema/bucket creation. */
export class HeadObjectQuery implements HeadObjectHandler<HandlerState, StorageRequest, StorageResult, Error> {
  public beginRequest(context: MessageContext, _sc: StreamContext<StorageRequest, StorageResult, Error>): BeginRequest<HandlerState> {
    return { context, state: { requestId: "" } };
  }

  public buildRequest(context: MessageContext, _sc: StreamContext<StorageRequest, StorageResult, Error>, state: HandlerState, value: StorageRequest): HeadObjectCommandInput {
    state.requestId = value.requestId;
    return { Bucket: "query-example", Key: value.key };
  }

  /** Consume native response resources within this call; do not retain them. */
  public async handleResult(context: MessageContext, sc: StreamContext<StorageRequest, StorageResult, Error>, state: HandlerState, result: HeadObjectCommandOutput): Promise<void> {
    await sc.collect(context, { requestId: state.requestId, kind: "object", value: Buffer.from(JSON.stringify({ size: result.ContentLength, etag: result.ETag ?? "" })) });
  }

  /** Map errors and optionally emit application completion through StreamContext. */
  public async endRequest(context: MessageContext, sc: StreamContext<StorageRequest, StorageResult, Error>, error: Error | undefined, state: HandlerState | undefined): Promise<void> {
    await finish(context, sc, state, error);
  }
}

export class HeadObjectQueryDependencies {}

export function makeHeadObjectQuery(
    context: MessageContext,
    _config: QueryEndpointConfig,
    environment: RuntimeEnvironment,
    _dependencies: HeadObjectQueryDependencies | undefined,
): Promise<HeadObjectQuery> {
  void context; void environment;
  return Promise.resolve(new HeadObjectQuery());
}
