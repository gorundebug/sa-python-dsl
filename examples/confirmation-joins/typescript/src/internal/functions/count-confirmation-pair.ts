import { err } from "@gorundebug/tsservicelib/runtime/graph";
/** User-owned function implementation. The generator preserves this file. */
import type { JoinStreamConfig } from "@gorundebug/tsservicelib/runtime/config/workflow";

import type {
  Collector,
  Logger,
  MessageContext,
  ServiceEnvironment,
  Stream,
} from "@gorundebug/tsservicelib/runtime/graph";
import type {
  JoinFunction,
} from "@gorundebug/tsservicelib/transformation";

import type { ConfirmationCount, ConfirmationReference } from "#internal/types/index.generated.js";

/** Emit the number of sources present, including provisional results when the join mode invokes the function early. Finish only when both sources are present; emit zero and finish on a storage error. */
export class CountConfirmationPair implements JoinFunction<ConfirmationReference, ConfirmationReference, ConfirmationReference, ConfirmationCount> {
  public constructor(private readonly logger: Logger) {}

  public async join(context: MessageContext, stream: Stream, key: ConfirmationReference, left: readonly Readonly<ConfirmationReference>[], right: readonly Readonly<ConfirmationReference>[], out: Collector<ConfirmationCount>, error: Error | undefined): Promise<boolean> {
    void stream; void key;
    if (error !== undefined) {
      this.logger.error(context, "confirmation storage failed", err(error));
      await out.out(context, 0n);
      return true;
    }
    const count = BigInt(Number(left.length > 0) + Number(right.length > 0));
    await out.out(context, count);
    return count === 2n;
  }
}

/** Construct CountConfirmationPair asynchronously while the service graph is initialized. */
export class CountConfirmationPairDependencies {}

export function makeCountConfirmationPair(
  context: MessageContext,
  _config: JoinStreamConfig,
  environment: ServiceEnvironment,
  dependencies: CountConfirmationPairDependencies | undefined,
): Promise<CountConfirmationPair> {
  void context; void environment; void dependencies;
  return new Promise((resolve) => {
    resolve(new CountConfirmationPair(environment.log()));
  });
}
