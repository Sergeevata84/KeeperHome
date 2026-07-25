import pytest
from skills import get_all_skills, get_skill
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


class TestSkills:
    def test_all_skills_loaded(self):
        skills = get_all_skills()
        assert len(skills) >= 10

    def test_get_skill_by_name(self):
        adhd = get_skill("adhd")
        assert adhd is not None
        assert adhd.name == "adhd"

    def test_get_skill_invalid(self):
        assert get_skill("nonexistent") is None

    def test_adhd_get_advice(self):
        adhd = ADHD()
        advice = adhd.get_advice()
        assert "СДВГ" in advice
        assert "Таймер" in advice

    def test_adhd_get_advice_short(self):
        adhd = ADHD()
        advice = adhd.get_advice("кратко")
        assert "СДВГ" in advice or "лайфхак" in advice

    def test_adhd_age_filter(self):
        adhd = ADHD()
        advice = adhd.get_advice(age="5")
        assert "СДВГ" in advice

    def test_cleaning_get_advice(self):
        cleaning = Cleaning()
        advice = cleaning.get_advice()
        assert "Уборка" in advice or "уборк" in advice

    def test_cleaning_daily(self):
        cleaning = Cleaning()
        advice = cleaning.get_advice("ежедневно")
        assert "кровать" in advice or "посуду" in advice

    def test_cleaning_seasonal(self):
        cleaning = Cleaning()
        advice = cleaning.get_seasonal("зима")
        assert "зима" in advice.lower() or "утепл" in advice.lower()

    def test_parenting_get_advice(self):
        parenting = Parenting()
        advice = parenting.get_advice()
        assert "Воспитание" in advice or "вниман" in advice

    def test_parenting_evening(self):
        parenting = Parenting()
        advice = parenting.get_advice("вечер")
        assert "ритуал" in advice or "объяти" in advice

    def test_parenting_age_filter(self):
        parenting = Parenting()
        advice = parenting.get_advice(age="12")
        assert "Воспитание" in advice or "вниман" in advice

    def test_cooking_get_advice(self):
        cooking = Cooking()
        advice = cooking.get_advice()
        assert "Кулинария" in advice or "мис-ан-плас" in advice

    def test_cooking_fast(self):
        cooking = Cooking()
        advice = cooking.get_advice("быстро")
        assert "Быстрые" in advice or "омлет" in advice or "паста" in advice.lower()

    def test_sleep_get_advice(self):
        sleep = Sleep()
        advice = sleep.get_advice()
        assert "Сон" in advice or "телефон" in advice

    def test_sleep_fast(self):
        sleep = Sleep()
        advice = sleep.get_advice("быстро")
        assert "уснуть" in advice or "дыхание" in advice

    def test_health_get_advice(self):
        health = Health()
        advice = health.get_advice()
        assert "Здоровье" in advice or "воду" in advice

    def test_health_pc(self):
        health = Health()
        advice = health.get_advice("за ПК")
        assert "компьютер" in advice or "глаз" in advice or "20-20-20" in advice

    def test_health_seasonal(self):
        health = Health()
        advice = health.get_seasonal("лето")
        assert "лето" in advice.lower() or "воду" in advice.lower()

    def test_budget_get_advice(self):
        budget = Budget()
        advice = budget.get_advice()
        assert "Бюджет" in advice or "50/30/20" in advice

    def test_budget_tips(self):
        budget = Budget()
        advice = budget.get_advice("советы")
        assert "эконом" in advice.lower() or "покупа" in advice.lower()

    def test_shopping_get_advice(self):
        shopping = Shopping()
        advice = shopping.get_advice()
        assert "Покупки" in advice or "список" in advice

    def test_shopping_list(self):
        shopping = Shopping()
        advice = shopping.get_advice("список")
        assert "список" in advice.lower() or "Продукты" in advice

    def test_mental_health_get_advice(self):
        mh = MentalHealth()
        advice = mh.get_advice()
        assert "Ментальное" in advice or "дыхание" in advice

    def test_mental_health_mama(self):
        mh = MentalHealth()
        advice = mh.get_advice("мама")
        assert "мама" in advice.lower() or "ты" in advice.lower()

    def test_emergency_get_advice(self):
        em = Emergency()
        advice = em.get_advice()
        assert "Экстренные" in advice or "аптечк" in advice.lower()

    def test_emergency_kit(self):
        em = Emergency()
        advice = em.get_advice("аптечка")
        assert "аптечк" in advice.lower() or "пластыр" in advice.lower()

    def test_get_tips_base(self):
        budget = Budget()
        tips = budget.get_tips()
        assert len(tips) > 0
        assert "title" in tips[0]
        assert "body" in tips[0]
