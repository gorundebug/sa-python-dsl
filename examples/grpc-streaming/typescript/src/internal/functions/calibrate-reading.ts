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

import type { Measurement } from "#internal/types/index.generated.js";

/** Increase a measurement by one, preserving correlation and count. */
export class CalibrateReading implements MapFunction<Measurement, Measurement> {
  public map(context: MessageContext, stream: Stream, value: Readonly<Measurement>, out: Collector<Measurement>): void | Promise<void> {
    void stream;
    return out.out(context, { ...value, value: value.value + 1 });
  }
}

/** Construct CalibrateReading asynchronously while the service graph is initialized. */
export class CalibrateReadingDependencies {}

export function makeCalibrateReading(
  context: MessageContext,
  _config: MapStreamConfig,
  environment: ServiceEnvironment,
  dependencies: CalibrateReadingDependencies | undefined,
): Promise<CalibrateReading> {
  void context; void environment; void dependencies;
  return new Promise((resolve) => {
    resolve(new CalibrateReading());
  });
}

