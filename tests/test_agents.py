import pytest
from agents import get_agent
from agents.researcher import ResearcherAgent
from agents.meal_planner import MealPlannerAgent
from agents.weekly_review import WeeklyReviewAgent


class TestResearcher:
    def test_get_agent(self):
        agent = get_agent("researcher")
        assert agent is not None

    def test_get_agent_invalid(self):
        assert get_agent("nonexistent") is None

    def test_list_skills(self):
        agent = ResearcherAgent()
        res = agent.handle("навыки", {})
        assert "навык" in res or "скилл" in res or "adhd" in res

    def test_adhd_advice(self):
        agent = ResearcherAgent()
        res = agent.handle("расскажи про сдвг", {})
        assert "СДВГ" in res or "Таймер" in res or "активност" in res

    def test_cleaning_advice(self):
        agent = ResearcherAgent()
        res = agent.handle("совет по уборке", {})
        assert "Уборка" in res or "уборк" in res

    def test_sleep_advice(self):
        agent = ResearcherAgent()
        res = agent.handle("как уснуть", {})
        assert "Сон" in res or "уснуть" in res or "телефон" in res


class TestMealPlanner:
    def test_get_agent(self):
        agent = get_agent("meal_planner")
        assert agent is not None

    def test_plan_today(self):
        agent = MealPlannerAgent()
        res = agent.handle("что готовить сегодня", {})
        assert "сегодня" in res or "завтрак" in res

    def test_plan_week(self):
        agent = MealPlannerAgent()
        res = agent.handle("план питания на неделю", {})
        assert "недел" in res or "ПН" in res or "меню" in res


class TestWeeklyReview:
    def test_get_agent(self):
        agent = get_agent("weekly_review")
        assert agent is not None

    def test_review(self):
        agent = WeeklyReviewAgent()
        res = agent.handle("обзор недели", {})
        assert "обзор" in res or "недел" in res
