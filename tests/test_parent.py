import pytest
from modules.parent.module import ParentModule


def make_module() -> ParentModule:
    return ParentModule()


def test_parent_default():
    m = make_module()
    res = m.handle("что-то", {})
    assert len(res) > 5


def test_parent_tired():
    m = make_module()
    res = m.handle("устала", {})
    assert len(res) > 10


def test_parent_sleep():
    m = make_module()
    res = m.handle("хочу спать", {})
    assert len(res) > 10


def test_parent_tasks():
    m = make_module()
    res = m.handle("дела", {})
    assert len(res) > 5


def test_parent_hungry():
    m = make_module()
    res = m.handle("есть хочу", {})
    assert len(res) > 5


def test_parent_greet():
    m = make_module()
    res = m.handle("мама", {})
    assert len(res) > 5
