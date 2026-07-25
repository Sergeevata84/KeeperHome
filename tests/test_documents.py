import os
import sys
import pytest
from core.document_generator import (
    _col_name,
    DocumentData, DocumentSection,
    WordRenderer, ExcelRenderer,
    build_checklist, build_cleaning_plan, build_weekly_menu,
    build_family_plan, build_memo, build_instructions, build_child_plan,
    build_shopping_list, build_budget, build_schedule,
    build_habit_tracker, build_table, build_meal_plan_xlsx,
    GENERATED_DIR,
)
from modules.documents.module import DocumentsModule

# Clean generated files after tests
@pytest.fixture(autouse=True)
def cleanup():
    yield
    for f in os.listdir(GENERATED_DIR):
        try:
            os.remove(os.path.join(GENERATED_DIR, f))
        except Exception:
            pass


class TestColName:
    def test_a(self):
        assert _col_name(1) == "A"

    def test_z(self):
        assert _col_name(26) == "Z"

    def test_aa(self):
        assert _col_name(27) == "AA"

    def test_az(self):
        assert _col_name(52) == "AZ"

    def test_ba(self):
        assert _col_name(53) == "BA"

    def test_zz(self):
        assert _col_name(702) == "ZZ"

    def test_aaa(self):
        assert _col_name(703) == "AAA"


class TestDocumentData:
    def test_create(self):
        data = DocumentData(title="Test", subtitle="Sub", sections=[DocumentSection(title="S1", items=["a", "b"])])
        assert data.title == "Test"
        assert data.subtitle == "Sub"
        assert len(data.sections) == 1

    def test_table_section(self):
        section = DocumentSection(title="T", kind="table", headers=["A", "B"], rows=[["1", "2"]])
        assert section.headers == ["A", "B"]
        assert section.rows == [["1", "2"]]


class TestWordBuilder:
    def test_checklist_creates_file(self):
        path = build_checklist("Тест", ["Пункт 1", "Пункт 2"])
        assert os.path.exists(path)
        assert path.endswith(".docx")
        assert "checklist" in path

    def test_cleaning_plan_creates_file(self):
        path = build_cleaning_plan()
        assert os.path.exists(path)
        assert path.endswith(".docx")

    def test_weekly_menu_creates_file(self):
        path = build_weekly_menu()
        assert os.path.exists(path)
        assert path.endswith(".docx")

    def test_family_plan_creates_file(self):
        path = build_family_plan("План", ["Цель 1"], ["Активность 1"])
        assert os.path.exists(path)
        assert path.endswith(".docx")

    def test_memo_creates_file(self):
        path = build_memo("Памятка", [("Раздел", ["Пункт"])])
        assert os.path.exists(path)
        assert path.endswith(".docx")

    def test_instructions_creates_file(self):
        path = build_instructions("Инструкция", ["Шаг 1"], ["Совет"])
        assert os.path.exists(path)
        assert path.endswith(".docx")

    def test_child_plan_creates_file(self):
        path = build_child_plan("План", [{"time": "09:00", "activity": "Занятие", "notes": ""}])
        assert os.path.exists(path)
        assert path.endswith(".docx")


class TestExcelBuilder:
    def test_shopping_list_creates_file(self):
        path = build_shopping_list([{"category": "Овощи", "name": "Помидоры", "quantity": "3", "notes": ""}])
        assert os.path.exists(path)
        assert path.endswith(".xlsx")

    def test_budget_creates_file(self):
        path = build_budget([{"date": "09.07", "description": "ЗП", "category": "Работа", "type": "доход", "amount": 50000}])
        assert os.path.exists(path)
        assert path.endswith(".xlsx")

    def test_schedule_creates_file(self):
        path = build_schedule("Расписание", [{"time": "09:00", "Пн": "Работа", "Вт": "", "Ср": "", "Чт": "", "Пт": "", "Сб": "", "Вс": ""}])
        assert os.path.exists(path)
        assert path.endswith(".xlsx")

    def test_habit_tracker_creates_file(self):
        path = build_habit_tracker(["Привычка 1", "Привычка 2"])
        assert os.path.exists(path)
        assert path.endswith(".xlsx")

    def test_table_creates_file(self):
        path = build_table("Таблица", ["A", "B"], [["1", "2"]])
        assert os.path.exists(path)
        assert path.endswith(".xlsx")

    def test_meal_plan_creates_file(self):
        path = build_meal_plan_xlsx([{"breakfast": "Каша", "lunch": "Суп", "dinner": "Мясо", "snack": "Фрукты"}])
        assert os.path.exists(path)
        assert path.endswith(".xlsx")


class TestDocumentModule:
    def setup_method(self):
        self.m = DocumentsModule()

    def test_help(self):
        res = self.m.handle("помощь", {})
        assert "Word" in res or "Excel" in res or "документ" in res

    def test_detect_checklist(self):
        res = self.m.handle("создай чек-лист уборки", {})
        assert "создан" in res or "ошибк" in res.lower()

    def test_detect_cleaning_plan(self):
        res = self.m.handle("сделай план уборки", {})
        assert "создан" in res

    def test_detect_shopping_list(self):
        res = self.m.handle("создай список покупок", {})
        assert "создан" in res

    def test_detect_budget(self):
        res = self.m.handle("создай бюджет", {})
        assert "создан" in res

    def test_detect_habit_tracker(self):
        res = self.m.handle("создай трекер привычек", {})
        assert "создан" in res

    def test_detect_weekly_menu(self):
        res = self.m.handle("создай меню на неделю", {})
        assert "создан" in res

    def test_unknown_type(self):
        res = self.m.handle("сделай что-то", {})
        assert "Не понял" in res or "помощь" in res

    def test_routes_to_documents(self):
        from core.router import Router
        r = Router()
        module, name = r.route("создай документ")
        assert name == "documents"

    def test_route_checklist(self):
        from core.router import Router
        r = Router()
        module, name = r.route("чек-лист уборки")
        assert name == "documents"

    def test_route_budget(self):
        from core.router import Router
        r = Router()
        module, name = r.route("бюджет")
        assert name == "documents"
