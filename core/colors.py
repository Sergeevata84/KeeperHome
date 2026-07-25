"""Terminal formatting with optional ANSI color support.

Uses Windows Virtual Terminal processing when available,
falls back gracefully to plain text otherwise.
"""

import sys

_BOLD = "\033[1m"
_DIM = "\033[2m"
_RESET = "\033[0m"

_CYAN = "\033[96m"
_GREEN = "\033[92m"
_YELLOW = "\033[93m"
_RED = "\033[91m"
_MAGENTA = "\033[95m"
_BLUE = "\033[94m"

_SUPPORTED = False


def _enable_vt():
    global _SUPPORTED
    if sys.platform == "win32":
        try:
            import ctypes
            kernel32 = ctypes.windll.kernel32
            handle = kernel32.GetStdHandle(-11)
            mode = ctypes.c_uint32()
            kernel32.GetConsoleMode(handle, ctypes.byref(mode))
            kernel32.SetConsoleMode(handle, mode.value | 0x0004)
            _SUPPORTED = True
        except Exception:
            _SUPPORTED = False
    else:
        _SUPPORTED = True


_enable_vt()


def _s(code: str, text: str) -> str:
    return f"{code}{text}{_RESET}" if _SUPPORTED else text


def bold(text: str) -> str: return _s(_BOLD, text)
def dim(text: str) -> str: return _s(_DIM, text)
def cyan(text: str) -> str: return _s(_CYAN, text)
def green(text: str) -> str: return _s(_GREEN, text)
def yellow(text: str) -> str: return _s(_YELLOW, text)
def red(text: str) -> str: return _s(_RED, text)
def magenta(text: str) -> str: return _s(_MAGENTA, text)
def blue(text: str) -> str: return _s(_BLUE, text)


def label(text: str) -> str:
    return green(f"▸ {text}")


def muted(text: str) -> str:
    return dim(text)


def ok(text: str) -> str:
    return green(f"✓ {text}")


def warn(text: str) -> str:
    return yellow(f"⚠ {text}")


def icon_label(icon: str, text: str) -> str:
    return f"{icon} {bold(text)}"


def status_dot(good: bool) -> str:
    return green("●") if good else dim("○")
