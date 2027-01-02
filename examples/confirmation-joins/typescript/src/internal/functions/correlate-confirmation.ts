/** User-owned function implementation. The generator preserves this file. */
import type { KeyByStreamConfig } from "@gorundebug/tsservicelib/runtime/config/workflow";

import type {
  Collector,
  MessageContext,
  ServiceEnvironment,
  Stream,
} from "@gorundebug/tsservicelib/runtime/graph";
import type {
  KeyByFunction,
} from "@gorundebug/tsservicelib/transformation";
import type { KeyValue } from "@gorundebug/tsservicelib/runtime/graph";

import type { ConfirmationReference } from "#internal/types/index.generated.js";

/** Use the unique reconciliation reference as the key; preserve the confirmation value. */
export class CorrelateConfirmation implements KeyByFunction<ConfirmationReference, ConfirmationReference, ConfirmationReference> {
  public keyBy(context: MessageContext, stream: Stream, value: Readonly<ConfirmationReference>, out: Collector<KeyValue<ConfirmationReference, ConfirmationReference>>): void | Promise<void> {
    void stream;
    return out.out(context, { key: value, value });
  }
}

/** Construct CorrelateConfirmation asynchronously while the service graph is initialized. */
export class CorrelateConfirmationDependencies {}

export function makeCorrelateConfirmation(
  context: MessageContext,
  _config: KeyByStreamConfig,
  environment: ServiceEnvironment,
  dependencies: CorrelateConfirmationDependencies | undefined,
): Promise<CorrelateConfirmation> {
  void context; void environment; void dependencies;
  return new Promise((resolve) => {
    resolve(new CorrelateConfirmation());
  });
}
