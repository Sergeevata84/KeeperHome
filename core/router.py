from modules.dashboard.module import DashboardModule
from modules.home.module import HomeModule
from modules.child.module import ChildModule
from modules.parent.module import ParentModule
from modules.kitchen.module import KitchenModule
from modules.health.module import HealthModule
from modules.calendar.module import CalendarModule
from modules.habits.module import HabitsModule
from modules.routine.module import RoutineModule
from modules.documents.module import DocumentsModule
from modules.search.module import SearchModule
from modules.checklist.module import ChecklistModule
from agents.researcher import ResearcherAgent
from agents.meal_planner import MealPlannerAgent
from agents.weekly_review import WeeklyReviewAgent


_ROUTES = {
    "dashboard": (DashboardModule(), ["главная", "сегодня", "домой", "назад"]),
    "documents": (DocumentsModule(), [
        "документ", "докум", "чек-лист", "список дел", "памятк", "инструкци",
        "распечатай", "напечатай", "сгенерируй", "генератор документ",
        "бюджет", "трекер привыч", "трекер привычек", "семейн",
        "нарисуй", "картинк", "изображен",
    ]),
    "search": (SearchModule(), ["найди", "поиск", "ищи", "найти"]),
    "checklist": (ChecklistModule(), [
        "чек-лист", "чеклист", "список дел", "туду",
        "создай чек", "сделай чек", "покажи чек",
        "добавь в чек",
    ]),
    "kitchen": (KitchenModule(), [
        "кухня", "рецепт", "еда", "готовк", "завтрак", "обед", "ужин",
        "суп", "салат", "меню", "покупк", "список", "сезон", "любим",
        "замороз", "избран", "борщ", "смузи", "паста", "овсянк",
        "быстр", "полезн", "праздничн", "праздник",
        "детск", "недел",
    ]),
    "parent": (ParentModule(), ["мама", "я", "устала", "дела"]),
    "child": (ChildModule(), ["миша", "михаил", "ребенок", "ребёнок", "школа", "урок", "занять", "скучно", "сдвг", "задергал"]),
    "home": (HomeModule(), ["дом", "уборк", "чистот", "ремонт", "уют", "хозяйств", "пк", "компьют"]),
    "health": (HealthModule(), ["здоровье", "спорт", "тренировк"]),
    "calendar": (CalendarModule(), [
        "календарь", "событи",
        "завтра", "послезавтра",
        "понедельник", "вторник", "среда", "четверг",
        "пятница", "суббота", "воскресенье",
        "среду", "пятницу", "субботу",
        "через",
        "когда", "планы",
        "врач", "врачу", "врачи",
    ]),
    "habits": (HabitsModule(), ["привычк", "привычек", "привычка", "привычки"]),
    "routine": (RoutineModule(), ["расписани", "режим", "занят", "совет", "свобод"]),
    "researcher": (ResearcherAgent(), ["навык", "скилл", "research", "расскаж про", "подскаж", "что тако"]),
    "meal_planner": (MealPlannerAgent(), ["план питания", "меню на недел", "что готов", "ежедневн"]),
    "weekly_review": (WeeklyReviewAgent(), ["обзор", "итог", "статистик", "отчёт", "отчет", "неделя"]),
}


class Router:
    def _match_keyword(self, text: str, keyword: str) -> bool:
        if len(keyword) == 1:
            words = text.split()
            return keyword in words
        return keyword in text

    def route(self, text: str) -> tuple[object, str]:
        text = text.lower()

        for name, (module, keywords) in _ROUTES.items():
            if any(self._match_keyword(text, w) for w in keywords):
                return module, name

        return DashboardModule(), "dashboard"
