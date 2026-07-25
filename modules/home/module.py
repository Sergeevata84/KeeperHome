from core.responses import pick, HOME_DEFAULT, HOME_CLEAN, HOME_COMFORT, HOME_PC


class HomeModule:
    def handle(self, text: str, context: dict) -> str:
        text = text.lower()
        summary = context.get("summary", {})
        day_info = context.get("day", {})

        if any(w in text for w in ["уборк", "прибер", "чистот", "убира", "мою", "пылесос"]):
            return pick(HOME_CLEAN) + "\n" + self._cleaning_schedule()

        if any(w in text for w in ["уют", "ремонт", "мебель", "дизайн", "перестанов"]):
            return pick(HOME_COMFORT)

        if any(w in text for w in ["долг", "пк", "компьют", "сижу", "экран", "монитор"]):
            return pick(HOME_PC)

        response = pick(HOME_DEFAULT)
        if day_info.get("is_weekend"):
            response += "\n\nВыходной! Может, генеральная уборка или просто отдых?"
        if summary.get("routine_child_busy"):
            response += "\nРебёнок сейчас занят — можешь спокойно заняться делами."
        return response

    def _cleaning_schedule(self) -> str:
        import datetime
        days = ["пн", "вт", "ср", "чт", "пт", "сб", "вс"]
        schedule = [
            "🌅 Пн: спальня — постель, пыль, зеркала",
            "🌅 Вт: гостиная — пылесос, диваны, столы",
            "🌅 Ср: кухня — плита, раковина, пол",
            "🌅 Чт: ванная — раковина, ванна, зеркала",
            "🌅 Пт: прихожая — обувь, коврик, вешалка",
            "🌅 Сб: генеральная — окна/балкон",
            "🌅 Вс: отдых — минимум уборки, максимум уюта",
        ]
        today = days[datetime.datetime.now().weekday()]
        lines = ["", "🗓 График уборки по дням:"]
        for s in schedule:
            marker = "👉" if s.startswith(f"🌅 {today}:") else "  "
            lines.append(f"{marker} {s.removeprefix('🌅 ')}")
        return "\n".join(lines)
