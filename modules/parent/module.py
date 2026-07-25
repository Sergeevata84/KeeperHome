from core.responses import pick, PARENT_GREET, PARENT_TIRED, PARENT_TASKS, PARENT_DEFAULT, PARENT_FOOD, PARENT_SLEEP, PROACTIVE_HABITS, PROACTIVE_HEALTH, PROACTIVE_CALENDAR, PROACTIVE_EMPTY
from skills.sleep import Sleep
from skills.health import Health


class ParentModule:
    def handle(self, text: str, context: dict) -> str:
        text = text.lower()
        routine = context.get("routine", {})
        summary = context.get("summary", {})
        time_info = context.get("time", {})

        if any(w in text for w in ["устал", "устала", "спать", "нет сил"]):
            extra = ""
            child = routine.get("child", {})
            me = routine.get("me", {})
            if not me.get("busy") and child.get("busy"):
                extra = "\n\nКстати, ребёнок сейчас занят — можешь отдохнуть спокойно."
            elif not child.get("busy"):
                extra = "\n\nЕсли ребёнок рядом — может, вместе отдохнёте?"
            if "спать" in text:
                return pick(PARENT_TIRED) + extra + "\n\n" + pick(PARENT_SLEEP) + "\n" + Sleep().get_advice("быстро")
            return pick(PARENT_TIRED) + extra + "\n\n" + Health().get_advice("за ПК")

        if any(w in text for w in ["дела", "список", "план", "нужно", "надо", "сделать"]):
            extra = ""
            child = routine.get("child", {})
            if child.get("busy"):
                extra = "\nРебёнок занят — есть время на свои дела."
            return pick(PARENT_TASKS) + extra

        if any(w in text for w in ["есть", "голод", "кушать", "перекус", "хочется"]):
            me = routine.get("me", {})
            if me.get("busy"):
                return "Потерпи, сейчас закончишь и поешь! А пока могу найти быстрый рецепт. Напиши «кухня»."
            return pick(PARENT_FOOD)

        if text.strip() in ("я", "мама", "привет", "приветик"):
            greeting = pick(PARENT_GREET)
            tip = _get_proactive_tip(summary)
            if tip:
                return greeting + "\n\n" + tip
            return greeting

        return pick(PARENT_DEFAULT)


def _get_proactive_tip(summary: dict) -> str:
    from core.responses import pick
    tips = []
    if summary.get("habits_pending", 0) > 0:
        p = summary["habits_pending"]
        tips.append(pick(PROACTIVE_HABITS).format(pending=p))
    if summary.get("health_today", 0) == 0 and summary.get("habits_pending", 0) == 0:
        tips.append(pick(PROACTIVE_HEALTH))
    if summary.get("events_today", 0) > 0:
        tips.append(pick(PROACTIVE_CALENDAR).format(count=summary["events_today"]))
    if not tips:
        return pick(PROACTIVE_EMPTY)
    return pick(tips)
