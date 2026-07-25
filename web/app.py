from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from core.brain import Brain
from core.image_generator import GENERATORS
from core.formatting import strip_ansi
from modules.checklist.storage import ChecklistStorage
from modules.dashboard.module import DashboardModule as DashModule
from core.logging import get_logger
import os

log = get_logger("web")

_brain: Brain | None = None
_dash_module: DashModule | None = None


def get_brain() -> Brain:
    global _brain
    if _brain is None:
        _brain = Brain()
    return _brain


def get_dash() -> DashModule:
    global _dash_module
    if _dash_module is None:
        _dash_module = DashModule()
    return _dash_module


app = FastAPI(title="KeeperHome", description="Хранитель дома — семейный ассистент")

from core.storage import init_db, cleanup_old_dialogs
from modules.kitchen.seed import seed_recipes
init_db()
seed_recipes()
try:
    cleanup_old_dialogs(30)
except Exception as e:
    log.warning("Failed to cleanup old dialogs: %s", e)

try:
    from scripts.seed_demo_data import seed as _seed_demo
    _seed_demo()
except Exception as e:
    log.warning("Failed to seed demo data: %s", e)

_static_dir = os.path.join(os.path.dirname(__file__), "static")
if os.path.isdir(_static_dir):
    app.mount("/static", StaticFiles(directory=_static_dir), name="static")

_generated_dir = os.path.join(os.path.dirname(__file__), "..", "docs", "generated")
os.makedirs(_generated_dir, exist_ok=True)
app.mount("/download", StaticFiles(directory=_generated_dir), name="download")


class ChatRequest(BaseModel):
    text: str
    current_module: str | None = None


class ChatResponse(BaseModel):
    response: str
    module: str


class ModuleResponse(BaseModel):
    name: str
    title: str
    icon: str
    response: str
    implemented: bool


DASHBOARD_MODULES = [
    {"key": "дом", "icon": "🏠", "title": "Дом", "implemented": True},
    {"key": "кухня", "icon": "🍽", "title": "Кухня", "implemented": True},
    {"key": "здоровье", "icon": "❤️", "title": "Здоровье", "implemented": True},
    {"key": "календарь", "icon": "📅", "title": "Календарь", "implemented": True},
    {"key": "привычки", "icon": "🌿", "title": "Привычки", "implemented": True},
    {"key": "расписание", "icon": "📋", "title": "Режим дня", "implemented": True},
    {"key": "ребёнок", "icon": "👶", "title": "Ребёнок", "implemented": True},
    {"key": "мама", "icon": "👩", "title": "Мама", "implemented": True},
]


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/dashboard")
def dashboard_cards():
    dash = get_dash()
    cards = dash.get_cards()
    # Add parent card that get_cards doesn't include
    for extra in DASHBOARD_MODULES:
        if extra["key"] == "мама" and not any(c["module_key"] == extra["key"] for c in cards):
            cards.append({
                "icon": extra["icon"],
                "title": extra["title"],
                "module_key": extra["key"],
                "status": "Для вас",
            })
    return {"modules": DASHBOARD_MODULES, "cards": cards}


@app.get("/api/pulse")
def pulse():
    from datetime import datetime
    h = datetime.now().hour
    if h < 6:
        period, emoji = "ночь", "🌙"
    elif h < 12:
        period, emoji = "утро", "☀️"
    elif h < 18:
        period, emoji = "день", "🌤"
    else:
        period, emoji = "вечер", "🌅"
    dash = get_dash()
    cards = dash.get_cards()
    total_items = 0
    for c in cards:
        try:
            total_items += int(c.get("status", "").split()[0])
        except (ValueError, IndexError):
            pass
    if total_items > 10:
        mood = "насыщенный"
    elif total_items > 3:
        mood = "спокойный"
    else:
        mood = "тихий"
    return {"emoji": emoji, "period": period, "mood": mood, "items": total_items}


@app.get("/api/module/{name}", response_model=ModuleResponse)
def module_view(name: str):
    brain = get_brain()
    module_data = None
    for m in DASHBOARD_MODULES:
        if m["key"] == name:
            module_data = m
            break
    if not module_data:
        raise HTTPException(status_code=404, detail="Module not found")

    if not module_data["implemented"]:
        placeholder = (
            f"━━ {module_data['icon']} {module_data['title']} ━━━━━━━━━━━━━━━\n"
            f"\n"
            f"  Модуль «{module_data['title']}»\n"
            f"  в разработке\n"
            f"\n"
            f"  Скоро здесь появится полезная информация.\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━"
        )
        return ModuleResponse(
            name=module_data["key"],
            title=module_data["title"],
            icon=module_data["icon"],
            response=placeholder,
            implemented=False,
        )

    response = brain.process(name)
    response = strip_ansi(response)
    _, routed_name = brain.router.route(name)
    return ModuleResponse(
        name=module_data["key"],
        title=module_data["title"],
        icon=module_data["icon"],
        response=response,
        implemented=True,
    )


_MODULE_TITLE_MAP = {
    "parent": "Мама",
    "child": "Ребёнок",
    "home": "Дом",
    "kitchen": "Кухня",
    "health": "Здоровье",
    "calendar": "Календарь",
    "habits": "Привычки",
    "routine": "Режим дня",
    "dashboard": "Хранитель",
    "documents": "Документы",
    "search": "Поиск",
    "checklist": "Чек-лист",
    "researcher": "Исследователь",
    "meal_planner": "План питания",
    "weekly_review": "Обзор недели",
}

@app.post("/api/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    brain = get_brain()
    response = brain.process(req.text, module_hint=req.current_module)
    _, router_name = brain.router.route(req.text)

    if req.current_module:
        display_name = _MODULE_TITLE_MAP.get(req.current_module, req.current_module)
    else:
        display_name = _MODULE_TITLE_MAP.get(router_name, router_name)

    return ChatResponse(response=strip_ansi(response), module=display_name)


# ── Checklist API ──

class ChecklistCreateRequest(BaseModel):
    title: str
    items: list[str] = []

class ChecklistItemToggleRequest(BaseModel):
    item_id: int

class ChecklistItemAddRequest(BaseModel):
    checklist_id: int
    text: str

_cl_storage = ChecklistStorage()

@app.get("/api/checklists")
def list_checklists():
    return {"checklists": _cl_storage.all()}

@app.get("/api/checklists/{cid}")
def get_checklist(cid: int):
    cl = _cl_storage.get(cid)
    if not cl:
        raise HTTPException(status_code=404, detail="Checklist not found")
    # Render HTML for the web UI
    html = _render_checklist_html(cl)
    return {"checklist": cl, "html": html}

@app.post("/api/checklists")
def create_checklist(req: ChecklistCreateRequest):
    cid, items = _cl_storage.create(req.title, req.items)
    return {"id": cid, "items": items}

@app.post("/api/checklists/toggle")
def toggle_item(req: ChecklistItemToggleRequest):
    new_state = _cl_storage.toggle(req.item_id)
    if new_state is False:
        raise HTTPException(status_code=404, detail="Item not found")
    return {"checked": new_state}

@app.post("/api/checklists/add-item")
def add_item(req: ChecklistItemAddRequest):
    item_id = _cl_storage.add_item(req.checklist_id, req.text)
    if not item_id:
        raise HTTPException(status_code=404, detail="Checklist not found")
    return {"id": item_id, "text": req.text}

@app.delete("/api/checklists/{cid}")
def delete_checklist(cid: int):
    ok = _cl_storage.delete(cid)
    if not ok:
        raise HTTPException(status_code=404, detail="Checklist not found")
    return {"ok": True}


# ── Calendar CRUD API ──

class EventCreateRequest(BaseModel):
    title: str
    date: str
    time: str = ""
    description: str = ""
    category: str = ""

class EventUpdateRequest(BaseModel):
    title: str | None = None
    date: str | None = None
    time: str | None = None
    description: str | None = None
    category: str | None = None

@app.get("/api/calendar/events")
def list_events():
    from datetime import date as _date
    today = _date.today().isoformat()
    from modules.calendar.storage import EventStorage
    st = EventStorage()
    today_events = [vars(e) for e in st.by_date(today)]
    upcoming = [vars(e) for e in st.upcoming(10)]
    seen = {e["id"] for e in today_events}
    combined = today_events + [e for e in upcoming if e["id"] not in seen]
    return {"events": combined}

@app.post("/api/calendar/events")
def create_event(req: EventCreateRequest):
    from modules.calendar.storage import EventStorage
    st = EventStorage()
    ev = st.add(req.title, req.date, req.time, req.description, req.category)
    return {"event": vars(ev)}

@app.put("/api/calendar/events/{eid}")
def update_event(eid: int, req: EventUpdateRequest):
    from modules.calendar.storage import EventStorage
    st = EventStorage()
    fields = {k: v for k, v in req.model_dump().items() if v is not None}
    ok = st.update(eid, **fields)
    if not ok:
        raise HTTPException(status_code=404, detail="Event not found")
    return {"ok": True}

@app.delete("/api/calendar/events/{eid}")
def delete_event(eid: int):
    from modules.calendar.storage import EventStorage
    st = EventStorage()
    ok = st.delete(eid)
    if not ok:
        raise HTTPException(status_code=404, detail="Event not found")
    return {"ok": True}


# ── Habits CRUD API ──

class HabitCreateRequest(BaseModel):
    name: str
    category: str = ""

class HabitUpdateRequest(BaseModel):
    name: str | None = None
    category: str | None = None

@app.get("/api/habits")
def list_habits():
    from modules.habits.storage import HabitStorage
    st = HabitStorage()
    habits = [vars(h) for h in st.today()]
    return {"habits": habits}

@app.post("/api/habits")
def create_habit(req: HabitCreateRequest):
    from modules.habits.storage import HabitStorage
    st = HabitStorage()
    hid = st.add(req.name, req.category)
    return {"id": hid}

@app.put("/api/habits/{hid}")
def update_habit(hid: int, req: HabitUpdateRequest):
    from modules.habits.storage import HabitStorage
    st = HabitStorage()
    name = req.name or ""
    category = req.category or ""
    ok = st.update(hid, name, category)
    if not ok:
        raise HTTPException(status_code=404, detail="Habit not found")
    return {"ok": True}

@app.delete("/api/habits/{hid}")
def delete_habit(hid: int):
    from modules.habits.storage import HabitStorage
    st = HabitStorage()
    ok = st.delete(hid)
    if not ok:
        raise HTTPException(status_code=404, detail="Habit not found")
    return {"ok": True}

@app.post("/api/habits/{hid}/log")
def log_habit(hid: int):
    from datetime import date as _date
    from modules.habits.storage import HabitStorage
    st = HabitStorage()
    ok = st.log(hid, _date.today().isoformat())
    return {"ok": ok}


# ── Health CRUD API ──

class HealthCreateRequest(BaseModel):
    metric: str
    value: float = 0
    notes: str = ""

@app.get("/api/health/records")
def list_health_records():
    from datetime import date as _date
    from modules.health.storage import HealthStorage
    st = HealthStorage()
    records = [vars(r) for r in st.by_date(_date.today().isoformat())]
    return {"records": records}

@app.post("/api/health/records")
def create_health_record(req: HealthCreateRequest):
    from datetime import date as _date
    from modules.health.storage import HealthStorage
    st = HealthStorage()
    rid = st.add(_date.today().isoformat(), req.metric, req.value, req.notes)
    return {"id": rid}

@app.delete("/api/health/records/{rid}")
def delete_health_record(rid: int):
    from modules.health.storage import HealthStorage
    st = HealthStorage()
    ok = st.delete(rid)
    if not ok:
        raise HTTPException(status_code=404, detail="Record not found")
    return {"ok": True}


# ── Routine CRUD API ──

class RoutineCreateRequest(BaseModel):
    person: str
    time_start: str
    time_end: str = ""
    activity: str
    day_of_week: str = ""
    label: str = ""

class RoutineUpdateRequest(BaseModel):
    person: str | None = None
    time_start: str | None = None
    time_end: str | None = None
    activity: str | None = None
    day_of_week: str | None = None
    label: str | None = None

@app.get("/api/routine/entries")
def list_routine_entries():
    from modules.routine.storage import RoutineStorage
    st = RoutineStorage()
    entries = [vars(e) for e in st.all()]
    return {"entries": entries}

@app.post("/api/routine/entries")
def create_routine_entry(req: RoutineCreateRequest):
    from modules.routine.storage import RoutineStorage
    st = RoutineStorage()
    eid = st.add(req.person, req.time_start, req.time_end, req.activity, req.day_of_week, req.label)
    return {"id": eid}

@app.put("/api/routine/entries/{eid}")
def update_routine_entry(eid: int, req: RoutineUpdateRequest):
    from modules.routine.storage import RoutineStorage
    st = RoutineStorage()
    fields = {k: v for k, v in req.model_dump().items() if v is not None}
    ok = st.update(eid, **fields)
    if not ok:
        raise HTTPException(status_code=404, detail="Entry not found")
    return {"ok": True}

@app.delete("/api/routine/entries/{eid}")
def delete_routine_entry(eid: int):
    from modules.routine.storage import RoutineStorage
    st = RoutineStorage()
    ok = st.delete(eid)
    if not ok:
        raise HTTPException(status_code=404, detail="Entry not found")
    return {"ok": True}


# ── Kitchen Recipes API ──

class RecipeCreateRequest(BaseModel):
    title: str
    description: str = ""
    category: str = ""
    cooking_time: int = 0
    difficulty: str = "легко"
    servings: int = 1
    tags: list[str] = []

@app.get("/api/kitchen/recipes")
def list_recipes():
    from modules.kitchen.storage import RecipeStorage
    st = RecipeStorage()
    recipes = []
    for r in st.all():
        recipes.append({
            "id": r.id, "title": r.title, "category": r.category,
            "cooking_time": r.cooking_time, "difficulty": r.difficulty.value,
            "servings": r.servings, "is_favorite": r.is_favorite,
        })
    return {"recipes": recipes}

@app.post("/api/kitchen/recipes")
def create_recipe(req: RecipeCreateRequest):
    import uuid
    from modules.kitchen.models import Recipe, Difficulty
    from modules.kitchen.storage import RecipeStorage
    st = RecipeStorage()
    diff_map = {"легко": Difficulty.EASY, "средне": Difficulty.MEDIUM, "сложно": Difficulty.HARD}
    recipe = Recipe(
        id=f"recipe_{uuid.uuid4().hex[:8]}",
        title=req.title, description=req.description,
        category=req.category, cooking_time=req.cooking_time,
        difficulty=diff_map.get(req.difficulty, Difficulty.EASY),
        servings=req.servings, tags=req.tags,
    )
    st.add(recipe)
    return {"id": recipe.id}

class RecipeUpdateRequest(BaseModel):
    title: str | None = None
    description: str | None = None
    category: str | None = None
    cooking_time: float | None = None
    difficulty: str | None = None
    servings: int | None = None

@app.put("/api/kitchen/recipes/{rid}")
def update_recipe(rid: str, req: RecipeUpdateRequest):
    from modules.kitchen.models import Difficulty
    from modules.kitchen.storage import RecipeStorage
    st = RecipeStorage()
    recipe = st.get(rid)
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    diff_map = {"легко": Difficulty.EASY, "средне": Difficulty.MEDIUM, "сложно": Difficulty.HARD}
    if req.title is not None: recipe.title = req.title
    if req.description is not None: recipe.description = req.description
    if req.category is not None: recipe.category = req.category
    if req.cooking_time is not None: recipe.cooking_time = int(req.cooking_time)
    if req.difficulty is not None and req.difficulty != "": recipe.difficulty = diff_map.get(req.difficulty, recipe.difficulty)
    if req.servings is not None: recipe.servings = req.servings
    st.update(recipe)
    return {"ok": True}

@app.delete("/api/kitchen/recipes/{rid}")
def delete_recipe(rid: str):
    from modules.kitchen.storage import RecipeStorage
    st = RecipeStorage()
    ok = st.remove(rid)
    if not ok:
        raise HTTPException(status_code=404, detail="Recipe not found")
    return {"ok": True}


def _render_checklist_html(cl: dict) -> str:
    checked = sum(1 for it in cl["items"] if it["checked"])
    total = len(cl["items"])
    items_html = "".join(
        f'<label class="cl-item"><input type="checkbox" {"checked" if it["checked"] else ""} '
        f'onchange="toggleChecklistItem({it["id"]}, this)" '
        f'data-id="{it["id"]}"><span>{_escape(it["text"])}</span></label>'
        for it in cl["items"]
    )
    return (
        f'<div class="checklist">'
        f'<div class="cl-header">{_escape(cl["title"])} <span class="cl-count">{checked}/{total}</span></div>'
        f'{items_html}'
        f'</div>'
    )


def _escape(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


# ── Image Generation API ──

class ImageRequest(BaseModel):
    type: str  # schedule, habits, meal_plan, chores
    data: dict = {}


@app.get("/api/weather")
def weather():
    import urllib.request
    import re as _re
    try:
        url = "https://wttr.in/?format=%C+%t+%w&lang=ru"
        req = urllib.request.Request(url, headers={"User-Agent": "curl/8.0"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            raw = resp.read().decode("utf-8", errors="replace").strip()
        # Normalise whitespace and clean special chars
        clean = " ".join(raw.split())
        # Remove ANSI escape codes and control chars
        clean = _re.sub(r"\x1b\[[0-9;]*[a-zA-Z]", "", clean)
        clean = _re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", clean)
        if not clean or clean == "—":
            return {"weather": "—"}
        return {"weather": clean.strip()}
    except Exception:
        return {"weather": "—"}

# ── Custom Panels API ──

class CustomPanelCreateRequest(BaseModel):
    title: str
    icon: str = "📌"


class DashboardLayoutRequest(BaseModel):
    layout: list[dict]

@app.get("/api/custom-panels")
def list_custom_panels():
    from core.storage import get_custom_panels
    return {"panels": get_custom_panels()}

@app.post("/api/custom-panels")
def create_custom_panel(req: CustomPanelCreateRequest):
    from core.storage import save_custom_panel
    pid = save_custom_panel(req.title, req.icon)
    return {"id": pid}

@app.delete("/api/custom-panels/{pid}")
def delete_custom_panel(pid: int):
    from core.storage import delete_custom_panel
    ok = delete_custom_panel(pid)
    if not ok:
        raise HTTPException(status_code=404, detail="Panel not found")
    return {"ok": True}


@app.get("/api/dashboard/layout")
def get_dashboard_layout():
    from core.storage import get_dashboard_layout as _get_layout
    return {"layout": _get_layout()}


@app.put("/api/dashboard/layout")
def save_dashboard_layout(req: DashboardLayoutRequest):
    from core.storage import save_dashboard_layout as _save_layout
    _save_layout(req.layout)
    return {"ok": True}


@app.post("/api/generate-image")
def generate_image(req: ImageRequest):
    generator = GENERATORS.get(req.type)
    if not generator:
        raise HTTPException(status_code=400, detail=f"Unknown image type: {req.type}")
    try:
        if req.type == "schedule":
            path = generator(req.data.get("days"), req.data.get("time_slots"))
        elif req.type == "habits":
            path = generator(
                req.data.get("habits", []),
                req.data.get("month"),
                req.data.get("year"),
            )
        elif req.type == "meal_plan":
            path = generator(req.data.get("meals"))
        elif req.type == "chores":
            path = generator(req.data.get("members"), req.data.get("chores"))
        else:
            path = generator()
        fname = os.path.basename(path)
        return {"path": path, "url": f"/download/{fname}", "filename": fname}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


_START_TIME = __import__('datetime').datetime.now().isoformat()
_TEMPLATES_DIR = __import__('pathlib').Path(__file__).parent / 'templates'


def _read_template(name):
    return (_TEMPLATES_DIR / name).read_text(encoding='utf-8')


@app.get("/", response_class=HTMLResponse)
def index():
    return Response(_read_template('index.html'), headers={
        "Cache-Control": "no-store, max-age=0",
        "Pragma": "no-cache",
        "Expires": "0",
        "ETag": _START_TIME,
    })


@app.get("/design", response_class=HTMLResponse)
def design_page():
    return Response(_read_template('design.html'), headers={
        "Cache-Control": "no-store, max-age=0",
        "Pragma": "no-cache",
        "Expires": "0",
        "ETag": _START_TIME,
    })




