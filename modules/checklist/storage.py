import sqlite3
import os
from datetime import datetime

_DB_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "memory")
_DB_PATH = os.path.join(_DB_DIR, "keeper.db")


def _conn():
    os.makedirs(_DB_DIR, exist_ok=True)
    c = sqlite3.connect(_DB_PATH)
    c.row_factory = sqlite3.Row
    c.execute("""CREATE TABLE IF NOT EXISTS checklists (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        created_at TEXT NOT NULL
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS checklist_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        checklist_id INTEGER NOT NULL,
        text TEXT NOT NULL,
        checked INTEGER NOT NULL DEFAULT 0,
        position INTEGER NOT NULL DEFAULT 0,
        FOREIGN KEY (checklist_id) REFERENCES checklists(id) ON DELETE CASCADE
    )""")
    return c


class ChecklistStorage:
    def create(self, title: str, items: list[str]) -> tuple[int, list[dict]]:
        c = _conn()
        cur = c.execute(
            "INSERT INTO checklists (title, created_at) VALUES (?, ?)",
            (title, datetime.now().isoformat()),
        )
        cid = cur.lastrowid
        rows = []
        for i, item in enumerate(items):
            c.execute(
                "INSERT INTO checklist_items (checklist_id, text, checked, position) VALUES (?, ?, 0, ?)",
                (cid, item, i),
            )
            rows.append({"id": cur.lastrowid, "text": item, "checked": False, "position": i})
        c.commit()
        return cid, rows

    def all(self) -> list[dict]:
        c = _conn()
        rows = c.execute(
            "SELECT id, title, created_at FROM checklists ORDER BY created_at DESC"
        ).fetchall()
        return [dict(r) for r in rows]

    def get(self, cid: int) -> dict | None:
        c = _conn()
        row = c.execute("SELECT id, title, created_at FROM checklists WHERE id=?", (cid,)).fetchone()
        if not row:
            return None
        cl = dict(row)
        items = c.execute(
            "SELECT id, text, checked, position FROM checklist_items WHERE checklist_id=? ORDER BY position",
            (cid,),
        ).fetchall()
        cl["items"] = [dict(it) for it in items]
        return cl

    def toggle(self, item_id: int) -> bool:
        c = _conn()
        row = c.execute("SELECT checked FROM checklist_items WHERE id=?", (item_id,)).fetchone()
        if not row:
            return False
        new_val = 0 if row["checked"] else 1
        c.execute("UPDATE checklist_items SET checked=? WHERE id=?", (new_val, item_id))
        c.commit()
        return bool(new_val)

    def update_item(self, item_id: int, text: str) -> bool:
        c = _conn()
        c.execute("UPDATE checklist_items SET text=? WHERE id=?", (text, item_id))
        c.commit()
        return c.total_changes > 0

    def delete(self, cid: int) -> bool:
        c = _conn()
        c.execute("DELETE FROM checklist_items WHERE checklist_id=?", (cid,))
        c.execute("DELETE FROM checklists WHERE id=?", (cid,))
        c.commit()
        return c.total_changes > 0

    def add_item(self, cid: int, text: str) -> int | None:
        c = _conn()
        maxpos = c.execute(
            "SELECT COALESCE(MAX(position), -1) FROM checklist_items WHERE checklist_id=?",
            (cid,),
        ).fetchone()[0]
        cur = c.execute(
            "INSERT INTO checklist_items (checklist_id, text, checked, position) VALUES (?, ?, 0, ?)",
            (cid, text, maxpos + 1),
        )
        c.commit()
        return cur.lastrowid
