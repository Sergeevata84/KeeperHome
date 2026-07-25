from datetime import date
from modules.habits.storage import HabitStorage

_storage = HabitStorage()


class HabitsModule:
    def __init__(self):
        self.storage = _storage

    def handle(self, text: str, context: dict) -> str:
        text_lower = text.lower()

        if any(w in text_lower for w in ["добав", "создай", "нов"]):
            return self._handle_add(text)

        if any(w in text_lower for w in ["удал", "отмен"]):
            return self._handle_delete(text)

        if any(w in text_lower for w in ["отмет", "сделал", "выполн", "готов"]):
            return self._handle_log(text)

        if any(w in text_lower for w in ["прогресс", "статистик", "недел", "streak"]):
            return self._show_progress()

        return self._show_today()

    def _handle_add(self, text: str) -> str:
        name = text.lower().replace("добавь", "").replace("создай", "").replace("новую привычку", "").replace("привычку", "").replace("привычка", "").strip()
        if not name:
            return "🌿 Что добавим? Напиши: «добавь привычку <название»\n   Например: «добавь зарядку»"
        hid = self.storage.add(name.title())
        return f"🌿 Привычка «{name.title()}» добавлена! Теперь отмечай её каждый день."

    def _handle_delete(self, text: str) -> str:
        habits = self.storage.all()
        if not habits:
            return "🌿 Нет привычек для удаления"

        for word in text.split():
            if word.isdigit():
                if self.storage.delete(int(word)):
                    return f"🗑 Привычка #{word} удалена"
                return f"😕 Привычка #{word} не найдена"

        lines = ["🌿 Напиши «удали <номер>», например «удали 1»:"]
        for h in habits:
            lines.append(f"  #{h.id} · {h.name}")
        return "\n".join(lines)

    def _handle_log(self, text: str) -> str:
        habits = self.storage.all()
        if not habits:
            return "🌿 Нет привычек. Сначала добавь: «добавь привычку зарядка»"

        today_str = date.today().isoformat()

        for h in habits:
            if h.name.lower() in text.lower():
                self.storage.log(h.id, today_str)
                streak = self.storage.streak(h.id)
                return f"✅ Отметил «{h.name}»! 🔥 streak: {streak} дней"

        self.storage.log(habits[0].id, today_str)
        streak = self.storage.streak(habits[0].id)
        return f"✅ Отметил «{habits[0].name}»! 🔥 streak: {streak} дней"

    def _show_today(self) -> str:
        habits = self.storage.today()
        if not habits:
            return "🌿 Нет привычек. Напиши «добавь привычку <название»\n   Например: «добавь привычку читать 10 минут»"

        done = [h for h in habits if h.done_today]
        pending = [h for h in habits if not h.done_today]
        total = len(habits)

        lines = [f"🌿 Привычки на сегодня ({done}/{total}):"]
        if pending:
            lines.append("")
            lines.append("  ⬜ Осталось:")
            for h in pending:
                lines.append(f"    • {h.name} 🔥 {h.streak} дней")
        if done:
            lines.append("")
            lines.append("  ✅ Выполнено:")
            for h in done:
                lines.append(f"    • {h.name} 🔥 {h.streak} дней")
        if not habits:
            lines.append("  Пока ничего")

        lines.append("")
        lines.append("Напиши: «отметь зарядку», «добавь привычку <название»")
        return "\n".join(lines)

    def _show_progress(self) -> str:
        habits = self.storage.all()
        if not habits:
            return "🌿 Пока нет привычек. Добавь первую!"

        lines = ["🌿 Прогресс по привычкам:"]
        for h in habits:
            streak = self.storage.streak(h.id)
            lines.append(f"  • {h.name} — 🔥 {streak} дней подряд")
        return "\n".join(lines)
