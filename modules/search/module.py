"""Unified search module — queries all module storages and returns a consolidated summary."""
from datetime import date
from core import storage as core_storage
from modules.habits.storage import HabitStorage
from modules.health.storage import HealthStorage


class SearchModule:
    def handle(self, text: str, context: dict) -> str:
        query = self._extract_query(text)
        if not query or len(query) < 2:
            return self._help()

        parts = []

        recipes = self._search_recipes(query)
        if recipes:
            parts.append(recipes)

        events = self._search_events(query)
        if events:
            parts.append(events)

        habits = self._search_habits(query)
        if habits:
            parts.append(habits)

        health = self._search_health(query)
        if health:
            parts.append(health)

        schedule = self._search_schedule(query)
        if schedule:
            parts.append(schedule)

        if not parts:
            return f"🔍 По запросу «{query}» ничего не найдено.\nПопробуй: рецепт, событие, привычку, здоровье или расписание."

        summary = f"🔍 Результаты поиска: «{query}»\n" + "\n".join(parts)
        return summary

    def _extract_query(self, text: str) -> str:
        text = text.lower()
        for prefix in ["найди", "поиск", "ищи", "найти", "найди всё", "что у меня по"]:
            if prefix in text:
                text = text.replace(prefix, "", 1).strip()
                break
        text = text.strip(" .,!?;:\"'")
        return text

    def _search_recipes(self, query: str) -> str | None:
        try:
            results = core_storage.search_recipes(query)
            if not results:
                return None
            lines = [f"🍽 Рецепты ({len(results)}):"]
            for r in results[:5]:
                lines.append(f"  • {r['title']}")
            if len(results) > 5:
                lines.append(f"  ... и ещё {len(results) - 5}")
            return "\n".join(lines)
        except Exception:
            return None

    def _search_events(self, query: str) -> str | None:
        try:
            results = core_storage.search_events(query)
            if not results:
                return None
            lines = [f"📅 События ({len(results)}):"]
            for r in results[:5]:
                lines.append(f"  • {r['date']} — {r['title']}")
            if len(results) > 5:
                lines.append(f"  ... и ещё {len(results) - 5}")
            return "\n".join(lines)
        except Exception:
            return None

    def _search_habits(self, query: str) -> str | None:
        try:
            s = HabitStorage()
            all_h = s.all()
            matched = [h for h in all_h if query in h.name.lower()]
            if not matched:
                return None
            lines = [f"🌿 Привычки ({len(matched)}):"]
            for h in matched:
                status = "✅" if h.done_today else "⬜"
                lines.append(f"  {status} {h.name}")
            return "\n".join(lines)
        except Exception:
            return None

    def _search_health(self, query: str) -> str | None:
        try:
            s = HealthStorage()
            today_records = s.by_date(date.today().isoformat())
            matched = [r for r in today_records if query in r.metric.lower() or query in (r.notes or "").lower()]
            if not matched:
                return None
            lines = [f"❤️ Здоровье ({len(matched)}):"]
            for r in matched:
                lines.append(f"  • {r.metric}: {r.value} — {r.notes or '—'}")
            return "\n".join(lines)
        except Exception:
            return None

    def _search_schedule(self, query: str) -> str | None:
        try:
            rows = core_storage.get_schedule()
            matched = [r for r in rows if query in r.get("activity", "").lower() or query in r.get("label", "").lower()]
            if not matched:
                return None
            lines = [f"📋 Расписание ({len(matched)}):"]
            for r in matched:
                days_str = f" [{r['day_of_week']}]" if r.get("day_of_week") else ""
                lines.append(f"  • {r['person']}{days_str}: {r['time_start']}-{r['time_end']} — {r['activity']}")
            return "\n".join(lines)
        except Exception:
            return None

    @staticmethod
    def _help() -> str:
        return (
            "🔍 Поиск по всем разделам\n"
            "Напиши: «найди курица», «поиск спорт», «что у меня по здоровью»\n"
            "Ищет по рецептам, событиям, привычкам, здоровью и расписанию."
        )
