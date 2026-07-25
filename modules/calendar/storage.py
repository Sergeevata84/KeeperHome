from core.storage import (
    save_event as _save_event,
    get_event as _get_event,
    get_events_by_date as _get_by_date,
    get_events_by_date_range as _get_by_range,
    search_events as _search,
    update_event as _update,
    delete_event as _delete,
    get_upcoming_events as _upcoming,
    get_today_events_count,
)
from modules.calendar.models import Event


class EventStorage:
    def add(self, title: str, date: str, time: str = "", description: str = "", category: str = "") -> Event:
        event_id = _save_event(title, date, time, description, category)
        data = _get_event(event_id)
        return self._row_to_event(data)

    def get(self, event_id: int) -> Event | None:
        data = _get_event(event_id)
        return self._row_to_event(data) if data else None

    def by_date(self, date: str) -> list[Event]:
        rows = _get_by_date(date)
        return [self._row_to_event(r) for r in rows]

    def by_date_range(self, date_from: str, date_to: str) -> list[Event]:
        rows = _get_by_range(date_from, date_to)
        return [self._row_to_event(r) for r in rows]

    def search(self, query: str) -> list[Event]:
        rows = _search(query)
        return [self._row_to_event(r) for r in rows]

    def delete(self, event_id: int) -> bool:
        return _delete(event_id)

    def update(self, event_id: int, **fields) -> bool:
        return _update(event_id, **fields)

    def upcoming(self, limit: int = 5) -> list[Event]:
        rows = _upcoming(limit)
        return [self._row_to_event(r) for r in rows]

    def today_count(self) -> int:
        return get_today_events_count()

    def _row_to_event(self, row: dict) -> Event:
        return Event(
            id=row["id"],
            title=row["title"],
            date=row["date"],
            time=row.get("time", ""),
            description=row.get("description", ""),
            category=row.get("category", ""),
            completed=bool(row.get("completed", 0)),
            created_at=row.get("created_at", ""),
        )
