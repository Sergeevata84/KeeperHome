import pytest
from core.storage import get_db, save_schedule_entry, get_schedule, delete_schedule_entry, get_current_slot, is_person_busy, get_routine_context
from modules.routine.storage import RoutineStorage
from modules.routine.module import RoutineModule


@pytest.fixture(autouse=True)
def clean_db():
    conn = get_db()
    conn.execute("DELETE FROM schedule")
    conn.execute("DELETE FROM sqlite_sequence WHERE name = 'schedule'")
    conn.commit()
    conn.close()


def make_module() -> RoutineModule:
    return RoutineModule()


def test_save_schedule_entry():
    eid = save_schedule_entry("child", "09:00", "15:00", "school", "пн", "школа")
    assert eid > 0


def test_get_schedule():
    eid = save_schedule_entry("child", "09:00", "15:00", "school", "пн", "школа")
    rows = get_schedule("child")
    assert len(rows) == 1
    assert rows[0]["activity"] == "school"


def test_get_schedule_all():
    save_schedule_entry("me", "10:00", "11:00", "work", "пн", "работа")
    save_schedule_entry("child", "09:00", "15:00", "school", "пн", "школа")
    rows = get_schedule()
    assert len(rows) == 2


def test_delete_schedule_entry():
    eid = save_schedule_entry("child", "09:00", "15:00", "school", "пн", "школа")
    assert delete_schedule_entry(eid) is True
    assert delete_schedule_entry(999) is False


def test_get_current_slot():
    save_schedule_entry("child", "09:00", "15:00", "school", "пн", "школа")
    slot = get_current_slot("child", "пн", "10:00")
    assert slot is not None
    assert slot["activity"] == "school"


def test_get_current_slot_outside():
    save_schedule_entry("child", "09:00", "15:00", "school", "пн", "школа")
    slot = get_current_slot("child", "пн", "16:00")
    assert slot is None


def test_get_current_slot_wrong_day():
    save_schedule_entry("child", "09:00", "15:00", "school", "пн", "школа")
    slot = get_current_slot("child", "вт", "10:00")
    assert slot is None


def test_is_person_busy():
    save_schedule_entry("child", "09:00", "15:00", "school", "пн", "школа")
    assert is_person_busy("child", "пн", "10:00") is True
    assert is_person_busy("child", "пн", "16:00") is False


def test_get_routine_context():
    from datetime import datetime
    day_names = ["пн", "вт", "ср", "чт", "пт", "сб", "вс"]
    today = day_names[datetime.now().weekday()]
    save_schedule_entry("child", "00:00", "23:59", "school", today, "школа")
    save_schedule_entry("me", "00:00", "23:59", "work", today, "работа")
    ctx = get_routine_context()
    assert "me" in ctx
    assert "child" in ctx
    assert "family" in ctx
    assert "day_of_week" in ctx
    assert "time" in ctx
    assert ctx["child"]["busy"] is True


def test_add_schedule_via_module():
    m = make_module()
    res = m.handle("добавь расписание: ребёнок в школе с 9 до 15", {})
    assert "школа" in res
    assert "09:00" in res
    assert "15:00" in res


def test_add_schedule_me():
    m = make_module()
    res = m.handle("добавь: я работаю с 10 до 11", {})
    assert "Я" in res
    assert "работа" in res


def test_show_schedule():
    rs = RoutineStorage()
    rs.add("child", "09:00", "15:00", "school", "пн", "школа")
    m = make_module()
    res = m.handle("расписание", {})
    assert "школа" in res


def test_show_schedule_empty():
    m = make_module()
    res = m.handle("расписание", {})
    assert "пустое" in res or "Пустое" in res


def test_show_status():
    from datetime import datetime
    day_names = ["пн", "вт", "ср", "чт", "пт", "сб", "вс"]
    today = day_names[datetime.now().weekday()]
    save_schedule_entry("child", "00:00", "23:59", "school", today, "школа")
    m = make_module()
    res = m.handle("кто занят?", {})
    assert "Сейчас" in res or "занят" in res


def test_show_advice_child_busy():
    from datetime import datetime
    day_names = ["пн", "вт", "ср", "чт", "пт", "сб", "вс"]
    today = day_names[datetime.now().weekday()]
    save_schedule_entry("child", "00:00", "23:59", "school", today, "школа")
    m = make_module()
    res = m.handle("совет", {})
    assert "отдохнуть" in res or "занятиях" in res or "время" in res


def test_delete_via_module():
    rs = RoutineStorage()
    eid = rs.add("child", "09:00", "15:00", "school", "пн", "школа")
    m = make_module()
    res = m.handle(f"удали {eid}", {})
    assert "удален" in res or "удалена" in res


def test_delete_via_module_no_entries():
    m = make_module()
    res = m.handle("удали 1", {})
    assert "Нет записей" in res


def test_storage_all():
    rs = RoutineStorage()
    assert rs.all() == []
    rs.add("child", "09:00", "15:00", "school", "пн", "школа")
    assert len(rs.all()) == 1


def test_storage_context_method():
    rs = RoutineStorage()
    ctx = rs.context()
    assert "me" in ctx
    assert "child" in ctx
    assert "family" in ctx
