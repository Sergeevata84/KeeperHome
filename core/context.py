"""Smarter context builder — enriches module context with time, data, and dialog history."""

from datetime import datetime, date


def build_rich_context(base_context: dict) -> dict:
    ctx = dict(base_context)
    now = datetime.now()
    today = date.today()

    ctx["time"] = {
        "hour": now.hour,
        "minute": now.minute,
        "period": _time_period(now.hour),
        "label": _time_label(now.hour),
    }

    weekdays = ["пн", "вт", "ср", "чт", "пт", "сб", "вс"]
    weekday_names = ["понедельник", "вторник", "среда", "четверг", "пятница", "суббота", "воскресенье"]
    wd = today.weekday()
    ctx["day"] = {
        "index": wd,
        "short": weekdays[wd],
        "name": weekday_names[wd],
        "is_weekend": wd >= 5,
        "is_monday": wd == 0,
        "is_friday": wd == 4,
    }

    ctx["date_str"] = f"{today.day} {_month_name(today.month)}"

    ctx["summary"] = _build_data_summary()

    try:
        from core.conversation_memory import get_conversation_context
        ctx["conversation_history"] = get_conversation_context(6)
    except Exception:
        ctx["conversation_history"] = ""

    return ctx


def _time_period(hour: int) -> str:
    if hour < 6: return "night"
    if hour < 12: return "morning"
    if hour < 14: return "midday"
    if hour < 18: return "afternoon"
    if hour < 22: return "evening"
    return "night"


def _time_label(hour: int) -> str:
    if hour < 6: return "ночи"
    if hour < 12: return "утра"
    if hour < 14: return "дня"
    if hour < 18: return "дня"
    if hour < 22: return "вечера"
    return "ночи"


def _month_name(m: int) -> str:
    months = ["января", "февраля", "марта", "апреля", "мая", "июня",
              "июля", "августа", "сентября", "октября", "ноября", "декабря"]
    return months[m - 1]


def _build_data_summary() -> dict:
    result = {
        "habits_pending": 0,
        "habits_total": 0,
        "habits_done": 0,
        "health_today": 0,
        "events_today": 0,
        "events_upcoming": 0,
        "routine_me_busy": False,
        "routine_child_busy": False,
        "meal_plan_today": False,
        "last_health_days": 0,
    }
    try:
        from modules.habits.storage import HabitStorage
        s = HabitStorage()
        result["habits_total"] = s.habit_count()
        result["habits_done"] = s.today_completed()
        result["habits_pending"] = result["habits_total"] - result["habits_done"]
    except Exception:
        pass
    try:
        from modules.health.storage import HealthStorage
        s = HealthStorage()
        result["health_today"] = s.today_count()
    except Exception:
        pass
    try:
        from modules.calendar.storage import EventStorage
        s = EventStorage()
        result["events_today"] = s.today_count()
        result["events_upcoming"] = len(s.upcoming(limit=5))
    except Exception:
        pass
    try:
        from core.storage import get_routine_context
        rc = get_routine_context()
        result["routine_me_busy"] = rc.get("me", {}).get("busy", False)
        result["routine_child_busy"] = rc.get("child", {}).get("busy", False)
    except Exception:
        pass
    try:
        from modules.kitchen.storage import MealPlanStorage
        s = MealPlanStorage()
        result["meal_plan_today"] = bool(s.by_date(str(date.today())))
    except Exception:
        pass
    return result
