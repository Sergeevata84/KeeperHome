from core.storage import (
    save_health_record as _save,
    get_health_records_by_date as _by_date,
    get_health_records_by_range as _by_range,
    get_latest_health_record as _latest,
    delete_health_record as _delete,
    get_today_health_count,
)
from modules.health.models import HealthRecord


class HealthStorage:
    def add(self, date: str, metric: str, value: float = 0, notes: str = "") -> int:
        return _save(date, metric, value, notes)

    def by_date(self, date: str) -> list[HealthRecord]:
        rows = _by_date(date)
        return [self._row_to_record(r) for r in rows]

    def by_range(self, date_from: str, date_to: str) -> list[HealthRecord]:
        rows = _by_range(date_from, date_to)
        return [self._row_to_record(r) for r in rows]

    def latest(self, metric: str) -> HealthRecord | None:
        row = _latest(metric)
        return self._row_to_record(row) if row else None

    def today_count(self) -> int:
        return get_today_health_count()

    def delete(self, record_id: int) -> bool:
        return _delete(record_id)

    def _row_to_record(self, row: dict) -> HealthRecord:
        return HealthRecord(
            id=row["id"],
            date=row["date"],
            metric=row["metric"],
            value=float(row.get("value", 0)),
            notes=row.get("notes", ""),
            created_at=row.get("created_at", ""),
        )
