from dataclasses import dataclass


@dataclass(slots=True)
class QuoteMessage:
    id: str
    text: str
