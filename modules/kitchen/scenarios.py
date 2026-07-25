from dataclasses import dataclass
from datetime import date, timedelta
from typing import Callable

from modules.kitchen.models import Recipe
from modules.kitchen.storage import RecipeStorage, MealPlanStorage


@dataclass
class Scenario:
    icon: str
    title: str
    keyword: str
    get_recipes: Callable[[RecipeStorage, MealPlanStorage | None], list[Recipe]]


def _weekly_plan_recipes(
    storage: RecipeStorage,
    meal_plans: MealPlanStorage | None,
) -> list[Recipe]:
    if meal_plans is None:
        return []

    today = date.today()
    week_end = today + timedelta(days=7)
    seen: set[str] = set()
    result: list[Recipe] = []

    for i in range(8):
        day = today + timedelta(days=i)
        day_str = day.isoformat()
        plans = meal_plans.by_date(day_str)
        for plan in plans:
            for entry in plan.entries:
                if entry.recipe_id not in seen:
                    recipe = storage.get(entry.recipe_id)
                    if recipe:
                        result.append(recipe)
                        seen.add(entry.recipe_id)

    return result


MAIN_MENU = [
    Scenario(
        icon="🍳",
        title="Быстро (до 20 минут)",
        keyword="быстро",
        get_recipes=lambda s, _: s.search(max_time=20),
    ),
    Scenario(
        icon="🥗",
        title="Полезно",
        keyword="полезно",
        get_recipes=lambda s, _: s.search(healthy=True),
    ),
    Scenario(
        icon="🎉",
        title="Праздничное",
        keyword="праздник",
        get_recipes=lambda s, _: s.by_tag("праздник"),
    ),
    Scenario(
        icon="❄️",
        title="Из заморозки",
        keyword="заморозка",
        get_recipes=lambda s, _: s.search(freezer=True),
    ),
    Scenario(
        icon="🧒",
        title="Для ребёнка",
        keyword="ребенок",
        get_recipes=lambda s, _: s.by_tag("детское"),
    ),
    Scenario(
        icon="📅",
        title="По плану недели",
        keyword="неделя",
        get_recipes=_weekly_plan_recipes,
    ),
]


def render_menu() -> str:
    header = [
        "🍳 Кухня — Что приготовить сегодня?",
        "",
        "Выбери категорию:",
        "",
    ]

    items = [f"  {s.icon} {s.title}" for s in MAIN_MENU]

    footer = [
        "",
        "─" * 30,
        "Или напиши название блюда",
        "(напр. «борщ», «овсянка», «салат»)",
    ]

    return "\n".join(header + items + footer)
