from dataclasses import dataclass


@dataclass
class Event:
    id: int = 0
    title: str = ""
    date: str = ""
    time: str = ""
    description: str = ""
    category: str = ""
    completed: bool = False
    created_at: str = ""
