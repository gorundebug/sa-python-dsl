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

import type { Event } from "#internal/types/index.generated.js";

/** Preserve ID and trim and uppercase the value. */
export class NormalizeEvent implements MapFunction<Event, Event> {
  public map(context: MessageContext, stream: Stream, value: Readonly<Event>, out: Collector<Event>): void | Promise<void> {
    void stream;
    return out.out(context, { id: value.id, value: value.value.trim().toUpperCase() });
  }
}

/** Construct NormalizeEvent asynchronously while the service graph is initialized. */
export class NormalizeEventDependencies {}

export function makeNormalizeEvent(
  context: MessageContext,
  _config: MapStreamConfig,
  environment: ServiceEnvironment,
  dependencies: NormalizeEventDependencies | undefined,
): Promise<NormalizeEvent> {
  void context; void environment; void dependencies;
  return new Promise((resolve) => {
    resolve(new NormalizeEvent());
  });
}

