from dataclasses import dataclass


@dataclass(slots=True)
class TransferRequest:
    # Unique to a transfer.
    request_id: str
    source: str
    destination: str
    amount: int
