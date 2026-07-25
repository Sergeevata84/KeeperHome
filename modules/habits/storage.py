from core.storage import (
    save_habit as _save,
    get_habits as _all,
    update_habit as _update,
    delete_habit as _delete,
    log_habit as _log,
    get_today_habits as _today,
    get_habit_streak as _streak,
    get_habit_count,
    get_today_habits_completed,
)
from modules.habits.models import Habit


class HabitStorage:
    def add(self, name: str, category: str = "") -> int:
        return _save(name, category)

    def all(self) -> list[Habit]:
        rows = _all()
        return [self._row_to_habit(r) for r in rows]

    def delete(self, habit_id: int) -> bool:
        return _delete(habit_id)

    def update(self, habit_id: int, name: str, category: str = "") -> bool:
        return _update(habit_id, name, category)

    def log(self, habit_id: int, date: str) -> bool:
        return _log(habit_id, date)

    def today(self) -> list[Habit]:
        rows = _today()
        return [self._row_to_habit(r) for r in rows]

    def streak(self, habit_id: int) -> int:
        return _streak(habit_id)

    def habit_count(self) -> int:
        return get_habit_count()

    def today_completed(self) -> int:
        return get_today_habits_completed()

    def status_line(self) -> str:
        total = self.habit_count()
        done = self.today_completed()
        from core.formatting import plural_ru
        dw = plural_ru(done, "выполнено", "выполнена", "выполнены", "выполнено")
        tw = plural_ru(total, "привычек", "привычка", "привычки", "привычек")
        return f"{done}/{total} {dw}" if total else "нет привычек"

    def _row_to_habit(self, row: dict) -> Habit:
        hid = row["id"]
        return Habit(
            id=hid,
            name=row["name"],
            category=row.get("category", ""),
            done_today=bool(row.get("done_today", 0)),
            streak=self.streak(hid),
            created_at=row.get("created_at", ""),
        )
