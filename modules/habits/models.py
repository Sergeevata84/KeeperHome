from dataclasses import dataclass


@dataclass
class Habit:
    id: int = 0
    name: str = ""
    category: str = ""
    done_today: bool = False
    streak: int = 0
    created_at: str = ""
