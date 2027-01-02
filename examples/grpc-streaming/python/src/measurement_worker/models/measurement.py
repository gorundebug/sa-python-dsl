from dataclasses import dataclass


@dataclass(slots=True)
class Measurement:
    id: str = ""
    count: int = 0
    index: int = 0
    value: int = 0
