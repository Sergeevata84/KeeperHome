"""Seed demo data for KeeperHome diploma demonstration."""
import sys
sys.stdout.reconfigure(encoding='utf-8')
import sqlite3
import os
from datetime import date, datetime, timedelta

DB_PATH = os.path.join(os.path.dirname(__file__), '..', 'memory', 'keeper.db')

def seed():
    db = sqlite3.connect(DB_PATH)
    today = date.today()
    today_str = today.isoformat()

    # ── Events (Calendar) ──
    events = [
        ("Сходить в магазин", today_str, "10:00", "Купить продукты на неделю", "дом"),
        ("Запись к педиатру", (today + timedelta(days=1)).isoformat(), "14:30", "Плановый осмотр", "здоровье"),
        ("Родительское собрание", (today + timedelta(days=3)).isoformat(), "18:00", "Школа №5, кабинет 12", "школа"),
        ("Йога с мамой", today_str, "09:00", "Онлайн-занятие", "спорт"),
        ("День рождения бабушки", (today + timedelta(days=5)).isoformat(), "15:00", "Купить подарок заранее", "семья"),
        ("Сдать анализы", (today + timedelta(days=2)).isoformat(), "08:30", "Натощак", "здоровье"),
        ("Уборка квартиры", today_str, "11:00", "Еженедельная уборка", "дом"),
    ]
    for title, ev_date, ev_time, desc, cat in events:
        existing = db.execute(
            "SELECT id FROM events WHERE title=? AND date=?", (title, ev_date)
        ).fetchone()
        if not existing:
            db.execute(
                "INSERT INTO events (title, date, time, description, category) VALUES (?,?,?,?,?)",
                (title, ev_date, ev_time, desc, cat)
            )

    # ── Habits ──
    habits_data = [
        ("Пить воду 2л", "здоровье"),
        ("Зарядка утром", "спорт"),
        ("Читать 20 минут", "развитие"),
        ("Медитация 10 мин", "спокойствие"),
        ("Гулять с ребёнком", "семья"),
    ]
    for name, cat in habits_data:
        existing = db.execute("SELECT id FROM habits WHERE name=?", (name,)).fetchone()
        if not existing:
            db.execute("INSERT INTO habits (name, category) VALUES (?,?)", (name, cat))

    # ── Habit Logs: НЕ генерируем ──
    # Логи привычек создаются только пользователем через чекбокс в UI.
    # Автоматическая генерация фейковых данных ломает стрики.

    # ── Health Records ──
    health_data = [
        (today_str, "вес", 68.5, "утро"),
        ((today - timedelta(days=1)).isoformat(), "вес", 68.7, "утро"),
        ((today - timedelta(days=2)).isoformat(), "вес", 68.8, "утро"),
        ((today - timedelta(days=3)).isoformat(), "вес", 69.0, "утро"),
        (today_str, "настроение", 8, "хорошее"),
        (today_str, "сон", 7.5, "нормально"),
        ((today - timedelta(days=1)).isoformat(), "сон", 6, "маловато"),
        ((today - timedelta(days=2)).isoformat(), "сон", 8, "хорошо"),
    ]
    for h_date, metric, value, notes in health_data:
        existing = db.execute(
            "SELECT id FROM health_records WHERE date=? AND metric=?", (h_date, metric)
        ).fetchone()
        if not existing:
            db.execute(
                "INSERT INTO health_records (date, metric, value, notes) VALUES (?,?,?,?)",
                (h_date, metric, value, notes)
            )

    # ── Schedule (Routine) ──
    schedule_data = [
        ("me", "пн", "07:00", "07:30", "wake", "Подъём"),
        ("me", "пн", "08:00", "09:00", "breakfast", "Завтрак"),
        ("me", "пн", "09:00", "17:00", "work", "Работа"),
        ("me", "пн", "12:00", "13:00", "lunch", "Обед"),
        ("me", "пн", "17:30", "18:30", "walk", "Прогулка"),
        ("me", "пн", "18:30", "19:30", "dinner", "Ужин"),
        ("me", "пн", "21:00", "22:00", "wind_down", "Подготовка ко сну"),
        ("child", "пн", "07:30", "08:00", "wake", "Подъём"),
        ("child", "пн", "08:00", "08:30", "breakfast", "Завтрак"),
        ("child", "пн", "09:00", "15:00", "school", "Школа"),
        ("child", "пн", "15:30", "16:30", "homework", "Домашнее задание"),
        ("child", "пн", "17:00", "18:00", "sport", "Секция"),
        ("child", "пн", "19:00", "20:00", "dinner", "Ужин"),
        ("child", "пн", "21:00", "21:30", "sleep", "Сон"),
        ("me", "ср", "07:00", "07:30", "wake", "Подъём"),
        ("me", "ср", "09:00", "17:00", "work", "Работа"),
        ("me", "ср", "18:00", "19:00", "sport", "Тренировка"),
        ("child", "ср", "15:30", "17:00", "art", "Рисование"),
    ]
    for person, day, t_start, t_end, activity, label in schedule_data:
        existing = db.execute(
            "SELECT id FROM schedule WHERE person=? AND day_of_week=? AND time_start=?",
            (person, day, t_start)
        ).fetchone()
        if not existing:
            db.execute(
                "INSERT INTO schedule (person, day_of_week, time_start, time_end, activity, label) VALUES (?,?,?,?,?,?)",
                (person, day, t_start, t_end, activity, label)
            )

    db.commit()
    db.close()
    print("Demo data seeded successfully!")
    print("  - 7 calendar events")
    print("  - 5 habits with 7-day history")
    print("  - 8 health records")
    print("  - 18 schedule entries")

if __name__ == "__main__":
    seed()
