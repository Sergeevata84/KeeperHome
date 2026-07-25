from agents.researcher import ResearcherAgent
from agents.meal_planner import MealPlannerAgent
from agents.weekly_review import WeeklyReviewAgent


def get_agent(name: str):
    AGENTS = {
        "researcher": ResearcherAgent,
        "meal_planner": MealPlannerAgent,
        "weekly_review": WeeklyReviewAgent,
    }
    cls = AGENTS.get(name)
    return cls() if cls else None
