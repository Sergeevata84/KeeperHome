import pytest
from modules.home.module import HomeModule


def make_module() -> HomeModule:
    return HomeModule()


def test_home_default():
    m = make_module()
    res = m.handle("дом", {})
    assert len(res) > 10


def test_home_clean():
    m = make_module()
    res = m.handle("уборка", {})
    assert "график" in res or "уборк" in res or "кровать" in res or "посуду" in res


def test_home_clean_schedule():
    m = make_module()
    res = m.handle("график уборки", {})
    assert "Пн" in res or "кухня" in res or "график" in res


def test_home_comfort():
    m = make_module()
    res = m.handle("уют", {})
    assert len(res) > 10


def test_home_pc():
    m = make_module()
    res = m.handle("долго за пк", {})
    assert "20-20-20" in res or "глаз" in res or "компьютер" in res
