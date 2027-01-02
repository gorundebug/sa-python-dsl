/** User-owned function implementation. The generator preserves this file. */
import type { CallGroupStreamConfig, Collector, MessageContext, ServiceEnvironment } from "@gorundebug/tsservicelib/runtime/graph";
import type { ComparePricesFunction, ComparePricesResults } from "./compare-prices.group.generated.js";


import type { Price } from "#internal/types/index.generated.js";

export class ComparePrices implements ComparePricesFunction {
  public results(context: MessageContext, value: Price, results: ComparePricesResults, out: Collector<Price>): void | Promise<void> {
    let best = 0n;
    for (const offer of [results.primary, results.secondary]) {
      if (offer.ok() && offer.value !== undefined && offer.value > 0n && (best === 0n || offer.value < best)) best = offer.value;
    }
    return out.out(context, best);
  }
}

export class ComparePricesDependencies {}

export async function makeComparePrices(context: MessageContext, config: CallGroupStreamConfig, environment: ServiceEnvironment, dependencies: ComparePricesDependencies | undefined): Promise<ComparePrices> {
  void context; void config; void environment; void dependencies;
  return new ComparePrices();
}
