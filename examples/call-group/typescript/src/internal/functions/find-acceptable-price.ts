/** User-owned function implementation. The generator preserves this file. */
import type { CallGroupStreamConfig, Collector, MessageContext, ServiceEnvironment } from "@gorundebug/tsservicelib/runtime/graph";
import type { FindAcceptablePriceFunction, FindAcceptablePriceResults } from "./find-acceptable-price.group.generated.js";


import type { Price } from "#internal/types/index.generated.js";

export class FindAcceptablePrice implements FindAcceptablePriceFunction {
  public done(context: MessageContext, value: Price, results: FindAcceptablePriceResults): boolean {
    void context;
    return [results.primary, results.secondary].some(offer => offer.ok() && offer.value !== undefined && offer.value > 0n && offer.value <= value);
  }
  public results(context: MessageContext, value: Price, results: FindAcceptablePriceResults, out: Collector<Price>): void | Promise<void> {
    let best = 0n;
    for (const offer of [results.primary, results.secondary]) {
      if (offer.ok() && offer.value !== undefined && offer.value > 0n && offer.value <= value && (best === 0n || offer.value < best)) best = offer.value;
    }
    return out.out(context, best);
  }
}

export class FindAcceptablePriceDependencies {}

export async function makeFindAcceptablePrice(context: MessageContext, config: CallGroupStreamConfig, environment: ServiceEnvironment, dependencies: FindAcceptablePriceDependencies | undefined): Promise<FindAcceptablePrice> {
  void context; void config; void environment; void dependencies;
  return new FindAcceptablePrice();
}
