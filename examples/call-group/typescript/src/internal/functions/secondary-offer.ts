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

/** Return the requested reference price minus one cent. */
export class SecondaryOffer implements MapFunction<Price, Price> {
  public map(context: MessageContext, stream: Stream, value: Readonly<Price>, out: Collector<Price>): void | Promise<void> {
    void stream;
    return out.out(context, value - 1n);
  }
}

/** Construct SecondaryOffer asynchronously while the service graph is initialized. */
export class SecondaryOfferDependencies {}

export function makeSecondaryOffer(
  context: MessageContext,
  _config: MapStreamConfig,
  environment: ServiceEnvironment,
  dependencies: SecondaryOfferDependencies | undefined,
): Promise<SecondaryOffer> {
  void context; void environment; void dependencies;
  return new Promise((resolve) => {
    resolve(new SecondaryOffer());
  });
}
