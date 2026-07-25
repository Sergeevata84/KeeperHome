from dataclasses import dataclass, field
from enum import Enum


class Difficulty(Enum):
    EASY = "легко"
    MEDIUM = "средне"
    HARD = "сложно"


class Seasonality(Enum):
    WINTER = "зима"
    SPRING = "весна"
    SUMMER = "лето"
    AUTUMN = "осень"
    ALL_YEAR = "всесезонное"


class MealType(Enum):
    BREAKFAST = "завтрак"
    LUNCH = "обед"
    DINNER = "ужин"
    SNACK = "перекус"


@dataclass
class Ingredient:
    name: str
    quantity: str
    category: str = ""
    optional: bool = False


@dataclass
class Recipe:
    id: str
    title: str
    description: str = ""
    category: str = ""
    cooking_time: int = 0
    difficulty: Difficulty = Difficulty.EASY
    servings: int = 1
    ingredients: list[Ingredient] = field(default_factory=list)
    instructions: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    seasonality: Seasonality = Seasonality.ALL_YEAR
    freezer_friendly: bool = False
    is_healthy: bool = False
    is_favorite: bool = False


@dataclass
class ShoppingItem:
    ingredient_name: str
    quantity: str
    category: str = ""
    checked: bool = False


@dataclass
class ShoppingList:
    id: str
    created_at: str = ""
    items: list[ShoppingItem] = field(default_factory=list)
    notes: str = ""


@dataclass
class MealPlanEntry:
    id: str
    date: str
    meal_type: MealType
    recipe_id: str
    servings: int = 1


@dataclass
class MealPlan:
    id: str
    date_from: str
    date_to: str
    entries: list[MealPlanEntry] = field(default_factory=list)
    notes: str = ""
