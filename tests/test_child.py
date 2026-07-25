import pytest
from modules.child.module import ChildModule


def make_module() -> ChildModule:
    return ChildModule()


def test_child_occupy():
    m = make_module()
    res = m.handle("чем занять ребенка", {})
    assert len(res) > 20
    assert any(w in res for w in ["зарядка", "танцы", "лепка", "рисование", "батут", "конструктор", "разминка", "движени", "иде", "йога", "активное", "творческ", "спокойн"]), f"Response: {res[:200]}"


def test_child_adhd():
    m = make_module()
    res = m.handle("сдвг", {})
    assert "СДВГ" in res or "сдвг" in res or "внимания" in res or "распорядок" in res


def test_child_adhd_long():
    m = make_module()
    res = m.handle("ребенок с сдвг", {})
    assert len(res) > 40


def test_child_occupy_with_routine():
    from datetime import datetime
    day_names = ["пн", "вт", "ср", "чт", "пт", "сб", "вс"]
    today = day_names[datetime.now().weekday()]
    ctx = {
        "routine": {
            "me": {"busy": True, "activity": "work", "label": "работа", "until": "18:00"},
            "child": {"busy": False, "activity": "free", "label": "", "until": ""},
        }
    }
    m = make_module()
    res = m.handle("ребенок задергал", ctx)
    assert "зарядка" in res or "танцы" in res or "занять" in res


def test_child_occupy_child_busy():
    ctx = {
        "routine": {
            "child": {"busy": True, "activity": "school", "label": "школа", "until": "15:00"},
        }
    }
    m = make_module()
    res = m.handle("чем занять", ctx)
    assert "расписанию" in res or "школе" in res


def test_child_greet():
    m = make_module()
    res = m.handle("привет", {})
    assert len(res) > 5


def test_child_school():
    m = make_module()
    res = m.handle("школа", {})
    assert len(res) > 5


def test_child_game():
    m = make_module()
    res = m.handle("поиграть", {})
    assert len(res) > 5


def test_child_default():
    m = make_module()
    res = m.handle("что-то непонятное", {})
    assert len(res) > 5
