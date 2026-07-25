from skills.base import Skill


class Cooking(Skill):
    name = "cooking"
    title = "Кулинария"
    icon = "🍳"

    TIPS = [
        {"title": "Мис-ан-плас", "body": "Подготовь все ингредиенты ДО начала готовки. Сэкономит 30% времени."},
        {"title": "Порционные заготовки", "body": "Нарежь овощи на неделю в выходные — в будни готовка в 2 раза быстрее."},
        {"title": "Одна сковорода", "body": "Рецепты из одной сковороды = меньше посуды, меньше уборки."},
        {"title": "Заморозка — магия", "body": "Свари суп на 2 дня, заморозь половину. В сложный день — разогрел и сыт."},
        {"title": "Специи решают", "body": "Паприка, куркума, зира, чеснок — базовый набор преображает любое блюдо."},
        {"title": "Овощи в духовке", "body": "Нарежь, сбрызни маслом, запеки 20 мин при 200°C — гарнир готов."},
        {"title": "Правило 5 ингредиентов", "body": "Ищи рецепты из 5 продуктов — меньше головной боли, больше шансов приготовить."},
    ]

    QUICK_RECIPES = [
        "Паста с чесноком и маслом",
        "Омлет с овощами",
        "Гречка с овощами на сковороде",
        "Бутерброды с авокадо и яйцом",
    ]

    def get_advice(self, topic: str = "", age: str = "") -> str:
        if topic == "быстро":
            return self._get_quick_recipes()
        return self._format_tips(self.TIPS)

    def _get_quick_recipes(self) -> str:
        try:
            from modules.kitchen.storage import RecipeStorage
            storage = RecipeStorage()
            fast_recipes = storage.search(max_time=20)
            if fast_recipes:
                lines = ["🍳 Быстрые рецепты (до 20 мин) из базы:"]
                for r in fast_recipes[:6]:
                    lines.append(f"  • {r.title} ({r.cooking_time} мин)")
                return "\n".join(lines)
        except Exception:
            pass

        lines = ["🍳 Быстрые ужины (до 20 мин):"]
        for recipe in self.QUICK_RECIPES:
            lines.append(f"  • {recipe}")
        return "\n".join(lines)
