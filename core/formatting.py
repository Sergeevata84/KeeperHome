"""Enhanced text formatting with ANSI colors and visual polish."""

import re as _re
from core.colors import bold, green, cyan, yellow, status_dot, muted


_ANSI_RE = _re.compile(r'\x1b\[[0-9;]*[a-zA-Z]')


def strip_ansi(text: str) -> str:
    """Remove ANSI escape codes from text."""
    return _ANSI_RE.sub('', text)


def header(title: str, icon: str = "") -> str:
    icon_str = f"{icon} " if icon else ""
    padded = f" {icon_str}{title} "
    inner = padded.center(32)
    return f"╔{'═' * 32}╗\n║{inner}║\n╚{'═' * 32}╝"


def section(title: str) -> str:
    line = "─" * 28
    return f"\n{line} {cyan(bold(title))} {line}"


def bullet(items: list[str]) -> str:
    return "\n".join(f"  {green('•')} {item}" for item in items)


def numbered(items: list[str], start: int = 1) -> str:
    return "\n".join(f"  {yellow(f'{i}.')} {item}" for i, item in enumerate(items, start))


def nl(text: str) -> str:
    return f"\n{text}"


def plural_ru(count: int, word_many: str, form1: str, form2: str, form5: str) -> str:
    if count % 10 == 1 and count % 100 != 11:
        return form1
    elif 2 <= count % 10 <= 4 and (count % 100 < 10 or count % 100 >= 20):
        return form2
    else:
        return form5


def card_header(icon: str, title: str) -> str:
    return f"\n  {icon} {bold(title)}"


def card_status(text: str, good: bool = True) -> str:
    dot = status_dot(good)
    return f"  {dot} {muted(text)}"


def highlight(text: str) -> str:
    return cyan(bold(text))


def time_greeting() -> str:
    from datetime import datetime
    h = datetime.now().hour
    if h < 6: return "Доброй ночи"
    if h < 12: return "Доброе утро"
    if h < 18: return "Добрый день"
    if h < 23: return "Добрый вечер"
    return "Доброй ночи"


def dashed_line(length: int = 32) -> str:
    return muted("─" * length)
