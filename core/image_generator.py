import os
from datetime import datetime, date
from calendar import monthrange

_GENERATED_DIR = os.path.join(os.path.dirname(__file__), "..", "docs", "generated")


def _ensure_dir():
    os.makedirs(_GENERATED_DIR, exist_ok=True)


def _filename(prefix: str) -> str:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    return os.path.join(_GENERATED_DIR, f"{prefix}_{ts}.svg")


def _save_svg(svg: str, prefix: str) -> str:
    _ensure_dir()
    path = _filename(prefix)
    with open(path, "w", encoding="utf-8") as f:
        f.write(svg)
    return path


def _svg_wrap(body: str, w: int, h: int, title: str = "") -> str:
    return f"""<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">
  <rect width="100%" height="100%" fill="#0F0B1A"/>
  <style>
    text {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; }}
    .title {{ fill: #A78BFA; font-size: 15px; font-weight: 700; }}
    .header {{ fill: #9895B0; font-size: 12px; font-weight: 600; }}
    .label {{ fill: #F1F0FF; font-size: 12px; }}
    .cell {{ fill: #1A1530; rx: 5; }}
    .today {{ fill: #2A2545; rx: 3; }}
    .today-num {{ fill: #7C5CFC; font-size: 10px; font-weight: 700; }}
    .day-num {{ fill: #666380; font-size: 10px; }}
    .grid-line {{ stroke: #1A1530; stroke-width: 1; }}
    .event {{ fill: #2A2545; rx: 4; }}
    .event-text {{ fill: #F1F0FF; font-size: 11px; }}
    .time {{ fill: #666380; font-size: 11px; }}
  </style>
  <text x="12" y="22" class="title">{title}</text>
  {body}
</svg>"""


def generate_weekly_schedule(
    days: list[str] | None = None,
    time_slots: list[dict] | None = None,
) -> str:
    days = days or ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
    time_slots = time_slots or []
    cell_w = 130
    cell_h = 38
    label_w = 55
    header_h = 40
    pad = 12
    hours = list(range(6, 22))
    rows = len(hours)

    w = pad + label_w + len(days) * cell_w + pad
    h = pad + header_h + rows * cell_h + pad

    parts = []
    hdr = "".join(
        f'<text x="{pad + label_w + i*cell_w + cell_w//2}" y="{pad + header_h - 12}" class="header" text-anchor="middle">{d}</text>'
        for i, d in enumerate(days)
    )
    parts.append(hdr)

    for ri, hour in enumerate(hours):
        y = pad + header_h + ri * cell_h
        parts.append(
            f'<text x="{pad}" y="{y + cell_h//2 + 4}" class="time">{hour:02d}:00</text>'
        )
        for di in range(len(days)):
            x = label_w + di * cell_w + pad
            ev = [
                s for s in time_slots
                if s.get("day") == days[di]
                and s.get("time", "").startswith(f"{hour:02d}")
            ]
            if ev:
                parts.append(
                    f'<rect x="{x+3}" y="{y+3}" width="{cell_w-6}" height="{cell_h-6}" class="event"/>'
                )
                parts.append(
                    f'<text x="{x+8}" y="{y + cell_h//2 + 4}" class="event-text">{ev[0].get("title", "")[:14]}</text>'
                )
            else:
                parts.append(
                    f'<rect x="{x+3}" y="{y+3}" width="{cell_w-6}" height="{cell_h-6}" class="cell"/>'
                )

    return _save_svg(
        _svg_wrap("\n".join(parts), w, h, "Расписание на неделю"),
        "schedule",
    )


def generate_habit_tracker(
    habits: list[str],
    month: int | None = None,
    year: int | None = None,
) -> str:
    today = date.today()
    month = month or today.month
    year = year or today.year
    days_in_month = monthrange(year, month)[1]
    start_weekday = monthrange(year, month)[0]

    months_ru = [
        "", "янв", "фев", "мар", "апр", "май", "июн",
        "июл", "авг", "сен", "окт", "ноя", "дек",
    ]

    cell = 28
    pad = 12
    label_w = 130
    header_h = 38
    cols = 7
    w = pad + label_w + cols * cell + pad
    h = pad + header_h + len(habits) * cell + pad

    parts = []
    for i, dn in enumerate(["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]):
        x = pad + label_w + i * cell + cell // 2
        parts.append(
            f'<text x="{x}" y="{pad + header_h - 10}" class="header" text-anchor="middle">{dn}</text>'
        )

    for hi, habit in enumerate(habits):
        y = pad + header_h + hi * cell
        parts.append(f'<text x="{pad}" y="{y + cell//2 + 4}" class="label">{habit[:20]}</text>')
        for day_num in range(1, days_in_month + 1):
            col = (start_weekday + day_num - 1) % 7
            x = label_w + col * cell + pad
            is_today = (
                day_num == today.day
                and month == today.month
                and year == today.year
            )
            if is_today:
                parts.append(
                    f'<rect x="{x+2}" y="{y+2}" width="{cell-4}" height="{cell-4}" class="today"/>'
                )
                parts.append(
                    f'<text x="{x + cell//2}" y="{y + cell//2 + 4}" class="today-num" text-anchor="middle">{day_num}</text>'
                )
            else:
                parts.append(
                    f'<text x="{x + cell//2}" y="{y + cell//2 + 4}" class="day-num" text-anchor="middle">{day_num}</text>'
                )

    return _save_svg(
        _svg_wrap("\n".join(parts), w, h, f"Трекер привычек — {months_ru[month]} {year}"),
        "habits",
    )


def generate_meal_plan(
    meals: list[dict] | None = None,
) -> str:
    day_names = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
    meal_labels = ["Завтрак", "Обед", "Ужин", "Перекус"]
    meal_keys = ["breakfast", "lunch", "dinner", "snack"]
    meals = meals or [
        {k: "" for k in meal_keys}
        for _ in range(7)
    ]

    col_w = 120
    row_h = 34
    label_w = 80
    header_h = 36
    pad = 12
    w = pad + label_w + 7 * col_w + pad
    h = pad + header_h + len(meal_labels) * row_h + pad

    parts = []
    for i, dn in enumerate(day_names):
        x = pad + label_w + i * col_w + col_w // 2
        parts.append(
            f'<text x="{x}" y="{pad + header_h - 10}" class="header" text-anchor="middle">{dn}</text>'
        )

    for ri, ml in enumerate(meal_labels):
        y = pad + header_h + ri * row_h
        parts.append(f'<text x="{pad}" y="{y + row_h//2 + 4}" class="label" font-weight="600">{ml}</text>')
        for di in range(7):
            x = label_w + di * col_w + pad
            parts.append(
                f'<rect x="{x+2}" y="{y+2}" width="{col_w-4}" height="{row_h-4}" class="cell"/>'
            )
            val = (meals[di] or {}).get(meal_keys[ri], "")[:18]
            if val:
                parts.append(
                    f'<text x="{x+8}" y="{y + row_h//2 + 4}" class="label">{val}</text>'
                )

    return _save_svg(
        _svg_wrap("\n".join(parts), w, h, "Меню на неделю"),
        "meal_plan",
    )


def generate_chore_chart(
    family_members: list[str] | None = None,
    chores: list[str] | None = None,
) -> str:
    members = family_members or ["Мама", "Папа", "Ребёнок"]
    chores = chores or [
        "Уборка", "Готовка", "Посудомойка",
        "Стирка", "Магазин", "Вынос мусора",
    ]

    row_h = 34
    col_w = 110
    label_w = 125
    header_h = 36
    pad = 12
    w = pad + label_w + len(members) * col_w + pad
    h = pad + header_h + len(chores) * row_h + pad

    parts = []
    for i, m in enumerate(members):
        x = pad + label_w + i * col_w + col_w // 2
        parts.append(
            f'<text x="{x}" y="{pad + header_h - 10}" class="header" text-anchor="middle">{m}</text>'
        )

    for ri, chore in enumerate(chores):
        y = pad + header_h + ri * row_h
        parts.append(
            f'<text x="{pad}" y="{y + row_h//2 + 4}" class="label">{chore}</text>'
        )
        for mi in range(len(members)):
            x = label_w + mi * col_w + pad
            parts.append(
                f'<rect x="{x+2}" y="{y+2}" width="{col_w-4}" height="{row_h-4}" class="cell"/>'
            )

    return _save_svg(
        _svg_wrap("\n".join(parts), w, h, "Обязанности"),
        "chores",
    )


GENERATORS = {
    "schedule": generate_weekly_schedule,
    "habits": generate_habit_tracker,
    "meal_plan": generate_meal_plan,
    "chores": generate_chore_chart,
}
