import { err } from "@gorundebug/tsservicelib/runtime/graph";
/** User-owned function implementation. The generator preserves this file. */
import type { MultiJoinStreamConfig } from "@gorundebug/tsservicelib/runtime/config/workflow";

import type {
  Collector,
  Logger,
  MessageContext,
  ServiceEnvironment,
  Stream,
} from "@gorundebug/tsservicelib/runtime/graph";
import type {
  MultiJoinFunction,
} from "@gorundebug/tsservicelib/transformation";

import type { ConfirmationCount, ConfirmationReference } from "#internal/types/index.generated.js";

/** Emit three only when all three independent sources have arrived. Finish then; emit zero and finish on a storage error. */
export class CountConfirmationTriple implements MultiJoinFunction<ConfirmationReference, unknown, ConfirmationCount> {
  public constructor(private readonly logger: Logger) {}

  public async multiJoin(context: MessageContext, stream: Stream, key: ConfirmationReference, values: readonly [readonly Readonly<unknown>[], ...(readonly (readonly unknown[])[])], out: Collector<ConfirmationCount>, error: Error | undefined): Promise<boolean> {
    void stream; void key;
    if (error !== undefined) {
      this.logger.error(context, "confirmation storage failed", err(error));
      await out.out(context, 0n);
      return true;
    }
    if (values.length < 3 || !values.slice(0, 3).every(items => items.length > 0)) return false;
    await out.out(context, 3n);
    return true;
  }
}

/** Construct CountConfirmationTriple asynchronously while the service graph is initialized. */
export class CountConfirmationTripleDependencies {}

export function makeCountConfirmationTriple(
  context: MessageContext,
  _config: MultiJoinStreamConfig,
  environment: ServiceEnvironment,
  dependencies: CountConfirmationTripleDependencies | undefined,
): Promise<CountConfirmationTriple> {
  void context; void environment; void dependencies;
  return new Promise((resolve) => {
    resolve(new CountConfirmationTriple(environment.log()));
  });
}
