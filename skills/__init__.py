from skills.adhd import ADHD
from skills.cleaning import Cleaning
from skills.parenting import Parenting
from skills.cooking import Cooking
from skills.sleep import Sleep
from skills.health import Health
from skills.budget import Budget
from skills.shopping import Shopping
from skills.mental_health import MentalHealth
from skills.emergency import Emergency


def get_all_skills() -> list[str]:
    return [
        f"  🧠 adhd — советы для СДВГ ({len(ADHD.TIPS)} активностей)",
        f"  🧹 cleaning — график уборки ({len(Cleaning.TIPS)} советов)",
        f"  👶 parenting — идеи для детей ({len(Parenting.TIPS)} активностей)",
        f"  🍳 cooking — кулинарные лайфхаки ({len(Cooking.TIPS)} советов)",
        f"  🌙 sleep — гигиена сна ({len(Sleep.TIPS)} советов)",
        f"  ❤️ health — здоровье ({len(Health.TIPS)} советов)",
        f"  💰 budget — семейный бюджет ({len(Budget.TIPS)} советов)",
        f"  🛒 shopping — умные покупки ({len(Shopping.TIPS)} советов)",
        f"  🧘 mental_health — ментальное здоровье ({len(MentalHealth.TIPS)} советов)",
        f"  🚨 emergency — экстренные ситуации ({len(Emergency.TIPS)} советов)",
    ]


def get_skill_keywords() -> dict:
    return {
        "adhd": ["сдвг", "гиперактив", "adhd", "невнимательн"],
        "cleaning": ["уборк", "чистот", "клининг", "порядок"],
        "cooking": ["готов", "кулинар", "рецепт", "повар", "кухн"],
        "health": ["здоров", "спорт", "тренировк", "за пк", "компьютер"],
        "parenting": ["воспитан", "ребен", "ребён", "родител"],
        "sleep": ["сон", "спать", "бессон", "уснуть", "заснуть"],
        "budget": ["бюджет", "деньги", "трат", "эконом", "финанс"],
        "shopping": ["покупк", "магазин", "список покупок", "супермаркет"],
        "mental_health": ["стресс", "тревог", "настроен", "выгоран", "устал"],
        "emergency": ["аптечк", "пожар", "потерял", "порез", "отравлен"],
    }


def get_skill(name: str):
    SKILLS = {
        "adhd": ADHD,
        "cleaning": Cleaning,
        "parenting": Parenting,
        "cooking": Cooking,
        "sleep": Sleep,
        "health": Health,
        "budget": Budget,
        "shopping": Shopping,
        "mental_health": MentalHealth,
        "emergency": Emergency,
    }
    cls = SKILLS.get(name)
    return cls() if cls else None
