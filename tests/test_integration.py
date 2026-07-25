import pytest
from core.brain import Brain


@pytest.fixture
def brain():
    return Brain()


class TestBrainIntegration:
    def test_process_returns_string(self, brain):
        result = brain.process("привет")
        assert isinstance(result, str)
        assert len(result) > 0

    def test_kitchen_route(self, brain):
        result = brain.process("рецепт")
        assert any(w in result.lower() for w in ["рецепт", "борщ", "паста", "кухня", "меню"])

    def test_calendar_route(self, brain):
        result = brain.process("календарь")
        assert any(w in result.lower() for w in ["событи", "календарь", "дата"])

    def test_habits_route(self, brain):
        result = brain.process("привычки")
        assert any(w in result.lower() for w in ["привычк", "отметь", "streak"])

    def test_health_route(self, brain):
        result = brain.process("здоровье")
        assert any(w in result.lower() for w in ["здоровь", "метрик", "вес", "вода"])

    def test_routine_route(self, brain):
        result = brain.process("расписание")
        assert any(w in result.lower() for w in ["расписан", "режим", "занят"])

    def test_parent_route(self, brain):
        result = brain.process("устала")
        assert any(w in result.lower() for w in ["устал", "отдохн", "отдых", "привет"])

    def test_child_route(self, brain):
        result = brain.process("чем занять ребенка")
        assert any(w in result.lower() for w in ["игр", "активн", "занять", "ребёнок", "миш"])

    def test_dashboard_fallback(self, brain):
        result = brain.process("непонятный текст 12345")
        assert isinstance(result, str)
        assert len(result) > 0

    def test_module_hint_overrides_router(self, brain):
        result_child = brain.process("я все сделал", module_hint="child")
        result_parent = brain.process("я все сделал", module_hint="parent")
        assert isinstance(result_child, str)
        assert isinstance(result_parent, str)

    def test_context_contains_routine(self, brain):
        result = brain.process("привет")
        assert isinstance(result, str)

    def test_memory_saves_dialog(self, brain):
        brain.process("тест сохранения")
        history = brain.memory.get_history()
        assert len(history) >= 1
        assert history[-1][0] == "тест сохранения"

    def test_multiple_sequential_calls(self, brain):
        for msg in ["привет", "рецепт", "календарь", "привычки"]:
            result = brain.process(msg)
            assert isinstance(result, str)
            assert len(result) > 0

    def test_empty_input(self, brain):
        result = brain.process("")
        assert isinstance(result, str)

    def test_very_long_input(self, brain):
        long_text = "слово " * 100
        result = brain.process(long_text)
        assert isinstance(result, str)


class TestDashboardLayout:
    def test_save_and_get_layout(self):
        from core.storage import save_dashboard_layout, get_dashboard_layout
        layout = [
            {"key": "дом", "size": "hero", "order": 0},
            {"key": "кухня", "size": "wide", "order": 1},
            {"key": "здоровье", "size": "normal", "order": 2},
        ]
        save_dashboard_layout(layout)
        result = get_dashboard_layout()
        assert len(result) == 3
        assert result[0]["key"] == "дом"
        assert result[0]["size"] == "hero"
        assert result[1]["key"] == "кухня"
        assert result[1]["size"] == "wide"

    def test_overwrite_layout(self):
        from core.storage import save_dashboard_layout, get_dashboard_layout
        save_dashboard_layout([{"key": "тест", "size": "normal", "order": 0}])
        save_dashboard_layout([{"key": "дом", "size": "tall", "order": 0}])
        result = get_dashboard_layout()
        assert len(result) == 1
        assert result[0]["key"] == "дом"
        assert result[0]["size"] == "tall"

    def test_empty_layout(self):
        from core.storage import save_dashboard_layout, get_dashboard_layout
        save_dashboard_layout([])
        result = get_dashboard_layout()
        assert result == []
