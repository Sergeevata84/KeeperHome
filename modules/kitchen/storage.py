from modules.kitchen.models import Recipe, Difficulty, Seasonality, MealPlan, MealPlanEntry, ShoppingList, Ingredient


class RecipeStorage:
    def __init__(self):
        self._recipes: dict[str, Recipe] = {}
        self._load_from_db()

    def _load_from_db(self) -> None:
        try:
            from core.storage import load_all_recipes
            raw = load_all_recipes()
            for r in raw:
                recipe = Recipe(
                    id=r["id"],
                    title=r["title"],
                    description=r.get("description", ""),
                    category=r.get("category", ""),
                    cooking_time=r.get("cooking_time", 0),
                    difficulty=Difficulty(r.get("difficulty", "легко"))
                        if r.get("difficulty") in ("легко", "средне", "сложно")
                        else Difficulty.EASY,
                    servings=r.get("servings", 1),
                    ingredients=[
                        Ingredient(**ing) if isinstance(ing, dict) else ing
                        for ing in r.get("ingredients", [])
                    ],
                    instructions=r.get("instructions", []),
                    tags=r.get("tags", []),
                    seasonality=Seasonality(r["seasonality"]) if "seasonality" in r and r["seasonality"] in
                        ("зима", "весна", "лето", "осень", "всесезонное") else Seasonality.ALL_YEAR,
                    freezer_friendly=r.get("freezer_friendly", False),
                    is_healthy=r.get("is_healthy", False),
                    is_favorite=r.get("is_favorite", False),
                )
                self._recipes[recipe.id] = recipe
        except Exception:
            pass

    def _persist(self, recipe: Recipe) -> None:
        try:
            from core.storage import save_recipe
            save_recipe({
                "id": recipe.id,
                "title": recipe.title,
                "description": recipe.description,
                "category": recipe.category,
                "cooking_time": recipe.cooking_time,
                "difficulty": recipe.difficulty.value,
                "servings": recipe.servings,
                "ingredients": [
                    {"name": i.name, "quantity": i.quantity, "category": i.category, "optional": i.optional}
                    for i in recipe.ingredients
                ],
                "instructions": recipe.instructions,
                "tags": recipe.tags,
                "seasonality": recipe.seasonality.value,
                "freezer_friendly": recipe.freezer_friendly,
                "is_healthy": recipe.is_healthy,
                "is_favorite": recipe.is_favorite,
            })
        except Exception:
            pass

    def add(self, recipe: Recipe) -> None:
        self._recipes[recipe.id] = recipe
        self._persist(recipe)

    def update(self, recipe: Recipe) -> None:
        self._recipes[recipe.id] = recipe
        self._persist(recipe)

    def get(self, recipe_id: str) -> Recipe | None:
        return self._recipes.get(recipe_id)

    def remove(self, recipe_id: str) -> bool:
        if recipe_id in self._recipes:
            del self._recipes[recipe_id]
        try:
            from core.storage import delete_recipe
            return delete_recipe(recipe_id)
        except Exception:
            return recipe_id not in self._recipes

    def search(
        self,
        tags: list[str] | None = None,
        category: str | None = None,
        max_time: int | None = None,
        difficulty: Difficulty | None = None,
        query: str | None = None,
        healthy: bool | None = None,
        favorite: bool | None = None,
        freezer: bool | None = None,
    ) -> list[Recipe]:
        results = list(self._recipes.values())

        if tags:
            results = [r for r in results if any(t in r.tags for t in tags)]
        if category:
            results = [r for r in results if r.category == category]
        if max_time is not None:
            results = [r for r in results if r.cooking_time <= max_time]
        if difficulty:
            results = [r for r in results if r.difficulty == difficulty]
        if healthy is not None:
            results = [r for r in results if r.is_healthy == healthy]
        if favorite is not None:
            results = [r for r in results if r.is_favorite == favorite]
        if freezer is not None:
            results = [r for r in results if r.freezer_friendly == freezer]
        if query:
            q = query.lower()
            results = [
                r for r in results
                if q in r.title.lower() or q in r.description.lower()
                or any(q in ing.name.lower() for ing in r.ingredients)
            ]
        return results

    def all(self) -> list[Recipe]:
        return list(self._recipes.values())

    def by_tag(self, tag: str) -> list[Recipe]:
        return [r for r in self._recipes.values() if tag in r.tags]

    def by_category(self, category: str) -> list[Recipe]:
        return [r for r in self._recipes.values() if r.category == category]


class MealPlanStorage:
    def __init__(self):
        self._plans: dict[str, MealPlan] = {}

    def _persist_plan(self, plan: MealPlan) -> None:
        try:
            from core.storage import get_db
            conn = get_db()
            conn.execute(
                "INSERT OR REPLACE INTO meal_plans (id, date_from, date_to, notes) VALUES (?, ?, ?, ?)",
                (plan.id, plan.date_from, plan.date_to, plan.notes),
            )
            for entry in plan.entries:
                conn.execute(
                    "INSERT OR REPLACE INTO meal_plan_entries (id, plan_id, date, meal_type, recipe_id, servings) VALUES (?, ?, ?, ?, ?, ?)",
                    (entry.id, plan.id, entry.date, entry.meal_type.value, entry.recipe_id, entry.servings),
                )
            conn.commit()
            conn.close()
        except Exception:
            pass

    def add(self, plan: MealPlan) -> None:
        self._plans[plan.id] = plan
        self._persist_plan(plan)

    def get(self, plan_id: str) -> MealPlan | None:
        return self._plans.get(plan_id)

    def remove(self, plan_id: str) -> bool:
        if plan_id in self._plans:
            del self._plans[plan_id]
            return True
        return False

    def by_date(self, date_str: str) -> list[MealPlan]:
        return [
            p for p in self._plans.values()
            if p.date_from <= date_str <= p.date_to
        ]

    def all(self) -> list[MealPlan]:
        return list(self._plans.values())

    def add_entry(self, plan_id: str, entry: MealPlanEntry) -> bool:
        plan = self._plans.get(plan_id)
        if plan is None:
            return False
        plan.entries.append(entry)
        self._persist_plan(plan)
        return True


class ShoppingListStorage:
    def __init__(self):
        self._lists: dict[str, ShoppingList] = {}

    def _persist_list(self, shopping_list: ShoppingList) -> None:
        try:
            from core.storage import get_db
            conn = get_db()
            conn.execute(
                "INSERT OR REPLACE INTO shopping_lists (id, created_at, notes) VALUES (?, ?, ?)",
                (shopping_list.id, shopping_list.created_at, shopping_list.notes),
            )
            conn.execute("DELETE FROM shopping_items WHERE list_id = ?", (shopping_list.id,))
            for item in shopping_list.items:
                conn.execute(
                    "INSERT INTO shopping_items (list_id, ingredient_name, quantity, category, checked) VALUES (?, ?, ?, ?, ?)",
                    (shopping_list.id, item.ingredient_name, item.quantity, item.category, 1 if item.checked else 0),
                )
            conn.commit()
            conn.close()
        except Exception:
            pass

    def add(self, shopping_list: ShoppingList) -> None:
        self._lists[shopping_list.id] = shopping_list
        self._persist_list(shopping_list)

    def get(self, list_id: str) -> ShoppingList | None:
        return self._lists.get(list_id)

    def remove(self, list_id: str) -> bool:
        if list_id in self._lists:
            del self._lists[list_id]
            return True
        return False

    def toggle_item(self, list_id: str, item_index: int) -> bool:
        shopping_list = self._lists.get(list_id)
        if shopping_list is None:
            return False
        if item_index < 0 or item_index >= len(shopping_list.items):
            return False
        shopping_list.items[item_index].checked = not shopping_list.items[item_index].checked
        self._persist_list(shopping_list)
        return True

    def all(self) -> list[ShoppingList]:
        return list(self._lists.values())
