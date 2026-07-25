from datetime import date, timedelta
from modules.health.storage import HealthStorage

_storage = HealthStorage()

METRIC_ALIASES = {
    "вес": "вес", "weight": "вес",
    "вода": "вода", "воды": "вода", "воду": "вода", "water": "вода",
    "сон": "сон", "sleep": "сон", "часов сна": "сон",
    "шаги": "шаги", "steps": "шаги",
    "давление": "давление", "pressure": "давление",
    "самочувствие": "самочувствие", "настроение": "самочувствие",
}

METRIC_ICONS = {
    "вес": "⚖️", "вода": "💧", "сон": "🌙",
    "шаги": "🚶", "давление": "💓", "самочувствие": "😊",
}


_LOG_WARM = {
    "вес": "Отлично, держи руку на пульсе!",
    "вода": "Вода — жизнь! Ещё пару стаканов до нормы?",
    "сон": "Сон — лучшее лекарство!",
    "шаги": "Движение — сила! 🚶",
    "давление": "Контроль давления — забота о себе!",
    "самочувствие": "Эмоции важны. Рад, что ты замечаешь их.",
}


class HealthModule:
    def __init__(self):
        self.storage = _storage

    def handle(self, text: str, context: dict) -> str:
        text_lower = text.lower()
        time_info = context.get("time", {})

        if any(w in text_lower for w in ["запиш", "добав", "лог"]):
            return self._handle_log(text_lower)

        if any(w in text_lower for w in ["недел", "за 7", "статистик"]):
            return self._show_week()

        if any(w in text_lower for w in ["сегодня", "текущ"]):
            return self._show_today()

        result = self._show_default()
        period = time_info.get("period", "day")
        if self.storage.today_count() == 0:
            if period == "morning":
                result += "\n\nС утра хорошо записать вес и самочувствие — потом не забудешь!"
            elif period == "evening":
                result += "\n\nВечером удобно подвести итог дня. Как прошёл день?"
        return result

    def _handle_log(self, text: str) -> str:
        today_str = date.today().isoformat()

        for alias, metric in METRIC_ALIASES.items():
            if alias in text:
                value = self._extract_number(text)
                self.storage.add(today_str, metric, value)
                icon = METRIC_ICONS.get(metric, "")
                msg = f"{icon} Записал: {metric}"
                if value > 0:
                    msg += f" = {value}"
                warm = _LOG_WARM.get(metric, "")
                if warm:
                    msg += "\n" + warm
                return msg

        return "❤️ Что запишем? Например:\n  «запиши вес 75»\n  «запиши воду 8 стаканов»\n  «запиши сон 7 часов»"

    def _show_today(self) -> str:
        today_str = date.today().isoformat()
        records = self.storage.by_date(today_str)
        if not records:
            return "❤️ За сегодня ещё ничего не записано. Напиши «запиши вес 75»"
        lines = ["❤️ Здоровье за сегодня:"]
        for r in records:
            icon = METRIC_ICONS.get(r.metric, "")
            val = f" = {r.value}" if r.value else ""
            note = f" — {r.notes}" if r.notes else ""
            lines.append(f"  {icon} {r.metric}{val}{note}")
        return "\n".join(lines)

    def _show_week(self) -> str:
        today = date.today()
        week_ago = today - timedelta(days=6)
        records = self.storage.by_range(week_ago.isoformat(), today.isoformat())
        if not records:
            return "❤️ За неделю данных нет. Начни записывать: «запиши вес 75»"

        by_metric: dict[str, list[float]] = {}
        for r in records:
            if r.metric not in by_metric:
                by_metric[r.metric] = []
            by_metric[r.metric].append(r.value)

        lines = [f"❤️ Здоровье за неделю ({week_ago} — {today}):"]
        for metric, values in by_metric.items():
            icon = METRIC_ICONS.get(metric, "")
            avg = sum(values) / len(values)
            vals = ", ".join(str(v) for v in values)
            lines.append(f"  {icon} {metric}: {vals} (среднее {avg:.1f})")
        return "\n".join(lines)

    def _show_default(self) -> str:
        today_str = date.today().isoformat()
        records = self.storage.by_date(today_str)
        lines = ["❤️ Здоровье:"]
        if records:
            lines.append("  За сегодня:")
            for r in records:
                icon = METRIC_ICONS.get(r.metric, "")
                lines.append(f"    {icon} {r.metric}: {r.value}")
        else:
            lines.append("  За сегодня данных нет")

        latest_weight = self.storage.latest("вес")
        if latest_weight:
            lines.append(f"  ⚖️ Последний вес: {latest_weight.value} ({latest_weight.date})")

        lines.append("")
        lines.append("Напиши:")
        lines.append("  «запиши вес 75»")
        lines.append("  «вода 8 стаканов»")
        lines.append("  «сон 7 часов»")
        lines.append("  «самочувствие отличное»")
        return "\n".join(lines)

    def _extract_number(self, text: str) -> float:
        for word in text.split():
            try:
                return float(word.replace(",", "."))
            except ValueError:
                continue
        return 0
