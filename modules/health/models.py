from dataclasses import dataclass


@dataclass
class HealthRecord:
    id: int = 0
    date: str = ""
    metric: str = ""
    value: float = 0.0
    notes: str = ""
    created_at: str = ""
