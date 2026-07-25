from __future__ import annotations
import os
import datetime
from dataclasses import dataclass, field
from typing import Callable


GENERATED_DIR = os.path.join(os.path.dirname(__file__), "..", "docs", "generated")
GENERATED_DIR = os.path.normpath(GENERATED_DIR)


# ── Styles ──────────────────────────────────────────────────────────────────

_DOC_STYLES = {
    "title": {"size": 18, "bold": True, "color": "1a1a2e", "space_after": 6},
    "heading1": {"size": 14, "bold": True, "color": "16213e", "space_before": 12, "space_after": 4},
    "heading2": {"size": 12, "bold": True, "color": "0f3460", "space_before": 8, "space_after": 3},
    "body": {"size": 11, "color": "333333", "space_after": 4},
    "bullet": {"size": 11, "color": "333333", "space_after": 2},
    "checkbox": {"size": 11, "color": "333333", "space_after": 2},
    "muted": {"size": 9, "color": "888888", "space_after": 2},
    "footer": {"size": 8, "color": "aaaaaa", "space_after": 0},
}

_XLSX_HEADER = {
    "font": {"bold": True, "color": "FFFFFF", "size": 11},
    "fill": {"fgColor": "1a1a2e"},
    "alignment": {"horizontal": "center", "vertical": "center", "wrap_text": True},
    "border": {"style": "thin"},
}

_XLSX_CELL = {
    "font": {"size": 10},
    "alignment": {"vertical": "center", "wrap_text": True},
    "border": {"style": "thin"},
}


# ── Data models ─────────────────────────────────────────────────────────────


@dataclass
class DocumentSection:
    title: str = ""
    items: list[str] = field(default_factory=list)
    kind: str = "bullet"  # bullet | checkbox | numbered | table
    headers: list[str] | None = None
    rows: list[list[str]] | None = None


@dataclass
class DocumentData:
    title: str
    subtitle: str = ""
    sections: list[DocumentSection] = field(default_factory=list)
    footer: str = ""

    # Excel-specific
    sheet_name: str = "Sheet1"
    column_widths: list[int] | None = None


# ── Word Renderer ───────────────────────────────────────────────────────────


class WordRenderer:
    def render(self, data: DocumentData, path: str) -> str:
        from docx import Document
        from docx.shared import Pt, RGBColor
        from docx.enum.text import WD_ALIGN_PARAGRAPH

        doc = Document()

        _set_default_font(doc)
        _set_docx_margins(doc)

        # Title
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(data.title)
        run.bold = True
        run.font.size = Pt(18)
        run.font.color.rgb = RGBColor(0x1a, 0x1a, 0x2e)
        run.font.name = "Calibri"

        if data.subtitle:
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run(data.subtitle)
            run.font.size = Pt(11)
            run.font.color.rgb = RGBColor(0x66, 0x66, 0x66)
            run.font.name = "Calibri"

        # Separator
        _add_separator(doc)

        for section in data.sections:
            if section.title:
                h = doc.add_heading(section.title, level=1)
                for run in h.runs:
                    run.font.color.rgb = RGBColor(0x16, 0x21, 0x3e)
                    run.font.name = "Calibri"

            if section.kind == "table" and section.headers and section.rows:
                _add_table(doc, section.headers, section.rows)

            elif section.kind == "checkbox":
                for item in section.items:
                    _add_checkbox_paragraph(doc, item)

            elif section.kind == "numbered":
                for i, item in enumerate(section.items, 1):
                    p = doc.add_paragraph(style="List Number")
                    run = p.add_run(f" {item}")
                    run.font.size = Pt(11)
                    run.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
                    run.font.name = "Calibri"

            else:
                for item in section.items:
                    p = doc.add_paragraph(style="List Bullet")
                    run = p.add_run(f" {item}")
                    run.font.size = Pt(11)
                    run.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
                    run.font.name = "Calibri"

        if data.footer:
            _add_separator(doc)
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run(data.footer)
            run.font.size = Pt(8)
            run.font.color.rgb = RGBColor(0xAA, 0xAA, 0xAA)
            run.font.name = "Calibri"

        doc.save(path)
        return path


def _set_default_font(doc):
    from docx.shared import Pt
    style = doc.styles["Normal"]
    font = style.font
    font.name = "Calibri"
    font.size = Pt(11)


def _set_docx_margins(doc):
    from docx.shared import Inches
    for section in doc.sections:
        section.top_margin = Inches(0.8)
        section.bottom_margin = Inches(0.8)
        section.left_margin = Inches(0.9)
        section.right_margin = Inches(0.9)


def _add_separator(doc):
    from docx.shared import Pt, RGBColor
    p = doc.add_paragraph()
    p.space_before = Pt(4)
    p.space_after = Pt(4)
    run = p.add_run("─" * 60)
    run.font.size = Pt(6)
    run.font.color.rgb = RGBColor(0xCC, 0xCC, 0xCC)


def _add_checkbox_paragraph(doc, text: str):
    from docx.shared import Pt, Inches, RGBColor
    p = doc.add_paragraph()
    p.space_after = Pt(2)
    run = p.add_run("☐  ")
    run.font.size = Pt(11)
    run.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
    run = p.add_run(text)
    run.font.size = Pt(11)
    run.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
    run.font.name = "Calibri"
    p.paragraph_format.left_indent = Inches(0.3)


def _add_table(doc, headers: list[str], rows: list[list[str]]):
    from docx.shared import Pt, RGBColor
    from docx.enum.table import WD_TABLE_ALIGNMENT

    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"

    # Header row
    for i, h in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = ""
        p = cell.paragraphs[0]
        run = p.add_run(h)
        run.bold = True
        run.font.size = Pt(10)
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        run.font.name = "Calibri"
        _shade_cell(cell, "1a1a2e")

    # Data rows
    for ri, row in enumerate(rows):
        for ci, val in enumerate(row):
            cell = table.rows[ri + 1].cells[ci]
            cell.text = ""
            p = cell.paragraphs[0]
            run = p.add_run(str(val))
            run.font.size = Pt(10)
            run.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
            run.font.name = "Calibri"
            bg = "f5f5f5" if ri % 2 == 0 else "ffffff"
            _shade_cell(cell, bg)

    doc.add_paragraph()


def _shade_cell(cell, color: str):
    from docx.oxml import parse_xml
    ns = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
    shading = parse_xml(f'<w:shd w:fill="{color}" w:val="clear" {ns}/>')
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    tcPr.append(shading)
    tcPr.append(shading)


# ── Helpers ──────────────────────────────────────────────────────────────────


def _col_name(n: int) -> str:
    result = ""
    while n > 0:
        n, r = divmod(n - 1, 26)
        result = chr(65 + r) + result
    return result


# ── Excel Renderer ──────────────────────────────────────────────────────────


class ExcelRenderer:
    def render(self, data: DocumentData, path: str) -> str:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = data.sheet_name[:31]

        # Title
        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=8)
        c = ws.cell(row=1, column=1, value=data.title)
        c.font = Font(size=14, bold=True, color="1a1a2e")
        c.alignment = Alignment(horizontal="center")

        row = 2
        if data.subtitle:
            ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=8)
            c = ws.cell(row=2, column=1, value=data.subtitle)
            c.font = Font(size=10, color="666666")
            c.alignment = Alignment(horizontal="center")
            row = 3

        row += 1
        thin = Side(style="thin", color="cccccc")
        border = Border(left=thin, right=thin, top=thin, bottom=thin)
        header_fill = PatternFill(start_color="1a1a2e", end_color="1a1a2e", fill_type="solid")
        header_font = Font(bold=True, color="FFFFFF", size=11)
        alt_fill = PatternFill(start_color="f5f5f5", end_color="f5f5f5", fill_type="solid")

        for section in data.sections:
            if section.title:
                ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=8)
                c = ws.cell(row=row, column=1, value=section.title)
                c.font = Font(size=12, bold=True, color="0f3460")
                row += 1

            if section.kind == "table" and section.headers:
                for ci, h in enumerate(section.headers, 1):
                    c = ws.cell(row=row, column=ci, value=h)
                    c.font = header_font
                    c.fill = header_fill
                    c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
                    c.border = border
                row += 1

                for ri, srow in enumerate(section.rows or []):
                    for ci, val in enumerate(srow, 1):
                        c = ws.cell(row=row, column=ci, value=val)
                        c.font = Font(size=10)
                        c.alignment = Alignment(vertical="center", wrap_text=True)
                        c.border = border
                        if ri % 2 == 1:
                            c.fill = alt_fill
                    row += 1
                row += 1

            elif section.kind in ("bullet", "checkbox"):
                prefix = "☐ " if section.kind == "checkbox" else "• "
                for item in section.items:
                    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=8)
                    c = ws.cell(row=row, column=1, value=prefix + item)
                    c.font = Font(size=10)
                    row += 1
                row += 1

            elif section.kind == "numbered":
                for i, item in enumerate(section.items, 1):
                    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=8)
                    c = ws.cell(row=row, column=1, value=f"{i}. {item}")
                    c.font = Font(size=10)
                    row += 1
                row += 1

            elif section.kind == "grid":
                if section.headers:
                    for ci, h in enumerate(section.headers, 1):
                        c = ws.cell(row=row, column=ci, value=h)
                        c.font = header_font
                        c.fill = header_fill
                        c.alignment = Alignment(horizontal="center", wrap_text=True)
                        c.border = border
                    row += 1
                for ri, srow in enumerate(section.rows or []):
                    for ci, val in enumerate(srow, 1):
                        c = ws.cell(row=row, column=ci, value=val)
                        c.font = Font(size=10)
                        c.alignment = Alignment(wrap_text=True)
                        c.border = border
                        if ri % 2 == 1:
                            c.fill = alt_fill
                    row += 1
                row += 1

        if data.column_widths:
            for i, w in enumerate(data.column_widths, 1):
                ws.column_dimensions[_col_name(i)].width = w
        else:
            for col in range(1, 9):
                ws.column_dimensions[_col_name(col)].width = 18

        wb.save(path)
        return path


# ── Document builders ───────────────────────────────────────────────────────

OUT_DIR = GENERATED_DIR


def _stamp() -> str:
    now = datetime.datetime.now()
    return now.strftime("%Y-%m-%d_%H-%M-%S")


def _path(kind: str, ext: str) -> str:
    os.makedirs(OUT_DIR, exist_ok=True)
    return os.path.join(OUT_DIR, f"{kind}_{_stamp()}.{ext}")


# ── Word builders ───────────────────────────────────────────────────────────


def build_checklist(title: str, items: list[str]) -> str:
    data = DocumentData(
        title=title,
        subtitle="Чек-лист для печати",
        sections=[DocumentSection(items=items, kind="checkbox")],
        footer=f"Создано KeeperHome • {datetime.date.today()}",
    )
    return WordRenderer().render(data, _path("checklist", "docx"))


def build_cleaning_plan(location: str = "все комнаты") -> str:
    days = ["Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье"]
    tasks = [
        ["Спальня", "Постель, пыль, зеркала, проветривание"],
        ["Гостиная", "Пылесос, диваны, столы, растения"],
        ["Кухня", "Плита, раковина, пол, холодильник"],
        ["Ванная", "Раковина, ванна, зеркала, полки"],
        ["Прихожая", "Обувь, коврик, вешалка, зеркало"],
        ["Генеральная", "Окна, балкон, шкафы, техника"],
        ["Отдых", "Лёгкая уборка, уют, свечи"],
    ]
    rows = [[days[i], t[0], t[1]] for i, t in enumerate(tasks)]
    data = DocumentData(
        title=f"План уборки: {location}",
        subtitle="Еженедельный график",
        sections=[DocumentSection(
            title="Расписание по дням",
            kind="table",
            headers=["День", "Зона", "Задачи"],
            rows=rows,
        )],
        footer="Отмечай выполненные задачи ☐",
    )
    return WordRenderer().render(data, _path("cleaning_plan", "docx"))


def build_weekly_menu(meals: list[dict] | None = None) -> str:
    import datetime
    days_ru = ["Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье"]
    today = datetime.date.today()
    if meals:
        rows = []
        for i, m in enumerate(meals):
            day = (today + datetime.timedelta(days=i)).strftime("%d.%m")
            rows.append([days_ru[i], day, m.get("breakfast", ""), m.get("lunch", ""), m.get("dinner", ""), m.get("snack", "")])
    else:
        rows = []
        for i in range(7):
            day = (today + datetime.timedelta(days=i)).strftime("%d.%m")
            rows.append([days_ru[i], day, "", "", "", ""])
    data = DocumentData(
        title="Недельное меню",
        subtitle=f"с {today.strftime('%d.%m.%Y')}",
        sections=[DocumentSection(
            title="План питания",
            kind="table",
            headers=["День", "Дата", "Завтрак", "Обед", "Ужин", "Перекус"],
            rows=rows,
        )],
        footer="Приятного аппетита!",
    )
    return WordRenderer().render(data, _path("weekly_menu", "docx"))


def build_family_plan(title: str, goals: list[str], activities: list[str]) -> str:
    data = DocumentData(
        title=title,
        subtitle="Семейный план",
        sections=[
            DocumentSection(title="Цели", items=goals, kind="checkbox"),
            DocumentSection(title="Активности", items=activities, kind="bullet"),
        ],
        footer=f"План на неделю • {datetime.date.today()}",
    )
    return WordRenderer().render(data, _path("family_plan", "docx"))


def build_memo(title: str, sections: list[tuple[str, list[str]]]) -> str:
    doc_sections = [DocumentSection(title=t, items=items, kind="bullet") for t, items in sections]
    data = DocumentData(
        title=title,
        subtitle="Памятка",
        sections=doc_sections,
        footer="KeeperHome • Хранитель дома",
    )
    return WordRenderer().render(data, _path("memo", "docx"))


def build_instructions(title: str, steps: list[str], tips: list[str] | None = None) -> str:
    doc_sections = [DocumentSection(title="Пошаговая инструкция", items=steps, kind="numbered")]
    if tips:
        doc_sections.append(DocumentSection(title="Советы", items=tips, kind="bullet"))
    data = DocumentData(
        title=title,
        sections=doc_sections,
        footer="KeeperHome • Хранитель дома",
    )
    return WordRenderer().render(data, _path("instruction", "docx"))


def build_child_plan(title: str, schedule: list[dict]) -> str:
    rows = [[s.get("time", ""), s.get("activity", ""), s.get("notes", "")] for s in schedule]
    data = DocumentData(
        title=title,
        subtitle="План занятий ребёнка",
        sections=[DocumentSection(
            title="Расписание",
            kind="table",
            headers=["Время", "Занятие", "Примечания"],
            rows=rows,
        )],
        footer=f"Актуально с {datetime.date.today()}",
    )
    return WordRenderer().render(data, _path("child_plan", "docx"))


# ── Excel builders ──────────────────────────────────────────────────────────


def build_shopping_list(items: list[dict]) -> str:
    rows = [[i.get("category", "Разное"), i.get("name", ""), i.get("quantity", ""), i.get("notes", "")] for i in items]
    data = DocumentData(
        title="Список покупок",
        subtitle=f"{datetime.date.today()}",
        sections=[DocumentSection(
            kind="table",
            headers=["Категория", "Продукт", "Количество", "Примечание"],
            rows=rows,
        )],
        sheet_name="Покупки",
        column_widths=[16, 28, 14, 22],
    )
    return ExcelRenderer().render(data, _path("shopping_list", "xlsx"))


def build_budget(entries: list[dict]) -> str:
    rows = []
    total_income = 0
    total_expense = 0
    for e in entries:
        amt = float(e.get("amount", 0))
        cat = e.get("category", "")
        rows.append([e.get("date", ""), e.get("description", ""), cat, e.get("type", ""), amt])
        if e.get("type") == "доход":
            total_income += amt
        else:
            total_expense += amt
    rows.append(["", "", "", "Итого доход:", total_income])
    rows.append(["", "", "", "Итого расход:", total_expense])
    rows.append(["", "", "", "Баланс:", total_income - total_expense])
    data = DocumentData(
        title="Семейный бюджет",
        subtitle=f"Период: {datetime.date.today()}",
        sections=[DocumentSection(
            kind="table",
            headers=["Дата", "Описание", "Категория", "Тип", "Сумма"],
            rows=rows,
        )],
        sheet_name="Бюджет",
        column_widths=[14, 30, 16, 12, 14],
    )
    return ExcelRenderer().render(data, _path("budget", "xlsx"))


def build_schedule(title: str, time_slots: list[dict]) -> str:
    days = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
    headers = ["Время"] + days
    rows = []
    for slot in time_slots:
        row = [slot.get("time", "")]
        for d in days:
            row.append(slot.get(d, ""))
        rows.append(row)
    data = DocumentData(
        title=title,
        sections=[DocumentSection(kind="table", headers=headers, rows=rows)],
        sheet_name="Расписание",
        column_widths=[12] + [14] * 7,
    )
    return ExcelRenderer().render(data, _path("schedule", "xlsx"))


def build_habit_tracker(habits: list[str], days: int = 31) -> str:
    import datetime
    today = datetime.date.today()
    dates = [(today - datetime.timedelta(days=i)).strftime("%d.%m") for i in range(days - 1, -1, -1)]
    headers = ["Привычка"] + dates
    rows = []
    for h in habits:
        rows.append([h] + [""] * days)
    data = DocumentData(
        title="Трекер привычек",
        subtitle=f"{today.strftime('%B %Y')}",
        sections=[DocumentSection(kind="table", headers=headers, rows=rows)],
        sheet_name="Привычки",
        column_widths=[22] + [10] * days,
    )
    return ExcelRenderer().render(data, _path("habit_tracker", "xlsx"))


def build_table(title: str, headers: list[str], rows_data: list[list[str]]) -> str:
    data = DocumentData(
        title=title,
        sections=[DocumentSection(kind="table", headers=headers, rows=rows_data)],
        sheet_name="Таблица",
        column_widths=[max(14, len(h) * 2) for h in headers],
    )
    return ExcelRenderer().render(data, _path("table", "xlsx"))


def build_meal_plan_xlsx(meals: list[dict]) -> str:
    import datetime
    days_ru = ["Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье"]
    today = datetime.date.today()
    headers = ["", "Завтрак", "Обед", "Ужин", "Перекус"]
    rows = []
    for i, m in enumerate(meals):
        d = (today + datetime.timedelta(days=i)).strftime("%d.%m")
        rows.append([f"{days_ru[i]} ({d})", m.get("breakfast", ""), m.get("lunch", ""), m.get("dinner", ""), m.get("snack", "")])
    data = DocumentData(
        title="План питания",
        subtitle=f"с {today.strftime('%d.%m.%Y')}",
        sections=[DocumentSection(kind="table", headers=headers, rows=rows)],
        sheet_name="Питание",
        column_widths=[22, 24, 24, 24, 24],
    )
    return ExcelRenderer().render(data, _path("meal_plan", "xlsx"))


# ── Registry ────────────────────────────────────────────────────────────────

DOCUMENT_BUILDERS: dict[str, Callable] = {
    # Word
    "checklist": build_checklist,
    "cleaning_plan": build_cleaning_plan,
    "weekly_menu": build_weekly_menu,
    "family_plan": build_family_plan,
    "memo": build_memo,
    "instruction": build_instructions,
    "child_plan": build_child_plan,
    # Excel
    "shopping_list": build_shopping_list,
    "budget": build_budget,
    "schedule": build_schedule,
    "habit_tracker": build_habit_tracker,
    "table": build_table,
    "meal_plan_xlsx": build_meal_plan_xlsx,
}
