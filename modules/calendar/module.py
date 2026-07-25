from datetime import date, timedelta
import re
from modules.calendar.storage import EventStorage
from modules.calendar.models import Event
from core.nlp import parse_calendar_event

_storage = EventStorage()

_SINGLE_WORD_DATE = re.compile(r'^(завтра|послезавтра|сегодня|календарь|события|событие)\W*$')
_QUESTION_WORDS = re.compile(r'^(что|какие|какой|какая|какие|когда|где|сколько|как|почему|зачем|чей|кто|куда|откуда|зачем)\b')


class CalendarModule:
    def __init__(self):
        self.storage = _storage

    def handle(self, text: str, context: dict) -> str:
        text_lower = text.lower().strip()

        # Try NLU parsing for natural-language event creation
        action_phrases = ["добав", "создай", "нов", "запиш", "напомни", "запланируй"]
        has_action = any(w in text_lower for w in action_phrases)
        parsed = parse_calendar_event(text_lower)
        if parsed and parsed.title and not _is_query_only(text_lower):
            if parsed.date or has_action:
                if not parsed.date:
                    parsed.date = date.today().isoformat()
                self.storage.add(title=parsed.title, date=parsed.date, time=parsed.time, category=parsed.category)
                return self._format_added(parsed)

        if any(w in text_lower for w in ["удал", "отмен", "отмени"]):
            return self._handle_delete(text_lower)

        if any(w in text_lower for w in ["завтр"]):
            return self._show_date(date.today() + timedelta(days=1))

        if any(w in text_lower for w in ["сегодня", "текущ", "сейча"]):
            return self._show_date(date.today())

        if any(w in text_lower for w in ["недел", "дней"]):
            return self._show_week()

        if any(w in text_lower for w in ["поиск", "найд", "найди"]):
            return self._handle_search(text_lower)

        return self._show_default()

    def _handle_add(self, text: str) -> str:
        parsed = parse_calendar_event(text)
        if parsed and parsed.title:
            self.storage.add(title=parsed.title, date=parsed.date, time=parsed.time, category=parsed.category)
            return self._format_added(parsed)
        return "📅 Что добавим? Напиши: «добавь название на дату»\n   Например: «добавь день рождения на 2026-07-10»"

    def _handle_delete(self, text: str) -> str:
        events = self.storage.by_date(date.today().isoformat())
        if not events:
            return "📅 На сегодня нет событий для удаления"

        for word in text.split():
            if word.isdigit():
                eid = int(word)
                if self.storage.delete(eid):
                    return f"🗑 Событие #{eid} удалено"
                return f"😕 Событие #{eid} не найдено"

        events = self.storage.upcoming(5)
        if events:
            lines = ["📅 Вот последние события. Напиши «удали <номер>»:"]
            for e in events:
                lines.append(f"  #{e.id} · {e.date} — {e.title}")
            return "\n".join(lines)
        return "📅 Нет событий для удаления"

    def _handle_search(self, text: str) -> str:
        query = text.replace("поиск", "").replace("найди", "").replace("найти", "").strip()
        if not query:
            return "📅 Что ищем? Напиши: «найди день рождения»"
        results = self.storage.search(query)
        if not results:
            return f"😕 По запросу «{query}» ничего не найдено"
        return self._format_events(f"🔍 Результаты поиска: {query}", results)

    def _show_date(self, target_date: date) -> str:
        date_str = target_date.isoformat()
        events = self.storage.by_date(date_str)
        if not events:
            return f"📅 На {date_str} событий нет. Хочешь добавить?"
        return self._format_events(f"📅 {date_str}", events)

    def _show_week(self) -> str:
        today = date.today()
        week_end = today + timedelta(days=6)
        events = self.storage.by_date_range(today.isoformat(), week_end.isoformat())
        if not events:
            return f"📅 На неделю ({today} — {week_end}) событий нет"
        return self._format_events(f"📅 Неделя ({today} — {week_end})", events)

    def _show_default(self) -> str:
        today = date.today().isoformat()
        today_events = self.storage.by_date(today)
        upcoming = self.storage.upcoming(5)

        lines = [f"📅 Сегодня ({today})"]
        if today_events:
            for e in today_events:
                time_str = f" в {e.time}" if e.time else ""
                lines.append(f"  • {e.title}{time_str}")
        else:
            lines.append("  Нет событий")

        if upcoming:
            lines.append("")
            lines.append("📌 Ближайшие:")
            for e in upcoming:
                if e.date != today:
                    time_str = f" {e.time}" if e.time else ""
                    lines.append(f"  • {e.date} — {e.title}{time_str}")
        else:
            lines.append("")
            lines.append("  Других событий пока нет")

        lines.append("")
        lines.append("Напиши: «добавь <событие> на <дата>» или «сегодня»")
        return "\n".join(lines)

    def _format_added(self, parsed) -> str:
        parts = [f"📅 Добавил: «{parsed.title}»"]
        if parsed.date:
            parts.append(f"на {parsed.date}")
        if parsed.time:
            parts.append(f"в {parsed.time}")
        if parsed.category:
            parts.append(f"[{parsed.category}]")
        return " ".join(parts) + "\n\nНапиши: «сегодня» или «завтра» чтобы посмотреть события"

    def _format_events(self, header: str, events: list[Event]) -> str:
        lines = [header]
        for e in events:
            time_str = f" в {e.time}" if e.time else ""
            cat_str = f" [{e.category}]" if e.category else ""
            lines.append(f"  #{e.id} · {e.date}{time_str} — {e.title}{cat_str}")
        return "\n".join(lines)


def _is_query_only(text: str) -> bool:
    if _SINGLE_WORD_DATE.search(text):
        return True
    if _QUESTION_WORDS.match(text):
        return True
    return False
