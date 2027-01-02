/** User-owned function implementation. The generator preserves this file. */
import type { MapStreamConfig } from "@gorundebug/tsservicelib/runtime/config/workflow";

import type {
  Collector,
  MessageContext,
  ServiceEnvironment,
  Stream,
} from "@gorundebug/tsservicelib/runtime/graph";
import type {
  MapFunction,
} from "@gorundebug/tsservicelib/transformation";

import type { Price } from "#internal/types/index.generated.js";

/** Return the requested reference price plus two cents. */
export class PrimaryOffer implements MapFunction<Price, Price> {
  public map(context: MessageContext, stream: Stream, value: Readonly<Price>, out: Collector<Price>): void | Promise<void> {
    void stream;
    return out.out(context, value + 2n);
  }
}

/** Construct PrimaryOffer asynchronously while the service graph is initialized. */
export class PrimaryOfferDependencies {}

export function makePrimaryOffer(
  context: MessageContext,
  _config: MapStreamConfig,
  environment: ServiceEnvironment,
  dependencies: PrimaryOfferDependencies | undefined,
): Promise<PrimaryOffer> {
  void context; void environment; void dependencies;
  return new Promise((resolve) => {
    resolve(new PrimaryOffer());
  });
}
