import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from modules.kitchen.models import Recipe, Ingredient, Difficulty, Seasonality, MealPlan, MealPlanEntry, MealType, ShoppingList, ShoppingItem
from modules.kitchen.storage import RecipeStorage, MealPlanStorage, ShoppingListStorage


class TestRecipeStorage:
    def setup_method(self):
        self.storage = RecipeStorage()

    def make_recipe(self, id="01", title="Test", **kwargs) -> Recipe:
        defaults = dict(
            id=id, title=title, description="Test recipe",
            category="основное", cooking_time=30,
            difficulty=Difficulty.EASY, servings=4,
            ingredients=[Ingredient(name="test", quantity="1 шт")],
            instructions=["Do something"],
            tags=["быстро", "полезно"], seasonality=Seasonality.ALL_YEAR,
            freezer_friendly=False, is_healthy=True, is_favorite=False,
        )
        defaults.update(kwargs)
        return Recipe(**defaults)

    def test_add_and_get(self):
        recipe = self.make_recipe("t01")
        self.storage.add(recipe)
        got = self.storage.get("t01")
        assert got is not None
        assert got.title == "Test"

    def test_get_nonexistent(self):
        assert self.storage.get("nonexistent") is None

    def test_remove(self):
        recipe = self.make_recipe("t02")
        self.storage.add(recipe)
        assert self.storage.remove("t02") is True
        assert self.storage.get("t02") is None

    def test_remove_nonexistent(self):
        assert self.storage.remove("nonexistent") is False

    def test_search_by_tag(self):
        self.storage.add(self.make_recipe("t01", tags=["быстро"]))
        self.storage.add(self.make_recipe("t02", tags=["полезно"]))
        self.storage.add(self.make_recipe("t03", tags=["праздник"]))

        results = self.storage.search(tags=["быстро"])
        assert any(r.id == "t01" for r in results)
        assert len(results) > 0

        results = self.storage.search(tags=["быстро", "полезно"])
        assert any(r.id in ("t01", "t02") for r in results)
        assert len(results) >= 2

    def test_search_by_category(self):
        self.storage.add(self.make_recipe("t01", category="суп"))
        self.storage.add(self.make_recipe("t02", category="салат"))

        results = self.storage.search(category="суп")
        assert any(r.id == "t01" for r in results)

    def test_search_by_max_time(self):
        self.storage.add(self.make_recipe("t01", cooking_time=10))
        self.storage.add(self.make_recipe("t02", cooking_time=30))
        self.storage.add(self.make_recipe("t03", cooking_time=60))

        results = self.storage.search(max_time=20)
        assert any(r.id == "t01" for r in results)

        results = self.storage.search(max_time=30)
        assert any(r.id in ("t01", "t02") for r in results)

    def test_search_by_difficulty(self):
        self.storage.add(self.make_recipe("t01", difficulty=Difficulty.EASY))
        self.storage.add(self.make_recipe("t02", difficulty=Difficulty.HARD))

        results = self.storage.search(difficulty=Difficulty.EASY)
        assert any(r.id == "t01" for r in results)

    def test_search_by_healthy(self):
        self.storage.add(self.make_recipe("t01", is_healthy=True))
        self.storage.add(self.make_recipe("t02", is_healthy=False))

        results = self.storage.search(healthy=True)
        assert any(r.id == "t01" for r in results)

    def test_search_by_favorite(self):
        self.storage.add(self.make_recipe("t01", is_favorite=True))
        self.storage.add(self.make_recipe("t02", is_favorite=False))

        results = self.storage.search(favorite=True)
        assert any(r.id == "t01" for r in results)

    def test_search_by_freezer(self):
        self.storage.add(self.make_recipe("t01", freezer_friendly=True))
        self.storage.add(self.make_recipe("t02", freezer_friendly=False))

        results = self.storage.search(freezer=True)
        assert any(r.id == "t01" for r in results)

    def test_search_by_query(self):
        self.storage.add(self.make_recipe("t01", title="Куриный суп"))
        self.storage.add(self.make_recipe("t02", title="Греческий салат"))

        results = self.storage.search(query="суп")
        assert any(r.id == "t01" for r in results)

        results = self.storage.search(query="салат")
        assert any(r.id == "t02" for r in results)

    def test_search_query_in_ingredient(self):
        self.storage.add(self.make_recipe("t01", title="Блюдо",
            ingredients=[Ingredient(name="курица", quantity="500г")]))
        results = self.storage.search(query="курица")
        assert any(r.id == "t01" for r in results)

    def test_all(self):
        self.storage.add(self.make_recipe("t01"))
        self.storage.add(self.make_recipe("t02"))
        assert len(self.storage.all()) >= 2

    def test_by_tag(self):
        self.storage.add(self.make_recipe("t01", tags=["завтрак"]))
        results = self.storage.by_tag("завтрак")
        assert any(r.id == "t01" for r in results)

    def test_by_category(self):
        self.storage.add(self.make_recipe("t01", category="суп"))
        results = self.storage.by_category("суп")
        assert any(r.id == "t01" for r in results)

    def test_multiple_filters(self):
        self.storage.add(self.make_recipe("t01",
            tags=["быстро"], cooking_time=10, is_healthy=True))
        self.storage.add(self.make_recipe("t02",
            tags=["быстро"], cooking_time=30, is_healthy=True))
        self.storage.add(self.make_recipe("t03",
            tags=["полезно"], cooking_time=10, is_healthy=True))

        results = self.storage.search(tags=["быстро"], max_time=15, healthy=True)
        assert any(r.id == "t01" for r in results)


class TestMealPlanStorage:
    def setup_method(self):
        self.storage = MealPlanStorage()

    def make_plan(self, id="p01") -> MealPlan:
        return MealPlan(
            id=id, date_from="2026-07-06", date_to="2026-07-12",
            entries=[
                MealPlanEntry(id="e01", date="2026-07-06", meal_type=MealType.BREAKFAST, recipe_id="r01", servings=2),
            ],
            notes="Weekly plan",
        )

    def test_add_and_get(self):
        plan = self.make_plan("p01")
        self.storage.add(plan)
        got = self.storage.get("p01")
        assert got is not None
        assert got.id == "p01"

    def test_get_nonexistent(self):
        assert self.storage.get("nonexistent") is None

    def test_remove(self):
        self.storage.add(self.make_plan("p01"))
        assert self.storage.remove("p01") is True
        assert self.storage.get("p01") is None

    def test_by_date(self):
        self.storage.add(self.make_plan("p01"))
        results = self.storage.by_date("2026-07-08")
        assert len(results) == 1
        results = self.storage.by_date("2026-07-20")
        assert len(results) == 0

    def test_all(self):
        self.storage.add(self.make_plan("p01"))
        self.storage.add(self.make_plan("p02"))
        assert len(self.storage.all()) >= 2

    def test_add_entry(self):
        plan = self.make_plan("p01")
        self.storage.add(plan)
        entry = MealPlanEntry(id="e02", date="2026-07-06", meal_type=MealType.DINNER, recipe_id="r02")
        result = self.storage.add_entry("p01", entry)
        assert result is True
        assert len(self.storage.get("p01").entries) == 2

    def test_add_entry_nonexistent_plan(self):
        entry = MealPlanEntry(id="e99", date="2026-07-06", meal_type=MealType.DINNER, recipe_id="r99")
        result = self.storage.add_entry("nonexistent", entry)
        assert result is False


class TestShoppingListStorage:
    def setup_method(self):
        self.storage = ShoppingListStorage()

    def make_list(self, id="l01") -> ShoppingList:
        return ShoppingList(
            id=id, created_at="2026-07-06",
            items=[
                ShoppingItem(ingredient_name="Молоко", quantity="1л", category="молочка"),
                ShoppingItem(ingredient_name="Хлеб", quantity="1 шт", category="хлеб"),
            ],
            notes="Weekly shopping",
        )

    def test_add_and_get(self):
        sl = self.make_list("l01")
        self.storage.add(sl)
        got = self.storage.get("l01")
        assert got is not None
        assert got.id == "l01"

    def test_get_nonexistent(self):
        assert self.storage.get("nonexistent") is None

    def test_remove(self):
        self.storage.add(self.make_list("l01"))
        assert self.storage.remove("l01") is True
        assert self.storage.get("l01") is None

    def test_toggle_item(self):
        self.storage.add(self.make_list("l01"))
        result = self.storage.toggle_item("l01", 0)
        assert result is True
        sl = self.storage.get("l01")
        assert sl.items[0].checked is True

        result = self.storage.toggle_item("l01", 0)
        sl = self.storage.get("l01")
        assert sl.items[0].checked is False

    def test_toggle_item_invalid_index(self):
        self.storage.add(self.make_list("l01"))
        result = self.storage.toggle_item("l01", 99)
        assert result is False

    def test_toggle_item_nonexistent_list(self):
        result = self.storage.toggle_item("nonexistent", 0)
        assert result is False

    def test_all(self):
        self.storage.add(self.make_list("l01"))
        self.storage.add(self.make_list("l02"))
        assert len(self.storage.all()) >= 2


if __name__ == "__main__":
    tests = [TestRecipeStorage, TestMealPlanStorage, TestShoppingListStorage]
    for test_cls in tests:
        for method_name in dir(test_cls):
            if method_name.startswith("test_"):
                instance = test_cls()
                instance.setup_method()
                getattr(instance, method_name)()
                print(f"  PASS: {test_cls.__name__}.{method_name}")
    print("All kitchen tests passed!")
