/** User-owned function implementation. The generator preserves this file. */
import type { CallGroupStreamConfig, Collector, MessageContext, ServiceEnvironment } from "@gorundebug/tsservicelib/runtime/graph";
import type { NegotiatePricesFunction, NegotiatePricesResults } from "./negotiate-prices.group.generated.js";


import type { Price } from "#internal/types/index.generated.js";

export class NegotiatePrices implements NegotiatePricesFunction {
  public secondaryRequest(context: MessageContext, value: Price, done: NegotiatePricesResults): Price | Promise<Price> {
    void context;
    return done.primary.ok() && done.primary.value !== undefined && done.primary.value > 0n ? done.primary.value : value;
  }
  public results(context: MessageContext, value: Price, results: NegotiatePricesResults, out: Collector<Price>): void | Promise<void> {
    let best = 0n;
    for (const offer of [results.primary, results.secondary]) {
      if (offer.ok() && offer.value !== undefined && offer.value > 0n && (best === 0n || offer.value < best)) best = offer.value;
    }
    return out.out(context, best);
  }
}

export class NegotiatePricesDependencies {}

export async function makeNegotiatePrices(context: MessageContext, config: CallGroupStreamConfig, environment: ServiceEnvironment, dependencies: NegotiatePricesDependencies | undefined): Promise<NegotiatePrices> {
  void context; void config; void environment; void dependencies;
  return new NegotiatePrices();
}
