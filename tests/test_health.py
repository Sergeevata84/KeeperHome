import pytest
from datetime import date, timedelta
from core.storage import get_db, get_today_health_count
from modules.health.storage import HealthStorage
from modules.health.module import HealthModule


@pytest.fixture(autouse=True)
def clean_db():
    conn = get_db()
    conn.execute("DELETE FROM health_records")
    conn.execute("DELETE FROM sqlite_sequence WHERE name = 'health_records'")
    conn.commit()
    conn.close()


def make_module() -> HealthModule:
    return HealthModule()


def test_log_weight():
    m = make_module()
    res = m.handle("запиши вес 75", {})
    assert "вес" in res
    assert "75" in res or "Записал" in res


def test_log_water():
    m = make_module()
    res = m.handle("запиши воду 8", {})
    assert "вода" in res or "Воду" in res or "Вода" in res or "💧" in res
    assert "8" in res or "Записал" in res


def test_log_sleep():
    m = make_module()
    res = m.handle("запиши сон 7", {})
    assert "сон" in res or "Сон" in res or "🌙" in res


def test_log_unknown_metric():
    m = make_module()
    res = m.handle("запиши что-то непонятное", {})
    assert "запиши" in res or "Например" in res


def test_show_today():
    hs = HealthStorage()
    hs.add(date.today().isoformat(), "вес", 75)
    m = make_module()
    res = m.handle("сегодня", {})
    assert "вес" in res
    assert "75" in res


def test_show_today_empty():
    m = make_module()
    res = m.handle("сегодня", {})
    assert "ничего" in res or "ещё" in res


def test_show_week():
    hs = HealthStorage()
    for i in range(3):
        d = (date.today() - timedelta(days=i)).isoformat()
        hs.add(d, "вес", 75 + i)
    m = make_module()
    res = m.handle("статистика за неделю", {})
    assert "вес" in res
    assert "среднее" in res


def test_show_week_empty():
    m = make_module()
    res = m.handle("статистика за неделю", {})
    assert "данных нет" in res


def test_show_default():
    hs = HealthStorage()
    hs.add(date.today().isoformat(), "вес", 75)
    m = make_module()
    res = m.handle("здоровье", {})
    assert "Здоровье" in res or "❤️" in res


def test_show_default_empty():
    m = make_module()
    res = m.handle("здоровье", {})
    assert "данных нет" in res


def test_storage_add():
    hs = HealthStorage()
    hid = hs.add(date.today().isoformat(), "вес", 75)
    assert hid > 0


def test_storage_by_date():
    hs = HealthStorage()
    hs.add("2025-01-01", "вес", 80)
    hs.add("2025-01-01", "вода", 8)
    records = hs.by_date("2025-01-01")
    assert len(records) == 2


def test_storage_by_range():
    hs = HealthStorage()
    hs.add("2025-01-01", "вес", 80)
    hs.add("2025-01-05", "вес", 79)
    records = hs.by_range("2024-12-31", "2025-01-06")
    assert len(records) == 2
    records_outside = hs.by_range("2025-02-01", "2025-02-28")
    assert len(records_outside) == 0


def test_storage_latest():
    hs = HealthStorage()
    assert hs.latest("вес") is None
    hs.add("2025-01-01", "вес", 80)
    hs.add("2025-01-02", "вес", 79)
    latest = hs.latest("вес")
    assert latest is not None
    assert latest.value == 79


def test_storage_today_count():
    assert get_today_health_count() == 0
    hs = HealthStorage()
    hs.add(date.today().isoformat(), "вес", 75)
    assert get_today_health_count() == 1


def test_extract_number():
    m = make_module()
    assert m._extract_number("вода 8 стаканов") == 8.0
    assert m._extract_number("вес 75.5") == 75.5
    assert m._extract_number("самочувствие отличное") == 0
