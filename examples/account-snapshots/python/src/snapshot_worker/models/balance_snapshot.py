from dataclasses import dataclass


@dataclass(slots=True)
class BalanceSnapshot:
    account_id: str = ""
    found: bool = False
    balance: int = 0
    isolation: str = ""
    read_only: bool = False
    failure: str = ""
