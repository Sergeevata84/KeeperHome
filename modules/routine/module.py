from modules.routine.storage import RoutineStorage
from modules.routine.models import PERSON_NAMES
from core.responses import pick, ROUTINE_ADVICE

_storage = RoutineStorage()

DAY_NAMES = ["пн", "вт", "ср", "чт", "пт", "сб", "вс"]
DAY_NAMES_FULL = {"пн": "понедельник", "вт": "вторник", "ср": "среда", "чт": "четверг", "пт": "пятница", "сб": "суббота", "вс": "воскресенье"}
PERSON_ALIASES = {
    "я": "me", "мой": "me", "моя": "me",
    "ребен": "child", "ребён": "child", "миша": "child", "михаил": "child",
    "семь": "family", "все": "family",
}


class RoutineModule:
    def __init__(self):
        self.storage = _storage

    def handle(self, text: str, context: dict) -> str:
        text_lower = text.lower()

        if any(w in text_lower for w in ["добав", "нов", "запиш", "создай"]):
            return self._handle_add(text_lower)

        if any(w in text_lower for w in ["удал", "отмен"]):
            return self._handle_delete(text_lower)

        if any(w in text_lower for w in ["кто", "занят", "свобод", "статус"]):
            return self._show_status()

        if any(w in text_lower for w in ["расписани", "режим", "мой день", "план"]):
            return self._show_schedule()

        if any(w in text_lower for w in ["совет", "подскаж", "что дел"]):
            return self._show_advice()

        return self._show_default(context)

    def _handle_add(self, text: str) -> str:
        person = "me"
        for alias, p in PERSON_ALIASES.items():
            if alias in text:
                person = p
                break

        if "работ" in text:
            activity, label = "work", "работа"
        elif "школ" in text or "урок" in text:
            activity, label = "school", "школа"
        elif "трен" in text or "спорт" in text:
            activity, label = "sport", "тренировка"
        elif "сон" in text or "спать" in text:
            activity, label = "sleep", "сон"
        elif "гул" in text or "прогулк" in text:
            activity, label = "walk", "прогулка"
        elif "круж" in text or "секц" in text or "заняти" in text:
            activity, label = "club", "кружок"
        else:
            activity, label = "other", "другое"

        times = self._extract_times(text)
        if not times:
            return "📅 Напиши время: «добавь расписание: ребёнок в школе с 9 до 15»"

        day = self._extract_day(text)
        eid = self.storage.add(person, times[0], times[1], activity, day, label)
        name = PERSON_NAMES.get(person, person)
        day_str = f" по {DAY_NAMES_FULL.get(day, day)}" if day else ""
        return f"📅 Записал: {name} — {label}{day_str} ({times[0]}–{times[1]})"

    def _handle_delete(self, text: str) -> str:
        entries = self.storage.all()
        if not entries:
            return "📅 Нет записей в расписании"

        for word in text.split():
            if word.isdigit():
                if self.storage.delete(int(word)):
                    return f"🗑 Запись #{word} удалена"
                return f"😕 Запись #{word} не найдена"

        lines = ["📅 Напиши «удали <номер»:"]
        for e in entries:
            name = PERSON_NAMES.get(e.person, e.person)
            lines.append(f"  #{e.id} · {name} — {e.label} ({e.time_start}–{e.time_end})")
        return "\n".join(lines)

    def _show_status(self) -> str:
        ctx = self.storage.context()
        lines = ["📅 Сейчас:"]
        for pid, pname in [("me", "Я"), ("child", "Ребёнок"), ("family", "Семья")]:
            info = ctx.get(pid, {})
            if info.get("busy"):
                lines.append(f"  👤 {pname}: занят — {info['label']} (до {info['until']})")
            else:
                lines.append(f"  👤 {pname}: свободен")
        return "\n".join(lines)

    def _show_schedule(self) -> str:
        entries = self.storage.all()
        if not entries:
            return "📅 Расписание пустое. Добавь: «добавь: ребёнок в школе с 9 до 15»"

        by_person: dict[str, list] = {}
        for e in entries:
            by_person.setdefault(e.person, []).append(e)

        lines = ["📅 Расписание:"]
        for pid, pname in [("me", "Я"), ("child", "Ребёнок"), ("family", "Семья")]:
            slots = by_person.get(pid, [])
            if slots:
                lines.append(f"\n  {pname}:")
                for s in slots:
                    day_str = f" [{s.day_of_week}]" if s.day_of_week else ""
                    lines.append(f"    • {s.time_start}–{s.time_end} {s.label}{day_str}")
        return "\n".join(lines)

    def _show_advice(self) -> str:
        ctx = self.storage.context()
        me = ctx.get("me", {})
        child = ctx.get("child", {})

        if me.get("busy") and child.get("busy"):
            return "📅 Оба заняты — спокойное время для своих дел."
        if me.get("busy") and not child.get("busy"):
            return "📅 Ребёнок свободен — возможно, ему нужно внимание."
        if not me.get("busy") and child.get("busy"):
            return pick(ROUTINE_ADVICE)
        return "📅 Все свободны — отличное время для семейных дел!"

    def _show_default(self, context: dict = None) -> str:
        ctx = self.storage.context()
        me = ctx.get("me", {})
        child = ctx.get("child", {})
        time_info = (context or {}).get("time", {})
        lines = ["📅 Режим дня:"]
        lines.append(f"  👤 Я: {'занят — ' + me.get('label', '') if me.get('busy') else 'свободен'}")
        lines.append(f"  👤 Ребёнок: {'занят — ' + child.get('label', '') if child.get('busy') else 'свободен'}")
        period = time_info.get("period", "day")
        if period == "morning":
            lines.append("  ☀️ Утро — самое продуктивное время!")
        elif period == "evening":
            lines.append("  🌆 Вечер — время подвести итоги дня.")
        elif period == "night":
            lines.append("  🌙 Уже поздно. Может, пора отдыхать?")
        lines.append("")
        lines.append("Команды:")
        lines.append("  «добавь: ребёнок в школе с 9 до 15»")
        lines.append("  «кто занят?» / «совет» / «расписание»")
        return "\n".join(lines)

    def _extract_times(self, text: str) -> list[str] | None:
        import re
        times = re.findall(r"\d{1,2}[:.]\d{2}", text)
        if len(times) >= 2:
            return [t.replace(".", ":") for t in times[:2]]
        nums = re.findall(r"\d{1,2}", text)
        if len(nums) >= 2:
            return [f"{int(nums[0]):02d}:00", f"{int(nums[1]):02d}:00"]
        return None

    def _extract_day(self, text: str) -> str:
        for full, short in DAY_NAMES_FULL.items():
            if full in text or short in text:
                return full
        if "завтр" in text:
            from datetime import date, timedelta
            return DAY_NAMES[(date.today() + timedelta(days=1)).weekday()]
        return ""
