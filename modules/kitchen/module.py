from datetime import date

from modules.kitchen.storage import RecipeStorage, MealPlanStorage, ShoppingListStorage
from modules.kitchen.models import Difficulty, MealPlan, ShoppingList, ShoppingItem
from modules.kitchen.scenarios import render_menu
from core.responses import pick, KITCHEN_NEED_RECIPE, KITCHEN_EMPTY_RESULT, KITCHEN_PLAN_EMPTY, KITCHEN_SHOPPING_EMPTY

_recipe_storage = RecipeStorage()
_meal_plan_storage = MealPlanStorage()
_shopping_list_storage = ShoppingListStorage()


class KitchenModule:
    def __init__(self):
        self.storage = _recipe_storage
        self.meal_plans = _meal_plan_storage
        self.shopping_lists = _shopping_list_storage

    def handle(self, text: str, context: dict) -> str:
        text = text.lower()

        if "праздничн" in text or "праздник" in text:
            results = self.storage.by_tag("праздник")
            return self._format_list("🎉 Праздничное", results)

        if "ребенк" in text or "ребёнк" in text or "детск" in text:
            results = self.storage.by_tag("детское")
            return self._format_list("🧒 Для ребёнка", results)

        if "недел" in text:
            results = self._weekly_recipes()
            return self._format_list("📅 По плану недели", results)

        if "любим" in text or "избран" in text:
            results = self.storage.search(favorite=True)
            return self._format_list("Любимые рецепты", results)

        if "полезн" in text or "пп" in text:
            results = self.storage.search(healthy=True)
            return self._format_list("🥗 Полезные рецепты", results)

        if "замороз" in text:
            results = self.storage.search(freezer=True)
            return self._format_list("❄️ Рецепты для заморозки", results)

        if "быстр" in text or "5 минут" in text:
            results = self.storage.search(max_time=20)
            return self._format_list("🍳 Быстрые рецепты (до 20 мин)", results)

        if "завтрак" in text:
            results = self.storage.by_tag("завтрак")
            return self._format_list("На завтрак", results)

        if "обед" in text:
            results = self.storage.by_tag("обед")
            return self._format_list("На обед", results)

        if "ужин" in text:
            results = self.storage.by_tag("ужин")
            return self._format_list("На ужин", results)

        if "суп" in text:
            results = self.storage.by_category("суп")
            return self._format_list("Супы", results)

        if "салат" in text:
            results = self.storage.by_category("салат")
            return self._format_list("Салаты", results)

        if "сезон" in text:
            return self._handle_seasonal(text)

        if "меню" in text or "план" in text:
            return self._handle_meal_plan(text)

        if "покупк" in text or "список" in text:
            return self._handle_shopping_list(text)

        if "рецепт" in text:
            name = text.replace("рецепт", "").strip()
            if name and not any(w in name for w in ["просты", "быстр", "любим", "полезн", "легк"]):
                results = self.storage.search(query=name)
                if results:
                    return self._format_recipe(results[0])
                return f"😕 Рецепт '{name}' пока не нашёл. {pick(KITCHEN_EMPTY_RESULT)}"

        if "легк" in text or "прост" in text:
            results = self.storage.search(difficulty=Difficulty.EASY)
            return self._format_list("Простые рецепты", results)

        period = context.get("time", {}).get("period", "day")
        if period in ("morning", "night"):
            return f"🍳 {pick(KITCHEN_NEED_RECIPE)}\n\n" + render_menu()
        return render_menu()

    def _weekly_recipes(self) -> list:
        today = date.today()
        from datetime import timedelta
        seen: set[str] = set()
        result: list = []

        for i in range(8):
            day = today + timedelta(days=i)
            day_str = day.isoformat()
            plans = self.meal_plans.by_date(day_str)
            for plan in plans:
                for entry in plan.entries:
                    if entry.recipe_id not in seen:
                        recipe = self.storage.get(entry.recipe_id)
                        if recipe:
                            result.append(recipe)
                            seen.add(entry.recipe_id)

        return result

    def _handle_meal_plan(self, text: str) -> str:
        if "покажи" in text or "сегодня" in text:
            today = date.today().isoformat()
            plans = self.meal_plans.by_date(today)
            if not plans:
                return f"📅 План питания на сегодня не найден. {pick(KITCHEN_PLAN_EMPTY)}"
            return self._format_meal_plan(plans[0])

        if "создай" in text or "новый" in text:
            plan_id = f"plan_{len(self.meal_plans.all()) + 1:02d}"
            today = date.today().isoformat()
            plan = MealPlan(
                id=plan_id,
                date_from=today,
                date_to=today,
                notes="План на день",
            )
            self.meal_plans.add(plan)
            return f"📅 Создан новый план питания (id: {plan_id})"

        if "недел" in text:
            results = self._weekly_recipes()
            return self._format_list("📅 По плану недели", results)

        plans = self.meal_plans.all()
        if not plans:
            return f"📅 {pick(KITCHEN_PLAN_EMPTY)}"
        return self._format_plan_list(plans)

    def _handle_shopping_list(self, text: str) -> str:
        if "создай" in text or "новый" in text:
            list_id = f"list_{len(self.shopping_lists.all()) + 1:02d}"
            today = date.today().isoformat()
            shopping_list = ShoppingList(
                id=list_id,
                created_at=today,
                notes="Список покупок",
            )
            self.shopping_lists.add(shopping_list)
            return f"🛒 Создан новый список покупок (id: {list_id})"

        if "закрой" in text or "отметь" in text or "готов" in text:
            all_lists = self.shopping_lists.all()
            if not all_lists:
                return f"🛒 {pick(KITCHEN_SHOPPING_EMPTY)}"
            latest = all_lists[-1]
            for item in latest.items:
                if not item.checked:
                    item.checked = True
                    return f"✅ Отмечено: {item.ingredient_name}"
            return "🛒 Всё уже куплено"

        all_lists = self.shopping_lists.all()
        if not all_lists:
            return f"🛒 {pick(KITCHEN_SHOPPING_EMPTY)}"
        return self._format_shopping_list(all_lists[-1])

    def _handle_seasonal(self, text: str) -> str:
        if "зим" in text:
            results = [r for r in self.storage.all() if r.seasonality.value in ("зима", "всесезонное")]
            return self._format_list("Зимние рецепты", results)
        if "весн" in text:
            results = [r for r in self.storage.all() if r.seasonality.value in ("весна", "всесезонное")]
            return self._format_list("Весенние рецепты", results)
        if "лет" in text:
            results = [r for r in self.storage.all() if r.seasonality.value in ("лето", "всесезонное")]
            return self._format_list("Летние рецепты", results)
        if "осен" in text:
            results = [r for r in self.storage.all() if r.seasonality.value in ("осень", "всесезонное")]
            return self._format_list("Осенние рецепты", results)
        return "🍃 Напиши: «сезонные зимой» / «сезонные летом» и т.д."

    def _format_list(self, title: str, recipes: list) -> str:
        if not recipes:
            return f"😕 {title}: пока ничего нет. {pick(KITCHEN_EMPTY_RESULT)}"

        lines = [f"🍳 {title}:"]
        for r in recipes:
            time_str = f"{r.cooking_time} мин"
            diff_str = r.difficulty.value
            heart = " ❤️" if r.is_favorite else ""
            lines.append(f"  • {r.title} ({time_str}, {diff_str}){heart}")
        return "\n".join(lines)

    def _format_recipe(self, recipe) -> str:
        season_map = {
            "зима": "❄️", "весна": "🌸", "лето": "☀️",
            "осень": "🍂", "всесезонное": "🔄",
        }

        lines = [f"📖 {recipe.title}"]
        if recipe.description:
            lines.append(f"   {recipe.description}")
        lines.append(f"   Категория: {recipe.category}")
        lines.append(f"   Время: {recipe.cooking_time} мин")
        lines.append(f"   Сложность: {recipe.difficulty.value}")
        lines.append(f"   Порций: {recipe.servings}")

        season_icon = season_map.get(recipe.seasonality.value, "")
        lines.append(f"   Сезонность: {season_icon} {recipe.seasonality.value}")

        info = []
        if recipe.is_healthy:
            info.append("💚 полезно")
        if recipe.freezer_friendly:
            info.append("❄️ можно заморозить")
        if recipe.is_favorite:
            info.append("❤️ любимое блюдо семьи")
        if info:
            lines.append(f"   {' | '.join(info)}")

        lines.append("   Ингредиенты:")
        for ing in recipe.ingredients:
            mark = " (опционально)" if ing.optional else ""
            cat = f" [{ing.category}]" if ing.category else ""
            lines.append(f"    • {ing.name} — {ing.quantity}{cat}{mark}")

        lines.append("   Приготовление:")
        for i, step in enumerate(recipe.instructions, 1):
            lines.append(f"    {i}. {step}")

        if recipe.tags:
            lines.append(f"   Теги: {', '.join(recipe.tags)}")

        return "\n".join(lines)

    def _format_meal_plan(self, plan: MealPlan) -> str:
        lines = [f"📅 План питания: {plan.date_from} — {plan.date_to}"]
        if plan.notes:
            lines.append(f"   {plan.notes}")

        if not plan.entries:
            lines.append("   Пока нет записей")
            return "\n".join(lines)

        for entry in plan.entries:
            recipe = self.storage.get(entry.recipe_id)
            recipe_title = recipe.title if recipe else entry.recipe_id
            icon = {"завтрак": "🌅", "обед": "☀️", "ужин": "🌙", "перекус": "🍪"}
            meal_icon = icon.get(entry.meal_type.value, "🍽️")
            lines.append(f"   {meal_icon} {entry.meal_type.value}: {recipe_title} (x{entry.servings})")

        return "\n".join(lines)

    def _format_plan_list(self, plans: list[MealPlan]) -> str:
        lines = ["📅 Планы питания:"]
        for p in plans:
            count = len(p.entries)
            lines.append(f"  • {p.id}: {p.date_from} — {p.date_to} ({count} приёмов)")
        return "\n".join(lines)

    def _format_shopping_list(self, shopping_list: ShoppingList) -> str:
        lines = [f"🛒 Список покупок ({shopping_list.created_at})"]
        if shopping_list.notes:
            lines.append(f"   {shopping_list.notes}")

        if not shopping_list.items:
            lines.append("   Список пуст")
            return "\n".join(lines)

        grouped: dict[str, list[ShoppingItem]] = {}
        for item in shopping_list.items:
            cat = item.category if item.category else "разное"
            if cat not in grouped:
                grouped[cat] = []
            grouped[cat].append(item)

        for category, items in grouped.items():
            lines.append(f"   📂 {category}:")
            for item in items:
                status = "✅" if item.checked else "⬜"
                lines.append(f"    {status} {item.ingredient_name} — {item.quantity}")

        return "\n".join(lines)
