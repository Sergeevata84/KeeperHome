import pytest
from core.storage import get_db, get_habit_count, get_today_habits_completed
from modules.habits.storage import HabitStorage
from modules.habits.module import HabitsModule


@pytest.fixture(autouse=True)
def clean_db():
    conn = get_db()
    conn.execute("DELETE FROM habit_logs")
    conn.execute("DELETE FROM habits")
    conn.execute("DELETE FROM sqlite_sequence WHERE name IN ('habits', 'habit_logs')")
    conn.commit()
    conn.close()


def make_module() -> HabitsModule:
    return HabitsModule()


def test_add_habit():
    m = make_module()
    res = m.handle("добавь привычку зарядка", {})
    assert "Зарядка" in res
    assert get_habit_count() == 1


def test_add_habit_empty():
    m = make_module()
    res = m.handle("добавь привычку", {})
    assert "добавим" in res or "название" in res


def test_show_habits_prompt():
    m = make_module()
    res = m.handle("привычки", {})
    assert "Нет привычек" in res


def test_log_habit_by_name():
    hs = HabitStorage()
    hid = hs.add("Зарядка")
    m = make_module()
    res = m.handle("отметь зарядку", {})
    assert "Зарядка" in res
    assert "streak" in res


def test_log_habit_general():
    hs = HabitStorage()
    hs.add("Чтение")
    m = make_module()
    res = m.handle("сделал", {})
    assert "streak" in res


def test_delete_habit_by_number():
    hs = HabitStorage()
    hid = hs.add("Зарядка")
    m = make_module()
    res = m.handle("удали 1", {})
    assert "удален" in res or "удалена" in res
    assert get_habit_count() == 0


def test_delete_habit_not_found():
    m = make_module()
    hs = HabitStorage()
    hs.add("Зарядка")
    res = m.handle("удали 99", {})
    assert "не найдена" in res


def test_delete_habit_no_habits():
    m = make_module()
    res = m.handle("удали 1", {})
    assert "Нет привычек для удаления" in res


def test_show_progress():
    hs = HabitStorage()
    hs.add("Зарядка")
    hs.add("Чтение")
    m = make_module()
    res = m.handle("прогресс", {})
    assert "Зарядка" in res
    assert "Чтение" in res


def test_storage_all():
    hs = HabitStorage()
    assert hs.all() == []
    hs.add("Зарядка")
    assert len(hs.all()) == 1


def test_storage_delete():
    hs = HabitStorage()
    hid = hs.add("Зарядка")
    assert hs.delete(hid) is True
    assert hs.delete(999) is False


def test_storage_log():
    from datetime import date
    hs = HabitStorage()
    hid = hs.add("Зарядка")
    assert hs.log(hid, date.today().isoformat()) is True


def test_storage_today():
    from datetime import date
    hs = HabitStorage()
    hs.add("Зарядка")
    today = hs.today()
    assert len(today) == 1
    assert today[0].done_today is False


def test_storage_today_completed():
    from datetime import date
    hs = HabitStorage()
    hid = hs.add("Зарядка")
    assert get_today_habits_completed() == 0
    hs.log(hid, date.today().isoformat())
    assert get_today_habits_completed() == 1


def test_module_handle_add():
    m = make_module()
    res = m.handle("создай привычку читать", {})
    assert "читать" in res or "Читать" in res
