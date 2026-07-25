from core.storage import (
    save_schedule_entry as _save,
    get_schedule as _all,
    update_schedule_entry as _update,
    delete_schedule_entry as _delete,
    get_current_slot as _slot,
    is_person_busy,
    get_routine_context as _ctx,
)
from modules.routine.models import ScheduleEntry


class RoutineStorage:
    def add(self, person: str, time_start: str, time_end: str, activity: str, day_of_week: str = "", label: str = "") -> int:
        return _save(person, time_start, time_end, activity, day_of_week, label)

    def all(self, person: str = "") -> list[ScheduleEntry]:
        rows = _all(person)
        return [self._to_entry(r) for r in rows]

    def delete(self, entry_id: int) -> bool:
        return _delete(entry_id)

    def update(self, entry_id: int, **fields) -> bool:
        return _update(entry_id, **fields)

    def current_slot(self, person: str, day_of_week: str, current_time: str) -> ScheduleEntry | None:
        row = _slot(person, day_of_week, current_time)
        return self._to_entry(row) if row else None

    def is_busy(self, person: str, day_of_week: str, current_time: str) -> bool:
        return is_person_busy(person, day_of_week, current_time)

    def context(self) -> dict:
        return _ctx()

    def _to_entry(self, row: dict) -> ScheduleEntry:
        return ScheduleEntry(
            id=row["id"],
            person=row["person"],
            day_of_week=row.get("day_of_week", ""),
            time_start=row["time_start"],
            time_end=row["time_end"],
            activity=row["activity"],
            label=row.get("label", ""),
            created_at=row.get("created_at", ""),
        )
