from datetime import date, datetime
from dataclasses import dataclass
from typing import Callable
from core.responses import pick_for_time, DASHBOARD_GREETINGS
from core.formatting import (
    header, plural_ru, dashed_line,
)
from core.colors import bold, muted, status_dot


_NAV_MODULES = [
    {"key": "дом", "icon": "🏠", "title": "Дом", "implemented": True},
    {"key": "кухня", "icon": "🍽", "title": "Кухня", "implemented": True},
    {"key": "здоровье", "icon": "❤️", "title": "Здоровье", "implemented": True},
    {"key": "календарь", "icon": "📅", "title": "Календарь", "implemented": True},
    {"key": "привычки", "icon": "🌿", "title": "Привычки", "implemented": True},
    {"key": "расписание", "icon": "📋", "title": "Режим дня", "implemented": True},
    {"key": "ребёнок", "icon": "👶", "title": "Ребёнок", "implemented": True},
    {"key": "устала", "icon": "👩", "title": "Родитель", "implemented": True},
]


def _get_nav_response(cmd: str) -> str | None:
    cmd = cmd.strip()
    for m in _NAV_MODULES:
        if cmd == str(_NAV_MODULES.index(m) + 1) or cmd == m["key"]:
            from core.brain import Brain
            from core.storage import init_db
            init_db()
            b = Brain()
            if not m["implemented"]:
                return (
                    f"\n  {m['icon']}  {bold(m['title'])}\n"
                    f"  {muted('─' * 24)}\n"
                    f"  Модуль «{m['title']}» в разработке\n"
                    f"  {muted('Скоро здесь появится полезная информация')}\n"
                )
            return b.process(m["key"])
    return None


@dataclass
class DashboardCard:
    icon: str
    title: str
    module_key: str
    status: str = ""
    action_hint: str = ""
    status_fn: Callable[[], str] | None = None


def _kitchen_status() -> str:
    try:
        from modules.kitchen.storage import RecipeStorage
        s = RecipeStorage()
        count = len(s.all())
        word = plural_ru(count, "рецептов", "рецепт", "рецепта", "рецептов")
        return f"{count} {word}"
    except Exception:
        return "есть рецепты"


def _routine_status() -> str:
    try:
        from modules.routine.storage import RoutineStorage
        s = RoutineStorage()
        ctx = s.context()
        parts = []
        dot_me = status_dot(ctx.get("me", {}).get("busy"))
        dot_ch = status_dot(ctx.get("child", {}).get("busy"))
        label_me = "занят" if ctx.get("me", {}).get("busy") else "свободен"
        label_ch = "занят" if ctx.get("child", {}).get("busy") else "свободен"
        return f"я {label_me}  ребёнок {label_ch}"
    except Exception:
        return "режим дня готов"


def _habits_status() -> str:
    try:
        from modules.habits.storage import HabitStorage
        s = HabitStorage()
        return s.status_line()
    except Exception:
        return "привычки готовы"


def _health_status() -> str:
    try:
        from modules.health.storage import HealthStorage
        s = HealthStorage()
        count = s.today_count()
        word = plural_ru(count, "записей", "запись", "записи", "записей")
        return f"{count} {word} сегодня"
    except Exception:
        return "здоровье готово"


def _calendar_status() -> str:
    try:
        from modules.calendar.storage import EventStorage
        s = EventStorage()
        count = s.today_count()
        word = plural_ru(count, "событий", "событие", "события", "событий")
        return f"{count} {word} сегодня"
    except Exception:
        return "календарь готов"


def _child_status() -> str:
    try:
        from modules.routine.storage import RoutineStorage
        s = RoutineStorage()
        ctx = s.context()
        child = ctx.get("child", {})
        if child.get("busy"):
            return f"занят: {child.get('activity', '')}"
        return "свободен"
    except Exception:
        return "ребёнок"


CARDS: list[DashboardCard] = [
    DashboardCard(
        icon="🏠", title="Дом", module_key="home",
        status="всё в порядке", action_hint="Напиши «дом»",
    ),
    DashboardCard(
        icon="🍽", title="Кухня", module_key="kitchen",
        status_fn=_kitchen_status, action_hint="Напиши «кухня»",
    ),
    DashboardCard(
        icon="❤️", title="Здоровье", module_key="health",
        status_fn=_health_status, action_hint="Напиши «здоровье»",
    ),
    DashboardCard(
        icon="📅", title="Календарь", module_key="calendar",
        status_fn=_calendar_status, action_hint="Напиши «календарь»",
    ),
    DashboardCard(
        icon="🌿", title="Привычки", module_key="habits",
        status_fn=_habits_status, action_hint="Напиши «привычки»",
    ),
    DashboardCard(
        icon="📋", title="Режим дня", module_key="routine",
        status_fn=_routine_status, action_hint="Напиши «расписание»",
    ),
    DashboardCard(
        icon="👶", title="Ребёнок", module_key="ребёнок",
        status_fn=_child_status, action_hint="Напиши «ребёнок»",
    ),
]


def _date_str() -> str:
    today = date.today()
    months = {
        1: "января", 2: "февраля", 3: "марта", 4: "апреля",
        5: "мая", 6: "июня", 7: "июля", 8: "августа",
        9: "сентября", 10: "октября", 11: "ноября", 12: "декабря",
    }
    weekdays = ["пн", "вт", "ср", "чт", "пт", "сб", "вс"]
    wd = weekdays[today.weekday()]
    return f"{today.day} {months[today.month]} {today.year}, {wd}"


def _render_time_based() -> list[str]:
    h = datetime.now().hour
    if h < 12: return ["☀️", "Продуктивного утра"]
    if h < 14: return ["🌤", "Продуктивного дня"]
    if h < 18: return ["⛅", "Хорошего продолжения дня"]
    if h < 22: return ["🌅", "Уютного вечера"]
    return ["🌙", "Спокойной ночи"]


class DashboardModule:
    def handle(self, text: str, context: dict) -> str:
        text_clean = text.strip().lower()
        nav_result = _get_nav_response(text_clean)
        if nav_result is not None:
            return nav_result
        return self._render(context)

    def get_cards(self) -> list[dict]:
        result = []
        for card in CARDS:
            status = card.status_fn() if card.status_fn else card.status
            result.append({
                "icon": card.icon,
                "title": card.title,
                "module_key": card.module_key,
                "status": status,
            })
        return result

    def _render(self, context: dict = None) -> str:
        icon_time, time_text = _render_time_based()
        date_line = _date_str()
        periods = ["night", "morning", "midday", "afternoon", "evening"]
        period = periods[min(datetime.now().hour // 6, 4)]
        greeting = pick_for_time(DASHBOARD_GREETINGS, period)

        lines = [
            header(f"{icon_time}  {time_text}"),
            f"  {muted(date_line)}",
            "",
            f"  {bold(greeting)}",
            "",
        ]

        summary = (context or {}).get("summary", {})
        tips = []
        if summary.get("habits_pending", 0) > 0:
            p = summary["habits_pending"]
            word = plural_ru(p, "неотмеченных", "неотмеченная", "неотмеченные", "неотмеченных")
            tips.append(f"🌿 {p} {word} привычка")
        if summary.get("health_today", 0) == 0:
            tips.append("❤️ здоровье не заполнено")
        if summary.get("events_today", 0) > 0:
            e = summary["events_today"]
            word = plural_ru(e, "событий", "событие", "события", "событий")
            tips.append(f"📅 {e} {word}")
        if tips:
            lines.append(f"  {muted('→ ' + ', '.join(tips))}")
            lines.append("")

        for card in CARDS:
            status = card.status_fn() if card.status_fn else card.status
            lines.append(f"  {card.icon}  {bold(card.title)}")
            lines.append(f"  {muted(status)}")
            lines.append("")

        lines.append(dashed_line(32))
        lines.append(f"  {muted('Введи № раздела, название или вопрос')}")
        lines.append(f"  {muted('подсказка')}: «2», «кухня», «устала»")

        return "\n".join(lines)
