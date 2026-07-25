import sqlite3
import json
import os
from typing import Any


DB_PATH = os.path.join(os.path.dirname(__file__), "..", "memory", "keeper.db")


def get_db() -> sqlite3.Connection:
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db() -> None:
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS dialog_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_input TEXT NOT NULL,
            response TEXT NOT NULL,
            module TEXT DEFAULT '',
            created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
        );

        CREATE TABLE IF NOT EXISTS recipes (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            description TEXT DEFAULT '',
            category TEXT DEFAULT '',
            cooking_time INTEGER DEFAULT 0,
            difficulty TEXT DEFAULT 'легко',
            servings INTEGER DEFAULT 1,
            ingredients TEXT DEFAULT '[]',
            instructions TEXT DEFAULT '[]',
            tags TEXT DEFAULT '[]',
            seasonality TEXT DEFAULT 'всесезонное',
            freezer_friendly INTEGER DEFAULT 0,
            is_healthy INTEGER DEFAULT 0,
            is_favorite INTEGER DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS meal_plans (
            id TEXT PRIMARY KEY,
            date_from TEXT NOT NULL,
            date_to TEXT NOT NULL,
            notes TEXT DEFAULT '',
            created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
        );

        CREATE TABLE IF NOT EXISTS meal_plan_entries (
            id TEXT PRIMARY KEY,
            plan_id TEXT NOT NULL,
            date TEXT NOT NULL,
            meal_type TEXT NOT NULL,
            recipe_id TEXT NOT NULL,
            servings INTEGER DEFAULT 1,
            FOREIGN KEY (plan_id) REFERENCES meal_plans(id),
            FOREIGN KEY (recipe_id) REFERENCES recipes(id)
        );

        CREATE TABLE IF NOT EXISTS shopping_lists (
            id TEXT PRIMARY KEY,
            created_at TEXT NOT NULL,
            notes TEXT DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS habits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT DEFAULT '',
            created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
        );

        CREATE TABLE IF NOT EXISTS habit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            habit_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            done INTEGER DEFAULT 1,
            UNIQUE(habit_id, date),
            FOREIGN KEY (habit_id) REFERENCES habits(id)
        );

        CREATE TABLE IF NOT EXISTS health_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            metric TEXT NOT NULL,
            value REAL DEFAULT 0,
            notes TEXT DEFAULT '',
            created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
        );

        CREATE TABLE IF NOT EXISTS schedule (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            person TEXT NOT NULL,
            day_of_week TEXT DEFAULT '',
            time_start TEXT NOT NULL,
            time_end TEXT NOT NULL,
            activity TEXT NOT NULL,
            label TEXT DEFAULT '',
            created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
        );

        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            date TEXT NOT NULL,
            time TEXT DEFAULT '',
            description TEXT DEFAULT '',
            category TEXT DEFAULT '',
            completed INTEGER DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
        );

        CREATE TABLE IF NOT EXISTS shopping_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            list_id TEXT NOT NULL,
            ingredient_name TEXT NOT NULL,
            quantity TEXT DEFAULT '',
            category TEXT DEFAULT '',
            checked INTEGER DEFAULT 0,
            FOREIGN KEY (list_id) REFERENCES shopping_lists(id)
        );

        CREATE TABLE IF NOT EXISTS custom_panels (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            icon TEXT DEFAULT '📌',
            module_key TEXT DEFAULT 'dashboard',
            created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
        );

        CREATE INDEX IF NOT EXISTS idx_dialog_log_created ON dialog_log(created_at);
        CREATE INDEX IF NOT EXISTS idx_recipes_category ON recipes(category);
        CREATE INDEX IF NOT EXISTS idx_habit_logs_habit_date ON habit_logs(habit_id, date);
        CREATE INDEX IF NOT EXISTS idx_health_records_metric ON health_records(metric, date);
        CREATE INDEX IF NOT EXISTS idx_schedule_person ON schedule(person, day_of_week);
        CREATE INDEX IF NOT EXISTS idx_events_date ON events(date);

        CREATE TABLE IF NOT EXISTS dashboard_layout (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            layout_json TEXT NOT NULL DEFAULT '[]',
            updated_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
        );

        CREATE TABLE IF NOT EXISTS skill_tip_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            skill_name TEXT NOT NULL,
            tip_title TEXT NOT NULL,
            applied INTEGER DEFAULT 0,
            rating INTEGER DEFAULT 0,
            notes TEXT DEFAULT '',
            created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
        );

        CREATE INDEX IF NOT EXISTS idx_skill_tip_logs_skill ON skill_tip_logs(skill_name, created_at);
    """)
    conn.commit()
    conn.close()


def save_dialog(user_input: str, response: str, module: str = "") -> None:
    conn = get_db()
    conn.execute(
        "INSERT INTO dialog_log (user_input, response, module) VALUES (?, ?, ?)",
        (user_input, response, module),
    )
    conn.commit()
    conn.close()


def get_recent_dialog(limit: int = 10) -> list[dict[str, Any]]:
    conn = get_db()
    rows = conn.execute(
        "SELECT user_input, response, module, created_at FROM dialog_log ORDER BY id DESC LIMIT ?",
        (limit,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def cleanup_old_dialogs(days: int = 30) -> int:
    conn = get_db()
    cur = conn.execute(
        "DELETE FROM dialog_log WHERE created_at < datetime('now', 'localtime', ?)",
        (f'-{days} days',),
    )
    deleted = cur.rowcount
    conn.commit()
    conn.close()
    return deleted


def save_recipe(recipe: dict[str, Any]) -> None:
    conn = get_db()
    conn.execute(
        """INSERT OR REPLACE INTO recipes
        (id, title, description, category, cooking_time, difficulty, servings,
         ingredients, instructions, tags, seasonality, freezer_friendly, is_healthy, is_favorite)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            recipe["id"],
            recipe["title"],
            recipe.get("description", ""),
            recipe.get("category", ""),
            recipe.get("cooking_time", 0),
            recipe.get("difficulty", "легко"),
            recipe.get("servings", 1),
            json.dumps(recipe.get("ingredients", []), ensure_ascii=False),
            json.dumps(recipe.get("instructions", []), ensure_ascii=False),
            json.dumps(recipe.get("tags", []), ensure_ascii=False),
            recipe.get("seasonality", "всесезонное"),
            1 if recipe.get("freezer_friendly") else 0,
            1 if recipe.get("is_healthy") else 0,
            1 if recipe.get("is_favorite") else 0,
        ),
    )
    conn.commit()
    conn.close()


def load_all_recipes() -> list[dict[str, Any]]:
    conn = get_db()
    rows = conn.execute("SELECT * FROM recipes").fetchall()
    conn.close()
    result = []
    for r in rows:
        d = dict(r)
        d["ingredients"] = json.loads(d.get("ingredients", "[]"))
        d["instructions"] = json.loads(d.get("instructions", "[]"))
        d["tags"] = json.loads(d.get("tags", "[]"))
        d["freezer_friendly"] = bool(d["freezer_friendly"])
        d["is_healthy"] = bool(d["is_healthy"])
        d["is_favorite"] = bool(d["is_favorite"])
        result.append(d)
    return result


def save_event(
    title: str,
    date: str,
    time: str = "",
    description: str = "",
    category: str = "",
) -> int:
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO events (title, date, time, description, category) VALUES (?, ?, ?, ?, ?)",
        (title, date, time, description, category),
    )
    event_id = cur.lastrowid
    conn.commit()
    conn.close()
    return event_id


def get_event(event_id: int) -> dict[str, Any] | None:
    conn = get_db()
    row = conn.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
    conn.close()
    if row is None:
        return None
    return dict(row)


def get_events_by_date(date: str) -> list[dict[str, Any]]:
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM events WHERE date = ? ORDER BY time",
        (date,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_events_by_date_range(date_from: str, date_to: str) -> list[dict[str, Any]]:
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM events WHERE date >= ? AND date <= ? ORDER BY date, time",
        (date_from, date_to),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def search_events(query: str) -> list[dict[str, Any]]:
    conn = get_db()
    like = f"%{query}%"
    rows = conn.execute(
        "SELECT * FROM events WHERE title LIKE ? OR description LIKE ? OR category LIKE ? ORDER BY date, time",
        (like, like, like),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def update_event(event_id: int, **fields) -> bool:
    allowed = {"title", "date", "time", "description", "category", "completed"}
    sets = []
    vals = []
    for k, v in fields.items():
        if k in allowed:
            sets.append(f"{k} = ?")
            vals.append(v)
    if not sets:
        return False
    vals.append(event_id)
    conn = get_db()
    cur = conn.execute(f"UPDATE events SET {', '.join(sets)} WHERE id = ?", vals)
    updated = cur.rowcount > 0
    conn.commit()
    conn.close()
    return updated


def delete_event(event_id: int) -> bool:
    conn = get_db()
    cur = conn.execute("DELETE FROM events WHERE id = ?", (event_id,))
    deleted = cur.rowcount > 0
    conn.commit()
    conn.close()
    return deleted


def get_upcoming_events(limit: int = 5) -> list[dict[str, Any]]:
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM events WHERE date >= date('now', 'localtime') ORDER BY date, time LIMIT ?",
        (limit,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_today_events_count() -> int:
    conn = get_db()
    row = conn.execute(
        "SELECT COUNT(*) as cnt FROM events WHERE date = date('now', 'localtime')",
    ).fetchone()
    conn.close()
    return row["cnt"] if row else 0


def save_habit(name: str, category: str = "") -> int:
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO habits (name, category) VALUES (?, ?)",
        (name, category),
    )
    hid = cur.lastrowid
    conn.commit()
    conn.close()
    return hid


def get_habits() -> list[dict[str, Any]]:
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM habits ORDER BY name"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def update_habit(habit_id: int, name: str, category: str = "") -> bool:
    conn = get_db()
    cur = conn.execute(
        "UPDATE habits SET name = ?, category = ? WHERE id = ?",
        (name, category, habit_id),
    )
    updated = cur.rowcount > 0
    conn.commit()
    conn.close()
    return updated


def delete_habit(habit_id: int) -> bool:
    conn = get_db()
    conn.execute("DELETE FROM habit_logs WHERE habit_id = ?", (habit_id,))
    cur = conn.execute("DELETE FROM habits WHERE id = ?", (habit_id,))
    deleted = cur.rowcount > 0
    conn.commit()
    conn.close()
    return deleted


def log_habit(habit_id: int, date: str) -> bool:
    conn = get_db()
    try:
        existing = conn.execute(
            "SELECT 1 FROM habit_logs WHERE habit_id = ? AND date = ?",
            (habit_id, date),
        ).fetchone()
        if existing:
            conn.execute(
                "DELETE FROM habit_logs WHERE habit_id = ? AND date = ?",
                (habit_id, date),
            )
        else:
            conn.execute(
                "INSERT INTO habit_logs (habit_id, date) VALUES (?, ?)",
                (habit_id, date),
            )
        conn.commit()
        conn.close()
        return True
    except Exception:
        conn.close()
        return False


def get_today_habits() -> list[dict[str, Any]]:
    conn = get_db()
    rows = conn.execute(
        """SELECT h.*, hl.done IS NOT NULL as done_today
        FROM habits h
        LEFT JOIN habit_logs hl ON h.id = hl.habit_id AND hl.date = date('now', 'localtime')
        ORDER BY h.name"""
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_habit_streak(habit_id: int) -> int:
    conn = get_db()
    from datetime import date, timedelta
    streak = 0
    d = date.today()
    while True:
        row = conn.execute(
            "SELECT 1 FROM habit_logs WHERE habit_id = ? AND date = ?",
            (habit_id, d.isoformat()),
        ).fetchone()
        if row is None:
            break
        streak += 1
        d -= timedelta(days=1)
    conn.close()
    return streak


def get_habit_count() -> int:
    conn = get_db()
    row = conn.execute("SELECT COUNT(*) as cnt FROM habits").fetchone()
    conn.close()
    return row["cnt"] if row else 0


def get_today_habits_completed() -> int:
    conn = get_db()
    row = conn.execute(
        "SELECT COUNT(*) as cnt FROM habit_logs WHERE date = date('now', 'localtime')"
    ).fetchone()
    conn.close()
    return row["cnt"] if row else 0


def save_health_record(date: str, metric: str, value: float = 0, notes: str = "") -> int:
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO health_records (date, metric, value, notes) VALUES (?, ?, ?, ?)",
        (date, metric, value, notes),
    )
    rid = cur.lastrowid
    conn.commit()
    conn.close()
    return rid


def get_health_records_by_date(date: str) -> list[dict[str, Any]]:
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM health_records WHERE date = ? ORDER BY metric",
        (date,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_health_records_by_range(date_from: str, date_to: str) -> list[dict[str, Any]]:
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM health_records WHERE date >= ? AND date <= ? ORDER BY date, metric",
        (date_from, date_to),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_latest_health_record(metric: str) -> dict[str, Any] | None:
    conn = get_db()
    row = conn.execute(
        "SELECT * FROM health_records WHERE metric = ? ORDER BY date DESC LIMIT 1",
        (metric,),
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def delete_health_record(record_id: int) -> bool:
    conn = get_db()
    cur = conn.execute("DELETE FROM health_records WHERE id = ?", (record_id,))
    deleted = cur.rowcount > 0
    conn.commit()
    conn.close()
    return deleted


def get_today_health_count() -> int:
    conn = get_db()
    row = conn.execute(
        "SELECT COUNT(*) as cnt FROM health_records WHERE date = date('now', 'localtime')",
    ).fetchone()
    conn.close()
    return row["cnt"] if row else 0


def save_schedule_entry(person: str, time_start: str, time_end: str, activity: str, day_of_week: str = "", label: str = "") -> int:
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO schedule (person, day_of_week, time_start, time_end, activity, label) VALUES (?, ?, ?, ?, ?, ?)",
        (person, day_of_week, time_start, time_end, activity, label),
    )
    eid = cur.lastrowid
    conn.commit()
    conn.close()
    return eid


def get_schedule(person: str = "") -> list[dict[str, Any]]:
    conn = get_db()
    if person:
        rows = conn.execute(
            "SELECT * FROM schedule WHERE person = ? ORDER BY day_of_week, time_start",
            (person,),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM schedule ORDER BY person, day_of_week, time_start"
        ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def update_schedule_entry(entry_id: int, **fields) -> bool:
    allowed = {"person", "day_of_week", "time_start", "time_end", "activity", "label"}
    sets = []
    vals = []
    for k, v in fields.items():
        if k in allowed:
            sets.append(f"{k} = ?")
            vals.append(v)
    if not sets:
        return False
    vals.append(entry_id)
    conn = get_db()
    cur = conn.execute(f"UPDATE schedule SET {', '.join(sets)} WHERE id = ?", vals)
    updated = cur.rowcount > 0
    conn.commit()
    conn.close()
    return updated


def delete_schedule_entry(entry_id: int) -> bool:
    conn = get_db()
    cur = conn.execute("DELETE FROM schedule WHERE id = ?", (entry_id,))
    deleted = cur.rowcount > 0
    conn.commit()
    conn.close()
    return deleted


def get_current_slot(person: str, day_of_week: str, current_time: str) -> dict[str, Any] | None:
    conn = get_db()
    row = conn.execute(
        """SELECT * FROM schedule
        WHERE person = ? AND (day_of_week = ? OR day_of_week = '')
        AND time_start <= ? AND time_end > ?
        ORDER BY day_of_week DESC LIMIT 1""",
        (person, day_of_week, current_time, current_time),
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def is_person_busy(person: str, day_of_week: str, current_time: str) -> bool:
    return get_current_slot(person, day_of_week, current_time) is not None


def get_routine_context() -> dict[str, Any]:
    from datetime import datetime
    now = datetime.now()
    day_names = ["пн", "вт", "ср", "чт", "пт", "сб", "вс"]
    dow = day_names[now.weekday()]
    cur_time = now.strftime("%H:%M")

    ctx: dict[str, Any] = {}
    for person in ("me", "child", "family"):
        slot = get_current_slot(person, dow, cur_time)
        if slot:
            ctx[person] = {
                "busy": True,
                "activity": slot["activity"],
                "label": slot["label"],
                "until": slot["time_end"],
            }
        else:
            ctx[person] = {"busy": False, "activity": "free", "label": "", "until": ""}
    ctx["day_of_week"] = dow
    ctx["time"] = cur_time
    return ctx


def search_recipes(query: str = "") -> list[dict[str, Any]]:
    conn = get_db()
    if query:
        like = f"%{query}%"
        rows = conn.execute(
            """SELECT * FROM recipes
            WHERE title LIKE ? OR description LIKE ? OR tags LIKE ?
            ORDER BY title""",
            (like, like, like),
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM recipes ORDER BY title").fetchall()
    conn.close()
    result = []
    for r in rows:
        d = dict(r)
        d["ingredients"] = json.loads(d.get("ingredients", "[]"))
        d["instructions"] = json.loads(d.get("instructions", "[]"))
        d["tags"] = json.loads(d.get("tags", "[]"))
        d["freezer_friendly"] = bool(d["freezer_friendly"])
        d["is_healthy"] = bool(d["is_healthy"])
        d["is_favorite"] = bool(d["is_favorite"])
        result.append(d)
    return result


# ── Custom Panels ──

def save_custom_panel(title: str, icon: str = "📌", module_key: str = "dashboard") -> int:
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO custom_panels (title, icon, module_key) VALUES (?, ?, ?)",
        (title, icon, module_key),
    )
    pid = cur.lastrowid
    conn.commit()
    conn.close()
    return pid


def get_custom_panels() -> list[dict]:
    conn = get_db()
    rows = conn.execute("SELECT * FROM custom_panels ORDER BY created_at").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def delete_custom_panel(panel_id: int) -> bool:
    conn = get_db()
    cur = conn.execute("DELETE FROM custom_panels WHERE id = ?", (panel_id,))
    deleted = cur.rowcount > 0
    conn.commit()
    conn.close()
    return deleted


def delete_recipe(recipe_id: str) -> bool:
    conn = get_db()
    cur = conn.execute("DELETE FROM recipes WHERE id = ?", (recipe_id,))
    deleted = cur.rowcount > 0
    conn.commit()
    conn.close()
    return deleted


# ── Dashboard Layout ──

def get_dashboard_layout() -> list[dict]:
    conn = get_db()
    row = conn.execute("SELECT layout_json FROM dashboard_layout WHERE id = 1").fetchone()
    conn.close()
    if not row:
        return []
    try:
        return json.loads(row["layout_json"])
    except (json.JSONDecodeError, TypeError):
        return []


def save_dashboard_layout(layout: list[dict]) -> None:
    conn = get_db()
    layout_json = json.dumps(layout, ensure_ascii=False)
    conn.execute(
        "INSERT OR REPLACE INTO dashboard_layout (id, layout_json, updated_at) VALUES (1, ?, datetime('now', 'localtime'))",
        (layout_json,),
    )
    conn.commit()
    conn.close()


# ── Skill Tip Tracker ──

def log_tip_applied(skill_name: str, tip_title: str, rating: int = 0, notes: str = "") -> int:
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO skill_tip_logs (skill_name, tip_title, applied, rating, notes) VALUES (?, ?, 1, ?, ?)",
        (skill_name, tip_title, rating, notes),
    )
    log_id = cur.lastrowid
    conn.commit()
    conn.close()
    return log_id


def get_tip_stats(skill_name: str = "") -> list[dict]:
    conn = get_db()
    if skill_name:
        rows = conn.execute(
            """SELECT skill_name, tip_title, COUNT(*) as times_applied, AVG(rating) as avg_rating
            FROM skill_tip_logs WHERE skill_name = ? AND applied = 1
            GROUP BY skill_name, tip_title ORDER BY times_applied DESC""",
            (skill_name,),
        ).fetchall()
    else:
        rows = conn.execute(
            """SELECT skill_name, tip_title, COUNT(*) as times_applied, AVG(rating) as avg_rating
            FROM skill_tip_logs WHERE applied = 1
            GROUP BY skill_name, tip_title ORDER BY times_applied DESC"""
        ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_recent_tips(limit: int = 10) -> list[dict]:
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM skill_tip_logs ORDER BY id DESC LIMIT ?",
        (limit,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]
