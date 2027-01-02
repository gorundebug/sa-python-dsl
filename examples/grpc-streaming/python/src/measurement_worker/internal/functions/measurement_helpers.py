from dataclasses import dataclass, field

from measurement_worker.models.measurement import Measurement


@dataclass
class MeasurementState:
    received: int = 0
    aggregate: Measurement = field(default_factory=Measurement)


def validate_measurement(value: Measurement) -> None:
    if not value.id or not 1 <= value.count <= 32:
        raise ValueError("Invalid measurement ID or count")


def measurement_key(value: Measurement) -> str:
    return f"{value.id}:{value.index}"
