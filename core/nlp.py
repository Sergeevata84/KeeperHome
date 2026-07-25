"""Natural Language Understanding for calendar events.
Parses Russian phrases like "завтра к врачу" into structured events."""

import re
from datetime import date, timedelta
from dataclasses import dataclass


@dataclass
class ParsedEvent:
    title: str = ""
    date: str = ""  # ISO format YYYY-MM-DD
    time: str = ""
    category: str = ""


_MONTHS = {
    "января": 1, "февраля": 2, "марта": 3, "апреля": 4, "мая": 5, "июня": 6,
    "июля": 7, "августа": 8, "сентября": 9, "октября": 10, "ноября": 11, "декабря": 12,
}

_DAY_FORMS = [
    (re.compile(r'\bпонедельник\b'), 0),
    (re.compile(r'\bвторник\b'), 1),
    (re.compile(r'\bсред[ау]\b'), 2),
    (re.compile(r'\bчетверг\b'), 3),
    (re.compile(r'\bпятниц[ау]\b'), 4),
    (re.compile(r'\bсуббот[ау]\b'), 5),
    (re.compile(r'\bвоскресень[еяю]\b'), 6),
]

_TRIGGER_WORDS = ["добавь", "создай", "новое событие", "запиши", "напомни", "запланируй"]
_SINGLE_WORD_SKIP = {"встреча", "встречу", "событие", "дело", "задача", "напоминание", "план"}
_QUESTION_PREFIX = re.compile(r'^(что|какие|какой|какая|какие|когда|где|сколько|как|почему|зачем|чей|кто|куда|откуда)\b')


def parse_calendar_event(text: str) -> ParsedEvent | None:
    """Parse a natural language phrase into a calendar event.

    Returns None if the text doesn't contain enough information
    to create an event (e.g. just "завтра" or empty).
    """
    text = text.strip().lower()
    if not text:
        return None

    # If starts with question word, it's a query, not event creation
    if _QUESTION_PREFIX.match(text):
        return None

    for w in _TRIGGER_WORDS:
        text = text.replace(w, "").strip()

    result = ParsedEvent()
    today = date.today()
    original_for_fallback = text

    # 1. Extract time: hh:mm
    time_match = re.search(r'(?:в\s+)?(\d{1,2}):(\d{2})', text)
    if time_match:
        h, m = int(time_match.group(1)), int(time_match.group(2))
        if 0 <= h <= 23 and 0 <= m <= 59:
            result.time = f"{h:02d}:{m:02d}"
            text = text.replace(time_match.group(0), "").strip()

    # 2. Extract time: в N часа/часов
    if not result.time:
        hour_match = re.search(r'(?:в\s+)?(\d{1,2})\s+час', text)
        if hour_match:
            h = int(hour_match.group(1))
            if 1 <= h <= 24:
                result.time = f"{h:02d}:00"
                text = text.replace(hour_match.group(0), "").strip()

    # 3. Extract ISO date: YYYY-MM-DD
    iso_match = re.search(r'\b(\d{4})-(\d{2})-(\d{2})\b', text)
    if iso_match:
        result.date = iso_match.group(0)
        text = text.replace(iso_match.group(0), "").strip()

    # 4. Extract "dd month" in Russian
    if not result.date:
        for mname, mnum in _MONTHS.items():
            m = re.search(r'(\d{1,2})\s*' + re.escape(mname), text)
            if m:
                day = int(m.group(1))
                year = today.year
                if mnum < today.month or (mnum == today.month and day < today.day):
                    year += 1
                result.date = f"{year}-{mnum:02d}-{day:02d}"
                text = text.replace(m.group(0), "").strip()
                break

    # 5. Relative dates
    if not result.date:
        if "послезавтра" in text:
            result.date = (today + timedelta(days=2)).isoformat()
            text = text.replace("послезавтра", "").strip()
        elif "завтра" in text:
            result.date = (today + timedelta(days=1)).isoformat()
            text = text.replace("завтра", "").strip()
        elif "сегодня" in text:
            result.date = today.isoformat()
            text = text.replace("сегодня", "").strip()

    # 6. "через N дня/дней"
    if not result.date:
        m = re.search(r'через\s+(\d+)\s+дн', text)
        if m:
            days = int(m.group(1))
            result.date = (today + timedelta(days=days)).isoformat()
            text = text.replace(m.group(0), "").strip()
        else:
            m = re.search(r'через\s+(\d+)', text)
            if m:
                days = int(m.group(1))
                result.date = (today + timedelta(days=days)).isoformat()
                text = text.replace(m.group(0), "").strip()

    # 7. Day of week
    if not result.date:
        for pat, dnum in _DAY_FORMS:
            m = pat.search(text)
            if m:
                today_wd = today.weekday()
                days_ahead = dnum - today_wd
                if days_ahead <= 0:
                    days_ahead += 7
                result.date = (today + timedelta(days=days_ahead)).isoformat()
                before = text[:m.start()].rstrip()
                if before.endswith("на") or before.endswith("во"):
                    text = text[:m.start() - 2] + " " + text[m.end():]
                elif before.endswith("в"):
                    text = text[:m.start() - 1] + " " + text[m.end():]
                else:
                    text = text[:m.start()] + text[m.end():]
                text = text.strip()
                break

    # 8. Remaining text is the title
    title = text.strip()
    title = re.sub(r'^(?:к\s+|на\s+|в\s+|у\s+|со\s+|ко\s+|о\s+|об\s+|по\s+|до\s+|для\s+|про\s+|через\s+)', '', title).strip()

    if not title or len(title) < 2:
        return None

    # Skip single generic words
    if title.lower() in _SINGLE_WORD_SKIP and not result.date:
        return None

    # Simple Russian noun normalization (oblique cases → nominative)
    _CASE_MAP = {
        'врачу': 'врач', 'дому': 'дом', 'столу': 'стол',
        'маме': 'мама', 'папе': 'папа', 'работе': 'работа',
        'школе': 'школа', 'встрече': 'встреча', 'встречу': 'встреча',
        'собранию': 'собрание', 'занятию': 'занятие',
        'учителю': 'учитель',
    }
    tl = title.lower().strip()
    if tl in _CASE_MAP:
        title = _CASE_MAP[tl]
    elif tl.endswith('у') and len(tl) > 3 and tl[-2] in 'бвгджзйклмнпрстфхцчшщ':
        title = title[:-1]  # врачу → врач, дому → дом
    elif tl.endswith('е') and len(tl) > 3:
        title = title[:-1] + 'а'  # школе → школа, работе → работа

    result.title = title.capitalize()

    # Auto-detect category
    if not result.category:
        tl = title.lower()
        if any(w in tl for w in ["врач", "больниц", "клиник", "стоматолог", "здоров", "спорт", "трен"]):
            result.category = "здоровье"
        elif any(w in tl for w in ["работ", "офис", "встреч", "совещ", "проект", "дел"]):
            result.category = "работа"
        elif any(w in tl for w in ["день рожден", "праздник", "друз", "семь", "родствен"]):
            result.category = "личное"
        elif any(w in tl for w in ["школ", "универ", "урок", "занят", "учеб"]):
            result.category = "образование"

    return result


_NEXT_WORDS = {"завтра", "послезавтра", "через"}


def has_calendar_intent(text: str) -> bool:
    """Quick check if text likely relates to calendar events."""
    tl = text.lower()
    if any(kw in tl for kw in ["календарь", "событи", "завтра", "послезавтра"]):
        return True
    if re.search(r'\b(понедельник|вторник|сред[ау]|четверг|пятниц[ау]|суббот[ау]|воскресень[еяю])\b', tl):
        return True
    if re.search(r'через\s+\d+\s+дн', tl):
        return True
    if re.search(r'\b\d{1,2}\s*(января|февраля|марта|апреля|мая|июня|июля|августа|сентября|октября|ноября|декабря)', tl):
        return True
    return False
