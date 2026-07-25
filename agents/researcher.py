import json
import os
from datetime import date


KNOWLEDGE_BASE_PATH = os.path.join(os.path.dirname(__file__), "..", "skills")


class ResearcherAgent:
    def handle(self, text: str, context: dict) -> str:
        text_lower = text.lower()
        age = context.get("child_age", "")

        if "навык" in text_lower or "скилл" in text_lower or "skills" in text_lower:
            return self._list_skills()

        if "уборк" in text_lower or "чистот" in text_lower or "клининг" in text_lower:
            from skills.cleaning import Cleaning
            skill = Cleaning()
            if "сезон" in text_lower:
                season = self._extract_season(text_lower)
                return skill.get_seasonal(season)
            if "ежеднев" in text_lower:
                return skill.get_advice("ежедневно")
            return skill.get_advice()

        if "сдвг" in text_lower or "гиперактив" in text_lower or "adhd" in text_lower:
            from skills.adhd import ADHD
            skill = ADHD()
            if "кратк" in text_lower:
                return skill.get_advice("кратко")
            return skill.get_advice(age=age)

        if ("сон" in text_lower or "спать" in text_lower or "бессон" in text_lower or "уста" in text_lower):
            from skills.sleep import Sleep
            skill = Sleep()
            if "быстр" in text_lower or "заснуть" in text_lower:
                return skill.get_advice("быстро")
            return skill.get_advice()

        if ("готов" in text_lower or "кулинар" in text_lower or "рецепт" in text_lower or "повар" in text_lower):
            from skills.cooking import Cooking
            skill = Cooking()
            if "быстр" in text_lower:
                return skill.get_advice("быстро")
            return skill.get_advice()

        if ("здоров" in text_lower or "спорт" in text_lower or "тренировк" in text_lower or "пк" in text_lower or "компьют" in text_lower):
            from skills.health import Health
            skill = Health()
            if "сезон" in text_lower:
                season = self._extract_season(text_lower)
                return skill.get_seasonal(season)
            if "за пк" in text_lower or "комп" in text_lower:
                return skill.get_advice("за ПК")
            return skill.get_advice()

        if ("воспитан" in text_lower or "ребен" in text_lower or "ребён" in text_lower or "родител" in text_lower):
            from skills.parenting import Parenting
            skill = Parenting()
            if "вечер" in text_lower:
                return skill.get_advice("вечер")
            return skill.get_advice(age=age)

        if ("бюджет" in text_lower or "деньги" in text_lower or "трат" in text_lower or "эконом" in text_lower or "финанс" in text_lower):
            from skills.budget import Budget
            skill = Budget()
            if "совет" in text_lower:
                return skill.get_advice("советы")
            if "семейн" in text_lower:
                return skill.get_advice("семейный")
            return skill.get_advice()

        if ("покупк" in text_lower or "магазин" in text_lower or "список покупок" in text_lower or "супермаркет" in text_lower):
            from skills.shopping import Shopping
            skill = Shopping()
            if "быстр" in text_lower:
                return skill.get_advice("быстро")
            if "список" in text_lower:
                return skill.get_advice("список")
            return skill.get_advice()

        if ("стресс" in text_lower or "тревог" in text_lower or "настроен" in text_lower or "выгоран" in text_lower):
            from skills.mental_health import MentalHealth
            skill = MentalHealth()
            if "мама" in text_lower:
                return skill.get_advice("мама")
            if "быстро" in text_lower:
                return skill.get_advice("быстро")
            return skill.get_advice()

        if ("аптечк" in text_lower or "пожар" in text_lower or "потерял" in text_lower or "порез" in text_lower or "отравлен" in text_lower):
            from skills.emergency import Emergency
            skill = Emergency()
            if "аптечк" in text_lower:
                return skill.get_advice("аптечка")
            if "ребён" in text_lower or "ребен" in text_lower:
                return skill.get_advice("ребёнок")
            return skill.get_advice()

        return self._list_skills()

    def _list_skills(self) -> str:
        from skills import get_all_skills, get_skill_keywords
        lines = ["🔍 Доступные навыки:"]
        lines.extend(get_all_skills())
        lines.append("")
        lines.append("💡 Примеры запросов:")
        keywords = get_skill_keywords()
        examples = {
            "adhd": "«расскажи про СДВГ»",
            "cleaning": "«совет по уборке»",
            "cooking": "«быстрый рецепт»",
            "health": "«здоровье за компьютером»",
            "parenting": "«воспитание ребёнка»",
            "sleep": "«как уснуть»",
            "budget": "«семейный бюджет»",
            "shopping": "«список покупок»",
            "mental_health": "«мне тяжело»",
            "emergency": "«аптечка»",
        }
        for skill, example in examples.items():
            kw = ", ".join(keywords[skill][:3])
            lines.append(f"  {example} ({kw})")
        return "\n".join(lines)

    def _extract_season(self, text: str) -> str:
        if "зим" in text:
            return "зима"
        if "весн" in text:
            return "весна"
        if "лет" in text:
            return "лето"
        if "осен" in text:
            return "осень"
        return ""
