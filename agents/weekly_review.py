from datetime import date, timedelta


class WeeklyReviewAgent:
    def handle(self, text: str, context: dict) -> str:
        today = date.today()
        week_start = today - timedelta(days=today.weekday())

        lines = [f"📊 Еженедельный обзор ({week_start} — {today}):\n"]

        try:
            from core.storage import get_today_habits_completed, get_habit_count
            total = get_habit_count()
            if total > 0:
                lines.append(f"🌿 Привычки: {total} активных привычек")
        except Exception:
            pass

        try:
            from core.storage import get_schedule
            entries = get_schedule()
            if entries:
                persons = {}
                for e in entries:
                    p = e.get("person", "?")
                    persons.setdefault(p, 0)
                    persons[p] += 1
                for p, c in persons.items():
                    name = {"me": "Я", "child": "Ребёнок", "family": "Семья"}.get(p, p)
                    lines.append(f"📅 Расписание: {c} записей для {name}")
            else:
                lines.append("📅 Расписание: пока пустое")
        except Exception:
            pass

        try:
            from core.storage import get_today_health_count
            health = get_today_health_count()
            lines.append(f"❤️ Здоровье: {health} записей сегодня")
        except Exception:
            pass

        try:
            from core.storage import get_events_by_date_range
            events = get_events_by_date_range(week_start.isoformat(), today.isoformat())
            if events:
                lines.append(f"📅 Событий на неделе: {len(events)}")
            else:
                lines.append("📅 Событий на неделе: нет")
        except Exception:
            pass

        try:
            from core.storage import get_db
            conn = get_db()
            row = conn.execute("SELECT COUNT(*) as cnt FROM dialog_log WHERE date(created_at) = date('now', 'localtime')").fetchone()
            conn.close()
            if row and row["cnt"] > 0:
                lines.append(f"💬 Диалогов сегодня: {row['cnt']}")
        except Exception:
            pass

        lines.append(f"\nХорошей недели! 🌟")
        return "\n".join(lines)
