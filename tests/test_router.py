import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from core.router import Router


class TestRouter:
    router = Router()

    def test_dashboard_routes(self):
        for text in ["главная", "Главная", "сегодня", "домой", "назад"]:
            module, name = self.router.route(text)
            assert name == "dashboard", f"'{text}' should route to dashboard, got {name}"

    def test_kitchen_routes(self):
        for text in ["кухня", "рецепт", "еда", "готовка", "завтрак", "обед", "ужин",
                      "суп", "салат", "меню", "покупки", "список продуктов",
                      "быстрое", "полезное", "праздник",
                      "детское", "неделя"]:
            module, name = self.router.route(text)
            assert name == "kitchen", f"'{text}' should route to kitchen, got {name}"

    def test_parent_routes(self):
        for text in ["мама", "я", "я устала", "дела по дому"]:
            module, name = self.router.route(text)
            assert name == "parent", f"'{text}' should route to parent, got {name}"

    def test_child_routes(self):
        for text in ["миша", "михаил", "ребенок", "ребёнок", "школа"]:
            module, name = self.router.route(text)
            assert name == "child", f"'{text}' should route to child, got {name}"

    def test_home_routes(self):
        for text in ["дом", "дома"]:
            module, name = self.router.route(text)
            assert name == "home", f"'{text}' should route to home, got {name}"

    def test_health_routes(self):
        for text in ["здоровье", "спорт", "тренировка", "тренировки"]:
            module, name = self.router.route(text)
            assert name == "health", f"'{text}' should route to health, got {name}"

    def test_calendar_routes(self):
        for text in ["календарь", "события", "событие"]:
            module, name = self.router.route(text)
            assert name == "calendar", f"'{text}' should route to calendar, got {name}"
        for text in ["расписание", "расписания"]:
            module, name = self.router.route(text)
            assert name == "routine", f"'{text}' should route to routine, got {name}"

    def test_habits_routes(self):
        for text in ["привычка", "привычки", "привычек"]:
            module, name = self.router.route(text)
            assert name == "habits", f"'{text}' should route to habits, got {name}"

    def test_fallback_to_dashboard(self):
        for text in ["неизвестная команда", "12345", "хеллоу ворлд", "anything else"]:
            module, name = self.router.route(text)
            assert name == "dashboard", f"'{text}' should fallback to dashboard, got {name}"

    def test_ya_substring_bug_fix(self):
        texts_with_ya_substring = [
            ("кухня", "kitchen"),
            ("нагетсы", "dashboard"),
            ("появился", "dashboard"),
            ("память", "dashboard"),
            ("стоять", "dashboard"),
            ("семья", "dashboard"),
            ("обьясни", "dashboard"),
        ]
        for text, expected in texts_with_ya_substring:
            module, name = self.router.route(text)
            assert name == expected, f"'{text}' should route to {expected}, got {name}"

    def test_ya_as_word(self):
        module, name = self.router.route("я")
        assert name == "parent", "'я' alone should route to parent"
        module, name = self.router.route("я голоден")
        assert name == "parent", "'я голоден' should route to parent"


if __name__ == "__main__":
    t = TestRouter()
    for method_name in dir(t):
        if method_name.startswith("test_"):
            getattr(t, method_name)()
            print(f"  PASS: {method_name}")
    print("All router tests passed!")
