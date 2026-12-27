from dataclasses import dataclass

COMPLETED = "completed"
FAILED = "failed"


@dataclass(slots=True)
class TransferResult:
    kind: str
    request_id: str = ""
    # Balance of the source account after the transfer.
    balance: int = 0
    # The reason of a failure.
    detail: str = ""
