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

import type { QuoteMessage } from "#internal/types/index.generated.js";

/** Remove surrounding whitespace and convert ASCII letters to upper case. */
export class NormalizeQuote implements MapFunction<QuoteMessage, QuoteMessage> {
  public constructor(private readonly prefix = "") {}
  public map(context: MessageContext, stream: Stream, value: Readonly<QuoteMessage>, out: Collector<QuoteMessage>): void | Promise<void> {
    void stream;
    return out.out(context, {id: value.id, text: this.prefix + value.text.trim().toUpperCase()});
  }
}

/** Construct NormalizeQuote asynchronously while the service graph is initialized. */
export class NormalizeQuoteDependencies {}

export function makeNormalizeQuote(
  context: MessageContext,
  config: MapStreamConfig,
  environment: ServiceEnvironment,
  dependencies: NormalizeQuoteDependencies | undefined,
): Promise<NormalizeQuote> {
  void context; void environment; void dependencies;
  return new Promise((resolve) => {
    resolve(new NormalizeQuote(config.properties.string("prefix", "")));
  });
}
