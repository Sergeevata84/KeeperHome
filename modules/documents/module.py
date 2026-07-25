from core.document_generator import DOCUMENT_BUILDERS
from core.image_generator import GENERATORS as IMAGE_GENERATORS
import os



_DOC_KEYWORDS = {
    "checklist": ["чек-лист", "чек лист", "список дел", "to-do", "туду"],
    "cleaning_plan": ["уборк", "убира", "график убор", "clean"],
    "weekly_menu": ["меню на недел", "план питания", "meal plan"],
    "family_plan": ["семейн", "план семьи", "family"],
    "memo": ["памятк", "memo", "напоминал"],
    "instruction": ["инструкци", "пошагов", "guide", "manual"],
    "child_plan": ["заняти", "ребёнка", "ребенка", "child plan"],
    "shopping_list": ["покуп", "shopping", "магазин"],
    "budget": ["бюджет", "финанс", "расход", "доход"],
    "schedule": ["расписани", "тайм-менедж", "schedule", "timetable"],
    "habit_tracker": ["трекер привыч", "habit tracker", "отслеживан"],
    "table": ["таблиц", "таблица", "table"],
    "meal_plan_xlsx": ["план питания excel", "план питания таблиц", "meal plan excel"],
}

_IMAGE_KEYWORDS = {
    "schedule": ["расписани", "тайм-менедж", "schedule"],
    "habits": ["привычк", "трекер", "habit"],
    "meal_plan": ["меню", "meal", "питани"],
    "chores": ["обязанност", "уборк", "chore", "обязан"],
}

_IMAGE_NAMES_RU = {
    "schedule": "Расписание (картинка)",
    "habits": "Трекер привычек (картинка)",
    "meal_plan": "Меню на неделю (картинка)",
    "chores": "Обязанности (картинка)",
}

_DOC_NAMES_RU = {
    "checklist": "Чек-лист",
    "cleaning_plan": "План уборки",
    "weekly_menu": "Недельное меню",
    "family_plan": "Семейный план",
    "memo": "Памятка",
    "instruction": "Инструкция",
    "child_plan": "План занятий ребёнка",
    "shopping_list": "Список покупок",
    "budget": "Семейный бюджет",
    "schedule": "Расписание",
    "habit_tracker": "Трекер привычек",
    "table": "Таблица",
    "meal_plan_xlsx": "План питания (Excel)",
}


_HELP_TEXT = """📄 Генератор документов

Я могу создать готовый документ для печати. Просто напиши:

📝 Word (.docx):
  • «чек-лист уборки» — список с ☐ для отметок
  • «план уборки» — график на неделю
  • «меню на неделю» — таблица с завтраком/обедом/ужином
  • «семейный план» — цели и активности
  • «памятка» — структурированные заметки
  • «инструкция» — пошаговое руководство
  • «план занятий ребёнка» — расписание по времени

📊 Excel (.xlsx):
  • «список покупок» — по категориям
  • «бюджет» — доходы/расходы
  • «расписание» — таблица на неделю
  • «трекер привычек» — на месяц
  • «таблица» — произвольная
  • «план питания» — меню + таблица

Попробуй: «создай список покупок» или «сделай чек-лист уборки»
"""


class DocumentsModule:
    def handle(self, text: str, context: dict) -> str:
        text_lower = text.lower()

        if any(w in text_lower for w in ["помощь", "help", "что умее", "команды"]):
            return _HELP_TEXT

        # Try image generation first
        if any(w in text_lower for w in ["картинк", "нарисуй", "изображен", "svg"]):
            img_type = self._detect_image_type(text_lower)
            if img_type:
                return self._generate_image(img_type, text_lower, context)

        doc_type = self._detect_type(text_lower)
        if not doc_type:
            return "Не понял, какой документ нужен. Напиши «документы помощь» для списка.\n\nДоступные форматы: Word (.docx), Excel (.xlsx), SVG (картинки)"

        try:
            path = self._build(doc_type, text_lower, context)
            name = _DOC_NAMES_RU.get(doc_type, doc_type)
            fname = os.path.basename(path)
            url = f"/download/{fname}"
            return f"✅ {name} создан!\n📁 {path}\n🔗 {url}\n\nФайл готов к печати. Открой в Word или Excel."
        except Exception as e:
            return f"😕 Ошибка при создании документа: {e}"

    def _detect_type(self, text: str) -> str | None:
        if "excel" in text or "xlsx" in text or "таблиц" in text:
            for key, keywords in _DOC_KEYWORDS.items():
                if any(w in text for w in keywords):
                    return key
            # Default xlsx types based on context
            if any(w in text for w in ["покуп", "shopping"]):
                return "shopping_list"
            if any(w in text for w in ["бюджет", "финанс"]):
                return "budget"
            if any(w in text for w in ["привычк"]):
                return "habit_tracker"
            if any(w in text for w in ["питани"]):
                return "meal_plan_xlsx"
            if any(w in text for w in ["расписани"]):
                return "schedule"
            return None
        if "word" in text or "docx" in text or "doc" in text:
            for key, keywords in _DOC_KEYWORDS.items():
                if any(w in text for w in keywords):
                    return key
            return None
        # Try all keywords
        best = None
        best_count = 0
        for key, keywords in _DOC_KEYWORDS.items():
            count = sum(1 for w in keywords if w in text)
            if count > best_count:
                best_count = count
                best = key
        return best

    def _detect_image_type(self, text: str) -> str | None:
        best = None
        best_count = 0
        for img_type, keywords in _IMAGE_KEYWORDS.items():
            count = sum(1 for w in keywords if w in text)
            if count > best_count:
                best_count = count
                best = img_type
        return best

    def _generate_image(self, img_type: str, text: str, context: dict) -> str:
        try:
            generator = IMAGE_GENERATORS[img_type]
            if img_type == "schedule":
                path = generator()
            elif img_type == "habits":
                habits = self._extract_habits(context)
                path = generator(habits or ["Привычка 1", "Привычка 2"])
            elif img_type == "meal_plan":
                path = generator()
            elif img_type == "chores":
                path = generator()
            else:
                path = generator()
            fname = os.path.basename(path)
            url = f"/download/{fname}"
            name = _IMAGE_NAMES_RU.get(img_type, img_type)
            return f"✅ {name} создана!\n🔗 {url}\n\nКартинка открывается в браузере"
        except Exception as e:
            return f"😕 Ошибка при создании картинки: {e}"

    def _build(self, doc_type: str, text: str, context: dict) -> str:
        builder = DOCUMENT_BUILDERS[doc_type]
        args = self._extract_args(doc_type, text, context)
        return builder(**args)

    def _extract_args(self, doc_type: str, text: str, context: dict) -> dict:
        if doc_type == "checklist":
            return {"title": self._extract_title(text, "Чек-лист"), "items": self._extract_items(text, ["убрать", "помыть", "купить", "сделать", "проверить"])}
        if doc_type == "cleaning_plan":
            return {"location": self._extract_room(text)}
        if doc_type == "weekly_menu":
            summary = context.get("summary", {})
            meals = []
            for i in range(7):
                meals.append({"breakfast": "", "lunch": "", "dinner": "", "snack": ""})
            return {"meals": meals}
        if doc_type == "family_plan":
            return {"title": self._extract_title(text, "Семейный план"), "goals": ["Цель 1", "Цель 2", "Цель 3"], "activities": ["Прогулка", "Настольные игры", "Совместный ужин"]}
        if doc_type == "memo":
            sections = [("Раздел 1", ["Пункт 1", "Пункт 2"]), ("Раздел 2", ["Пункт 3", "Пункт 4"])]
            return {"title": self._extract_title(text, "Памятка"), "sections": sections}
        if doc_type == "instruction":
            return {"title": self._extract_title(text, "Инструкция"), "steps": ["Шаг 1", "Шаг 2", "Шаг 3"], "tips": []}
        if doc_type == "child_plan":
            return {"title": self._extract_title(text, "План занятий ребёнка"), "schedule": [{"time": "09:00", "activity": "Занятие 1", "notes": ""}, {"time": "10:00", "activity": "Занятие 2", "notes": ""}]}
        if doc_type == "shopping_list":
            items = [{"category": "Овощи", "name": "", "quantity": "", "notes": ""}, {"category": "Фрукты", "name": "", "quantity": "", "notes": ""}, {"category": "Молочное", "name": "", "quantity": "", "notes": ""}, {"category": "Мясо", "name": "", "quantity": "", "notes": ""}, {"category": "Бакалея", "name": "", "quantity": "", "notes": ""}]
            return {"items": items}
        if doc_type == "budget":
            return {"entries": []}
        if doc_type == "schedule":
            days = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
            time_slots = [{"time": "09:00"} | {d: "" for d in days}]
            return {"title": self._extract_title(text, "Расписание"), "time_slots": time_slots}
        if doc_type == "habit_tracker":
            habits = self._extract_habits(context)
            return {"habits": habits if habits else ["Привычка 1", "Привычка 2", "Привычка 3"]}
        if doc_type == "table":
            return {"title": self._extract_title(text, "Таблица"), "headers": ["A", "B", "C"], "rows_data": []}
        if doc_type == "meal_plan_xlsx":
            meals = [{"breakfast": "", "lunch": "", "dinner": "", "snack": ""} for _ in range(7)]
            return {"meals": meals}
        return {}

    def _extract_title(self, text: str, fallback: str) -> str:
        import re
        m = re.search(r'(?:назови|название|title|")([^"]+)"?', text)
        if m:
            return m.group(1).strip()
        for word in ["для", "на"]:
            parts = text.split(word)
            if len(parts) > 1:
                candidate = parts[-1].strip().strip(".,!?").capitalize()
                if len(candidate) > 3 and candidate != fallback:
                    return candidate
        return fallback

    def _extract_room(self, text: str) -> str:
        rooms = ["кухн", "спальн", "гостин", "ванн", "прихож", "детск", "коридор", "балкон"]
        for r in rooms:
            if r in text:
                return r + "а"
        return "все комнаты"

    def _extract_items(self, text: str, defaults: list[str]) -> list[str]:
        return defaults

    def _extract_habits(self, context: dict) -> list[str]:
        try:
            from modules.habits.storage import HabitStorage
            s = HabitStorage()
            return [h.name for h in s.all()]
        except Exception:
            return []
