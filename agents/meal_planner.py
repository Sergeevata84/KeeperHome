from datetime import date, timedelta


class MealPlannerAgent:
    def handle(self, text: str, context: dict) -> str:
        text_lower = text.lower()

        if "недел" in text_lower or "7 день" in text_lower or "план" in text_lower:
            return self._plan_week()

        if "сегодня" in text_lower or "день" in text_lower:
            return self._plan_today()

        return self._plan_today()

    def _plan_today(self) -> str:
        return (
            "🍽 План на сегодня:\n"
            "  завтрак: каша или яичница\n"
            "  обед: суп + салат\n"
            "  ужин: что-то из любимых рецептов\n"
            "  перекус: фрукты, орехи\n\n"
            "Напиши «кухня» для поиска рецептов или «создай меню» для плана на неделю."
        )

    def _plan_week(self) -> str:
        meals = {
            "ПН": "Овсянка / Суп с фрикадельками / Курица с рисом",
            "ВТ": "Яичница / Гречка с грибами / Рыба с овощами",
            "СР": "Творог с фруктами / Борщ / Паста Болоньезе",
            "ЧТ": "Сырники / Салат с тунцом / Запечённая курица",
            "ПТ": "Мюсли / Куриный суп / Пицца домашняя",
            "СБ": "Блины / Овощное рагу / Стейк с картошкой",
            "ВС": "Яйцо пашот / Паста с морепродуктами / Запеканка",
        }
        lines = ["🍽 Меню на неделю:"]
        for day, menu in meals.items():
            lines.append(f"  {day}: {menu}")
        return "\n".join(lines)
