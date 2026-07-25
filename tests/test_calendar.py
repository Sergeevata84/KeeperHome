import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from modules.calendar.models import Event
from modules.calendar.module import CalendarModule
from modules.calendar.storage import EventStorage


class TestEventStorage:
    def setup_method(self):
        from core.storage import init_db, get_db
        init_db()
        conn = get_db()
        conn.execute("DELETE FROM events")
        conn.commit()
        conn.close()
        self.storage = EventStorage()

    def test_add_and_query(self):
        event = self.storage.add("Тестовое событие", "2026-12-01")
        assert event.id > 0
        loaded = self.storage.get(event.id)
        assert loaded is not None
        assert loaded.title == "Тестовое событие"
        assert loaded.date == "2026-12-01"

    def test_by_date(self):
        self.storage.add("Событие 1", "2026-08-01")
        self.storage.add("Событие 2", "2026-08-01")
        events = self.storage.by_date("2026-08-01")
        assert len(events) == 2

    def test_by_date_range(self):
        self.storage.add("Событие 1", "2026-08-01")
        self.storage.add("Событие 2", "2026-08-05")
        self.storage.add("Событие 3", "2026-08-10")
        events = self.storage.by_date_range("2026-08-01", "2026-08-06")
        assert len(events) == 2

    def test_search(self):
        self.storage.add("День рождения", "2026-08-10", description="День рождения мамы")
        self.storage.add("Встреча", "2026-08-12")
        results = self.storage.search("рождения")
        assert len(results) == 1
        assert "рождения" in results[0].title.lower()

    def test_delete(self):
        event = self.storage.add("Удалить меня", "2026-09-01")
        assert self.storage.delete(event.id) is True
        assert self.storage.get(event.id) is None

    def test_delete_nonexistent(self):
        assert self.storage.delete(99999) is False

    def test_upcoming(self):
        self.storage.add("Будущее событие", "2099-01-01")
        upcoming = self.storage.upcoming(5)
        assert len(upcoming) >= 1

    def test_today_count(self):
        count = self.storage.today_count()
        assert isinstance(count, int)

    def test_add_with_time_and_category(self):
        event = self.storage.add("Встреча", "2026-10-01", time="14:00", description="Важная встреча", category="работа")
        assert event.time == "14:00"
        assert event.description == "Важная встреча"
        assert event.category == "работа"


class TestCalendarModule:
    def setup_method(self):
        from core.storage import init_db, get_db
        init_db()
        conn = get_db()
        conn.execute("DELETE FROM events")
        conn.commit()
        conn.close()
        self.module = CalendarModule()

    def test_add_event(self):
        resp = self.module.handle("добавь тестовое событие на 2026-11-15", {})
        assert "Добавил" in resp

    def test_today(self):
        resp = self.module.handle("сегодня", {})
        assert "Сегодня" in resp or "событий нет" in resp

    def test_week(self):
        resp = self.module.handle("неделя", {})
        assert "Неделя" in resp or "событий нет" in resp

    def test_empty_search(self):
        resp = self.module.handle("поиск", {})
        assert "ищем" in resp.lower()

    def test_default(self):
        resp = self.module.handle("календарь", {})
        assert "Сегодня" in resp


class TestNLUCalendar:
    def setup_method(self):
        from core.storage import init_db, get_db
        init_db()
        conn = get_db()
        conn.execute("DELETE FROM events")
        conn.commit()
        conn.close()
        self.module = CalendarModule()

    def test_auto_create_zavtra_k_vrachu(self):
        """завтра к врачу → auto-create for tomorrow"""
        from datetime import date, timedelta
        tomorrow = (date.today() + timedelta(days=1)).isoformat()
        resp = self.module.handle("завтра к врачу", {})
        assert "Добавил" in resp
        assert "врач" in resp.lower()
        assert tomorrow in resp

    def test_auto_create_zavtra_with_time(self):
        """завтра в 14:00 стоматолог → auto-create with time"""
        from datetime import date, timedelta
        tomorrow = (date.today() + timedelta(days=1)).isoformat()
        resp = self.module.handle("завтра в 14:00 стоматолог", {})
        assert "Добавил" in resp
        assert "стоматолог" in resp.lower()
        assert tomorrow in resp
        assert "14:00" in resp

    def test_auto_create_day_of_week(self):
        """в пятницу встреча → auto-create for next friday"""
        resp = self.module.handle("в пятницу встреча", {})
        assert "Добавил" in resp
        assert "встреча" in resp.lower()

    def test_auto_create_through_days(self):
        """через 3 дня сдача проекта → auto-create"""
        resp = self.module.handle("через 3 дня сдача проекта", {})
        assert "Добавил" in resp
        assert "сдача проекта" in resp.lower()

    def test_auto_create_action_word(self):
        """добавь день рождения → auto-create for today"""
        resp = self.module.handle("добавь день рождения", {})
        assert "Добавил" in resp
        assert "день рождения" in resp.lower()

    def test_no_create_for_query_word(self):
        """завтра alone → show events, not create"""
        resp = self.module.handle("завтра", {})
        assert "Добавил" not in resp

    def test_no_create_for_calendar_word(self):
        """календарь alone → show default, not create"""
        resp = self.module.handle("календарь", {})
        assert "Добавил" not in resp
        assert "Сегодня" in resp

    def test_auto_create_with_category(self):
        """завтра к врачу → auto-detect категория здоровье"""
        resp = self.module.handle("завтра к врачу", {})
        assert "Добавил" in resp
        assert "здоровье" in resp.lower() or "здоровье" in resp.lower()

    def test_auto_create_explicit_date(self):
        """добавь день рождения мамы 10 июля → auto-create for july 10"""
        resp = self.module.handle("добавь день рождения мамы 10 июля", {})
        assert "Добавил" in resp
        assert "день рождения мамы" in resp.lower()
        assert "07-10" in resp or "-07-10" in resp or "июля" in resp.lower()


class TestCustomPanels:
    def setup_method(self):
        from core.storage import init_db, get_db
        init_db()
        conn = get_db()
        conn.execute("DELETE FROM custom_panels")
        conn.commit()
        conn.close()

    def test_save_and_list(self):
        from core.storage import save_custom_panel, get_custom_panels
        pid = save_custom_panel("Мои рецепты", "🍕")
        assert pid > 0
        panels = get_custom_panels()
        assert len(panels) == 1
        assert panels[0]["title"] == "Мои рецепты"

    def test_delete(self):
        from core.storage import save_custom_panel, delete_custom_panel, get_custom_panels
        pid = save_custom_panel("Тест", "📌")
        assert delete_custom_panel(pid) is True
        assert len(get_custom_panels()) == 0

    def test_delete_nonexistent(self):
        from core.storage import delete_custom_panel
        assert delete_custom_panel(99999) is False

    def test_multiple_panels(self):
        from core.storage import save_custom_panel, get_custom_panels
        save_custom_panel("Раздел 1", "⭐")
        save_custom_panel("Раздел 2", "🔥")
        assert len(get_custom_panels()) == 2


if __name__ == "__main__":
    test_classes = [TestEventStorage, TestCalendarModule, TestNLUCalendar, TestCustomPanels]
    for cls in test_classes:
        for method_name in dir(cls):
            if method_name.startswith("test_"):
                instance = cls()
                instance.setup_method()
                getattr(instance, method_name)()
                print(f"  PASS: {cls.__name__}.{method_name}")
    print("All calendar tests passed!")
