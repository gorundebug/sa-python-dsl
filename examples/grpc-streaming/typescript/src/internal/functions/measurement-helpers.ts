import type { Measurement } from "#internal/types/index.generated.js";

export class MeasurementState {
  received = 0;
  aggregate: Measurement = { id: "", count: 0, index: 0, value: 0 };
}

export function validateMeasurement(value: Readonly<Measurement>): void {
  if (!value.id || value.count < 1 || value.count > 32) {
    throw new Error("Invalid measurement ID or count");
  }
}

export function measurementKey(value: Readonly<Measurement>): string {
  return `${value.id}:${value.index}`;
}
