from dataclasses import dataclass


@dataclass
class ScheduleEntry:
    id: int = 0
    person: str = ""
    day_of_week: str = ""
    time_start: str = ""
    time_end: str = ""
    activity: str = ""
    label: str = ""
    created_at: str = ""


PERSON_NAMES = {
    "me": "Я",
    "child": "Ребёнок",
    "family": "Семья",
}
