from datetime import date


class Skill:
    name = "base"
    title = ""
    icon = ""

    def get_advice(self, topic: str = "", age: str = "") -> str:
        return ""

    def get_tips(self) -> list[dict]:
        return getattr(self, 'TIPS', [])

    def get_seasonal(self, season: str = "") -> str:
        return ""

    def _format_tips(self, tips: list[dict]) -> str:
        lines = [f"{self.icon} {self.title}:"]
        for t in tips:
            lines.append(f"\n  {t['title']}")
            lines.append(f"    {t['body']}")
        return "\n".join(lines)

    def _filter_by_age(self, tips: list[dict], age: str) -> list[dict]:
        if not age:
            return tips
        try:
            age_num = int(age)
        except (ValueError, TypeError):
            return tips
        filtered = []
        for t in tips:
            age_range = t.get("age", "")
            if not age_range:
                filtered.append(t)
                continue
            parts = age_range.split("-")
            if len(parts) == 2:
                try:
                    min_age = int(parts[0])
                    max_age = int(parts[1])
                    if min_age <= age_num <= max_age:
                        filtered.append(t)
                except ValueError:
                    filtered.append(t)
        return filtered if filtered else tips

    @staticmethod
    def _get_current_season() -> str:
        month = date.today().month
        if month in (12, 1, 2):
            return "зима"
        elif month in (3, 4, 5):
            return "весна"
        elif month in (6, 7, 8):
            return "лето"
        else:
            return "осень"
