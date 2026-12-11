import type { MessageContext } from "@gorundebug/tsservicelib/runtime/graph";
import type { StorageRequest, StorageResult } from "#internal/types/index.generated.js";

import type { StreamContext } from "@gorundebug/tsservicelib/dataquery";

export interface HandlerState { requestId: string }
export interface Database { query_example_items: { key: string; value: Uint8Array } }

export async function finish(context: MessageContext, sc: StreamContext<StorageRequest, StorageResult, Error>, state: HandlerState | undefined,
  error: Error | undefined): Promise<void> {
  if (error !== undefined) { await sc.errorCollect(context, error); return; }
  if (state === undefined) throw new Error("Successful Query has no request state");
  await sc.collect(context, { requestId: state.requestId, kind: "completed", value: new Uint8Array() });
}
