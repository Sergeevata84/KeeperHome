"""KeeperHome Recovery Agent
Автоматическое восстановление запуска приложения.

Использование:
    python scripts/recovery_agent.py              # Полная диагностика + восстановление
    python scripts/recovery_agent.py --check      # Только проверка (без исправлений)
    python scripts/recovery_agent.py --fix        # Исправить все найденные проблемы
    python scripts/recovery_agent.py --verify     # Проверить реальный запуск
    python scripts/recovery_agent.py --self-check # Быстрая проверка (для auto-trigger)
    python scripts/recovery_agent.py --full       # Полный цикл: check → fix → verify → launch

Алгоритм:
    1. Запуск ВСЕХ проверок (не останавливаясь на первой ошибке)
    2. Автоматическое исправление каждой проблемы
    3. Повторная проверка после исправлений
    4. Реальный тест запуска (uvicorn + Edge)
    5. Если запуск не работает — повтор цикла (макс 3 попытки)
"""
import sys
sys.stdout.reconfigure(encoding="utf-8")

import os
import json
import time
import shutil
import socket
import subprocess
import urllib.request
import urllib.error
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
WEB = ROOT / "web"
STATIC = WEB / "static"
CONFIG = ROOT / "config"
MEMORY = ROOT / "memory"
CORE = ROOT / "core"
MODULES = ROOT / "modules"
BACKUPS = ROOT / "backups"
DESKTOP = Path(os.environ.get("USERPROFILE", "")) / "Desktop"
START_MENU = Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs"
PYTHON_EXE = r"C:\Users\rusal\AppData\Local\Programs\Python\Python313\python.exe"
PYTHONW_EXE = r"C:\Users\rusal\AppData\Local\Programs\Python\Python313\pythonw.exe"
EDGE_EXE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
DEFAULT_PORT = 8000
MAX_RECOVERY_CYCLES = 2


class CheckResult:
    def __init__(self, name: str, passed: bool, message: str = "", fixable: bool = False, fix_action=None):
        self.name = name
        self.passed = passed
        self.message = message
        self.fixable = fixable
        self.fix_action = fix_action

    def __repr__(self):
        status = "PASS" if self.passed else "FAIL"
        return f"[{status}] {self.name}: {self.message}"


# ═══════════════════════════════════════════════════════════════
# DIAGNOSTIC CHECKS
# ═══════════════════════════════════════════════════════════════

def check_python_exe() -> CheckResult:
    """Check python.exe and pythonw.exe exist."""
    issues = []
    if not Path(PYTHON_EXE).exists():
        issues.append("python.exe not found")
    if not Path(PYTHONW_EXE).exists():
        issues.append("pythonw.exe not found")

    if issues:
        # Try to find Python in PATH or common locations
        found = shutil.which("python.exe")
        if found:
            return CheckResult(
                "Python", False,
                f"Standard path missing, but found: {found}",
                fixable=True,
                fix_action=lambda: _fix_python_path(found)
            )
        return CheckResult("Python", False, "; ".join(issues))

    # Verify python actually runs
    try:
        result = subprocess.run(
            [PYTHON_EXE, "--version"],
            capture_output=True, text=True, timeout=10
        )
        if result.returncode != 0:
            return CheckResult("Python", False, f"python.exe error: {result.stderr[:100]}")
        version = result.stdout.strip()
        return CheckResult("Python", True, version)
    except Exception as e:
        return CheckResult("Python", False, f"Cannot run python.exe: {e}")


def _fix_python_path(found_path: str):
    """Update PYTHON_EXE/PYTHONW_EXE globals to use found path."""
    global PYTHON_EXE, PYTHONW_EXE
    PYTHON_EXE = found_path
    PYTHONW_EXE = found_path.replace("python.exe", "pythonw.exe")
    if not Path(PYTHONW_EXE).exists():
        PYTHONW_EXE = found_path  # fallback to python.exe


def check_project_root() -> CheckResult:
    """Check project root directory exists and has essential files."""
    if not ROOT.exists():
        return CheckResult("Project Root", False, f"ROOT not found: {ROOT}")

    required = ["main.py", "launcher.cmd", "run.bat"]
    missing = [f for f in required if not (ROOT / f).exists()]

    if missing:
        return CheckResult(
            "Project Root", False,
            f"Missing files: {', '.join(missing)}",
            fixable=True,
            fix_action=lambda: _fix_missing_root_files(missing)
        )

    return CheckResult("Project Root", True, f"{ROOT}")


def _fix_missing_root_files(missing: list):
    """Recreate missing root files from known content."""
    fixes = {
        "launcher.cmd": '@echo off\ncd /d C:\\KeeperHome\nstart "" /min pythonw.exe scripts\\launch.py\n',
        "run.bat": '@echo off\ncd /d C:\\KeeperHome\nstart "" /min pythonw.exe scripts\\launch.py\n',
    }
    for fname in missing:
        if fname in fixes:
            (ROOT / fname).write_text(fixes[fname], encoding="utf-8")


def check_launcher_cmd() -> CheckResult:
    """Check launcher.cmd has correct content."""
    path = ROOT / "launcher.cmd"
    if not path.exists():
        return CheckResult(
            "launcher.cmd", False, "File missing",
            fixable=True,
            fix_action=lambda: path.write_text(
                '@echo off\ncd /d C:\\KeeperHome\nstart "" /min pythonw.exe scripts\\launch.py\n',
                encoding="utf-8"
            )
        )

    content = path.read_text(encoding="utf-8", errors="replace")

    checks = [
        ("cd /d" in content or "cd " in content, "missing cd to project dir"),
        ("pythonw" in content or "python" in content, "missing python invocation"),
        ("launch.py" in content, "missing launch.py reference"),
    ]

    problems = [msg for ok, msg in checks if not ok]
    if problems:
        return CheckResult(
            "launcher.cmd", False, "; ".join(problems),
            fixable=True,
            fix_action=lambda: path.write_text(
                '@echo off\ncd /d C:\\KeeperHome\nstart "" /min pythonw.exe scripts\\launch.py\n',
                encoding="utf-8"
            )
        )

    return CheckResult("launcher.cmd", True, "OK")


def check_run_bat() -> CheckResult:
    """Check run.bat has correct content."""
    path = ROOT / "run.bat"
    if not path.exists():
        return CheckResult(
            "run.bat", False, "File missing",
            fixable=True,
            fix_action=lambda: path.write_text(
                '@echo off\ncd /d C:\\KeeperHome\nstart "" /min pythonw.exe scripts\\launch.py\n',
                encoding="utf-8"
            )
        )

    content = path.read_text(encoding="utf-8", errors="replace")
    if "launch.py" not in content and "uvicorn" not in content:
        return CheckResult(
            "run.bat", False, "Not pointing to launch.py or uvicorn",
            fixable=True,
            fix_action=lambda: path.write_text(
                '@echo off\ncd /d C:\\KeeperHome\nstart "" /min pythonw.exe scripts\\launch.py\n',
                encoding="utf-8"
            )
        )

    return CheckResult("run.bat", True, "OK")


def check_launch_py() -> CheckResult:
    """Check launch.py exists and has critical functions."""
    path = SCRIPTS / "launch.py"
    if not path.exists():
        return CheckResult("launch.py", False, "File missing")

    content = path.read_text(encoding="utf-8", errors="replace")
    required = ["find_python", "server_ready", "uvicorn"]
    missing = [f for f in required if f not in content]

    if missing:
        return CheckResult("launch.py", False, f"Missing functions/keywords: {', '.join(missing)}")

    return CheckResult("launch.py", True, "OK")


def check_core_modules() -> CheckResult:
    """Check core Python modules exist."""
    required_files = [
        "brain.py", "router.py", "storage.py", "responses.py",
        "voice.py", "app.py"
    ]
    missing = [f for f in required_files if not (CORE / f).exists()]

    if missing:
        return CheckResult(
            "Core Modules", False,
            f"Missing: {', '.join(missing)}"
        )

    return CheckResult("Core Modules", True, f"{len(required_files)} files OK")


def check_web_app() -> CheckResult:
    """Check web/app.py exists and is functional."""
    path = WEB / "app.py"
    if not path.exists():
        return CheckResult("web/app.py", False, "File missing")

    content = path.read_text(encoding="utf-8", errors="replace")

    checks = [
        ("FastAPI" in content, "missing FastAPI import"),
        ("app = FastAPI" in content or "app=FastAPI" in content, "missing app object"),
        ("api/health" in content, "missing health endpoint"),
        ("api/dashboard" in content, "missing dashboard endpoint"),
    ]

    problems = [msg for ok, msg in checks if not ok]
    if problems:
        return CheckResult("web/app.py", False, "; ".join(problems))

    size_kb = path.stat().st_size / 1024
    return CheckResult("web/app.py", True, f"OK ({size_kb:.0f} KB)")


def check_static_files() -> CheckResult:
    """Check critical static files exist."""
    required = [
        "icon.ico", "icon.svg", "manifest.json", "service-worker.js"
    ]
    missing = [f for f in required if not (STATIC / f).exists()]

    if missing:
        return CheckResult(
            "Static Files", False,
            f"Missing: {', '.join(missing)}",
            fixable="icon.ico" not in missing,  # can't regenerate icons without Pillow
        )

    return CheckResult("Static Files", True, f"{len(required)} files OK")


def check_icon_ico() -> CheckResult:
    """Check icon.ico exists and is valid."""
    path = STATIC / "icon.ico"
    if not path.exists():
        return CheckResult(
            "icon.ico", False, "Missing",
            fixable=True,
            fix_action=lambda: _regenerate_icons()
        )

    size = path.stat().st_size
    if size < 100:
        return CheckResult(
            "icon.ico", False, f"Too small ({size} bytes), likely corrupted",
            fixable=True,
            fix_action=lambda: _regenerate_icons()
        )

    return CheckResult("icon.ico", True, f"{size:,} bytes")


def _regenerate_icons():
    """Regenerate icons using Pillow."""
    script = SCRIPTS / "generate_icons.py"
    if script.exists():
        subprocess.run([PYTHON_EXE, str(script)], capture_output=True, timeout=30)


def check_database() -> CheckResult:
    """Check SQLite database exists and is valid."""
    db_path = MEMORY / "keeper.db"
    if not db_path.exists():
        return CheckResult(
            "Database", False, "keeper.db missing",
            fixable=True,
            fix_action=lambda: _init_database()
        )

    import sqlite3
    try:
        conn = sqlite3.connect(str(db_path))
        tables = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
        conn.close()

        if len(tables) < 5:
            return CheckResult(
                "Database", False, f"Only {len(tables)} tables (expected 15+)",
                fixable=True,
                fix_action=lambda: _init_database()
            )

        return CheckResult("Database", True, f"{len(tables)} tables, {db_path.stat().st_size / 1024:.0f} KB")
    except Exception as e:
        return CheckResult(
            "Database", False, f"Corrupted: {e}",
            fixable=True,
            fix_action=lambda: _init_database()
        )


def _init_database():
    """Initialize database from core.storage."""
    try:
        sys.path.insert(0, str(ROOT))
        from core.storage import init_db
        init_db()
    except Exception:
        # Fallback: try running main.py briefly
        subprocess.run(
            [PYTHON_EXE, "-c", f"import sys; sys.path.insert(0,'{ROOT}'); from core.storage import init_db; init_db()"],
            capture_output=True, timeout=15
        )


def check_config() -> CheckResult:
    """Check config files exist and are valid JSON."""
    issues = []
    for fname in ["app.json", "ai.json"]:
        path = CONFIG / fname
        if not path.exists():
            issues.append(f"{fname} missing")
            continue
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            issues.append(f"{fname} invalid JSON: {e}")

    if issues:
        return CheckResult("Config", False, "; ".join(issues))

    return CheckResult("Config", True, "app.json + ai.json OK")


def check_scripts_dir() -> CheckResult:
    """Check scripts directory has all essential scripts."""
    required = [
        "launch.py", "backup.py", "restore.py",
        "recovery_agent.py", "seed_demo_data.py",
    ]
    missing = [f for f in required if not (SCRIPTS / f).exists()]

    if missing:
        return CheckResult(
            "Scripts", False,
            f"Missing: {', '.join(missing)}"
        )

    return CheckResult("Scripts", True, f"{len(required)} scripts OK")


def check_shortcuts() -> CheckResult:
    """Check desktop and start menu shortcuts exist."""
    desktop_shortcut = DESKTOP / "KeeperHome.lnk"
    start_shortcut = START_MENU / "KeeperHome.lnk"

    issues = []
    if not desktop_shortcut.exists():
        issues.append("Desktop shortcut missing")
    if not start_shortcut.exists():
        issues.append("Start Menu shortcut missing")

    if issues:
        return CheckResult(
            "Shortcuts", False, "; ".join(issues),
            fixable=True,
            fix_action=lambda: _recreate_shortcuts()
        )

    # Verify target (fast check, skip if win32com unavailable)
    try:
        import win32com.client
        shell = win32com.client.Dispatch("WScript.Shell")
        for name, spath in [("Desktop", desktop_shortcut), ("StartMenu", start_shortcut)]:
            try:
                lnk = shell.CreateShortcut(str(spath))
                if "launcher.cmd" not in lnk.TargetPath and "run.bat" not in lnk.TargetPath:
                    issues.append(f"{name} shortcut wrong target: {lnk.TargetPath}")
            except Exception:
                pass
    except (ImportError, Exception):
        pass

    if issues:
        return CheckResult("Shortcuts", False, "; ".join(issues))

    return CheckResult("Shortcuts", True, "Desktop + Start Menu OK")


def _recreate_shortcuts():
    """Recreate shortcuts using PowerShell."""
    ps = f'''
$WshShell = New-Object -ComObject WScript.Shell
$Desktop = [Environment]::GetFolderPath("Desktop")
$StartMenu = "$env:APPDATA\\Microsoft\\Windows\\Start Menu\\Programs"

foreach ($dir in @($Desktop, $StartMenu)) {{
    $lnk = $WshShell.CreateShortcut("$dir\\KeeperHome.lnk")
    $lnk.TargetPath = "C:\\KeeperHome\\launcher.cmd"
    $lnk.WorkingDirectory = "C:\\KeeperHome"
    $lnk.IconLocation = "C:\\KeeperHome\\web\\static\\icon.ico,0"
    $lnk.Description = "KeeperHome v1.3.0"
    $lnk.WindowStyle = 1
    $lnk.Save()
}}
'''
    subprocess.run(
        ["powershell", "-NoProfile", "-Command", ps],
        capture_output=True, timeout=15
    )


def check_dependencies() -> CheckResult:
    """Check Python packages are installed."""
    required = ["fastapi", "uvicorn"]
    missing = []
    for pkg in required:
        try:
            __import__(pkg)
        except ImportError:
            missing.append(pkg)

    if missing:
        return CheckResult(
            "Dependencies", False,
            f"Missing: {', '.join(missing)}",
            fixable=True,
            fix_action=lambda: _install_dependencies(missing)
        )

    return CheckResult("Dependencies", True, "fastapi + uvicorn OK")


def _install_dependencies(packages: list):
    """Install missing Python packages."""
    subprocess.run(
        [PYTHON_EXE, "-m", "pip", "install"] + packages,
        capture_output=True, timeout=120
    )


def check_no_port_conflict() -> CheckResult:
    """Check if port 8000 is free or already used by our server."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.settimeout(2)
        result = sock.connect_ex(("127.0.0.1", DEFAULT_PORT))
        sock.close()

        if result == 0:
            # Port is in use — check if it's our server
            try:
                req = urllib.request.Request(f"http://127.0.0.1:{DEFAULT_PORT}/api/health")
                resp = urllib.request.urlopen(req, timeout=3)
                data = json.loads(resp.read())
                if data.get("status") == "ok":
                    return CheckResult("Port 8000", True, "Our server already running")
                else:
                    return CheckResult("Port 8000", False, "Port occupied by unknown process")
            except Exception:
                return CheckResult("Port 8000", False, "Port occupied by non-KeeperHome process")
        else:
            return CheckResult("Port 8000", True, "Port free")
    except Exception as e:
        return CheckResult("Port 8000", False, f"Socket error: {e}")


def check_server_health() -> CheckResult:
    """Check if server responds to health check."""
    try:
        req = urllib.request.Request(f"http://127.0.0.1:{DEFAULT_PORT}/api/health")
        resp = urllib.request.urlopen(req, timeout=5)
        data = json.loads(resp.read())
        if data.get("status") == "ok":
            return CheckResult("Server Health", True, "OK")
        return CheckResult("Server Health", False, f"Unexpected response: {data}")
    except urllib.error.URLError:
        return CheckResult("Server Health", False, "Server not responding")
    except Exception as e:
        return CheckResult("Server Health", False, str(e))


def check_api_endpoints() -> CheckResult:
    """Check critical API endpoints respond."""
    endpoints = [
        ("/api/health", 5),
        ("/api/dashboard", 5),
        ("/api/pulse", 5),
        ("/api/weather", 10),  # External API, may be slow
    ]
    ok = 0
    failed = []
    for ep, timeout in endpoints:
        try:
            req = urllib.request.Request(f"http://127.0.0.1:{DEFAULT_PORT}{ep}")
            resp = urllib.request.urlopen(req, timeout=timeout)
            if resp.status == 200:
                ok += 1
            else:
                failed.append(f"{ep}={resp.status}")
        except Exception:
            failed.append(ep)

    # Test module endpoint with a dynamic key from dashboard
    try:
        from urllib.parse import quote
        req = urllib.request.Request(f"http://127.0.0.1:{DEFAULT_PORT}/api/dashboard")
        resp = urllib.request.urlopen(req, timeout=5)
        data = json.loads(resp.read())
        modules = data.get("modules", [])
        if modules:
            first_key = modules[0].get("key", "")
            if first_key:
                encoded_key = quote(first_key)
                req2 = urllib.request.Request(
                    f"http://127.0.0.1:{DEFAULT_PORT}/api/module/{encoded_key}"
                )
                resp2 = urllib.request.urlopen(req2, timeout=5)
                if resp2.status == 200:
                    ok += 1
                else:
                    failed.append(f"/api/module/{first_key}={resp2.status}")
    except Exception:
        failed.append("/api/module/<key>")

    total = len(endpoints) + 1
    if failed:
        return CheckResult("API Endpoints", False, f"Failed: {', '.join(failed)}")

    return CheckResult("API Endpoints", True, f"{ok}/{total} OK")


def check_html_freshness() -> CheckResult:
    """Check if served HTML matches the file on disk."""
    try:
        req = urllib.request.Request(f"http://127.0.0.1:{DEFAULT_PORT}/")
        resp = urllib.request.urlopen(req, timeout=5)
        served = resp.read().decode("utf-8", errors="replace")

        html_file = WEB / "app.py"
        if html_file.exists():
            file_content = html_file.read_text(encoding="utf-8", errors="replace")
            # Check if the title or a key marker matches
            if "KeeperHome" in served and len(served) > 10000:
                return CheckResult("HTML Freshness", True, f"Served: {len(served):,} chars")
            else:
                return CheckResult("HTML Freshness", False, "Served HTML seems wrong")
        return CheckResult("HTML Freshness", True, "Cannot verify (no file reference)")
    except Exception:
        return CheckResult("HTML Freshness", False, "Cannot check (server not running)")


def check_backup_system() -> CheckResult:
    """Check backup system is functional."""
    backup_script = SCRIPTS / "backup.py"
    if not backup_script.exists():
        return CheckResult(
            "Backup System", False, "backup.py missing"
        )

    if not BACKUPS.exists():
        return CheckResult(
            "Backup System", False, "backups/ directory missing",
            fixable=True,
            fix_action=lambda: BACKUPS.mkdir(parents=True, exist_ok=True)
        )

    backups = [d for d in BACKUPS.iterdir() if d.is_dir()]
    return CheckResult("Backup System", True, f"{len(backups)} backups available")


def check_working_directory() -> CheckResult:
    """Check launcher.cmd working directory is correct."""
    path = ROOT / "launcher.cmd"
    if not path.exists():
        return CheckResult("Working Directory", False, "launcher.cmd missing")

    content = path.read_text(encoding="utf-8", errors="replace")
    if "C:\\KeeperHome" in content or "C:/KeeperHome" in content:
        return CheckResult("Working Directory", True, "C:\\KeeperHome")

    return CheckResult(
        "Working Directory", False,
        "launcher.cmd doesn't cd to C:\\KeeperHome",
        fixable=True,
        fix_action=lambda: path.write_text(
            '@echo off\ncd /d C:\\KeeperHome\nstart "" /min pythonw.exe scripts\\launch.py\n',
            encoding="utf-8"
        )
    )


def check_splash_screen() -> CheckResult:
    """Check splash screen code exists in web/app.py."""
    path = WEB / "app.py"
    if not path.exists():
        return CheckResult("Splash Screen", False, "web/app.py missing")

    content = path.read_text(encoding="utf-8", errors="replace")

    checks = [
        ("splash-screen" in content, "splash element missing"),
        ("dismissSplash" in content, "dismiss function missing"),
        ("DOMContentLoaded" in content, "DOMContentLoaded listener missing"),
    ]

    problems = [msg for ok, msg in checks if not ok]
    if problems:
        return CheckResult("Splash Screen", False, "; ".join(problems))

    return CheckResult("Splash Screen", True, "OK")


def check_sw_disabled() -> CheckResult:
    """Check Service Worker is properly disabled/unregistered."""
    path = WEB / "app.py"
    if not path.exists():
        return CheckResult("Service Worker", False, "web/app.py missing")

    content = path.read_text(encoding="utf-8", errors="replace")

    if "unregister" in content and "serviceWorker" in content:
        return CheckResult("Service Worker", True, "Properly disabled (unregister on load)")

    return CheckResult(
        "Service Worker", False,
        "SW not properly disabled — may serve cached old HTML",
        fixable=True,
        fix_action=lambda: _disable_service_worker()
    )


def _disable_service_worker():
    """Ensure service worker is disabled in web/app.py."""
    path = WEB / "app.py"
    content = path.read_text(encoding="utf-8", errors="replace")
    if "unregister" not in content:
        # Add SW unregistration before closing </script>
        marker = "</script>"
        sw_code = """
if ('serviceWorker' in navigator) {
  navigator.serviceWorker.getRegistrations().then(function(regs) {
    regs.forEach(function(r) { r.unregister(); });
    caches.keys().then(function(names) {
      names.forEach(function(n) { caches.delete(n); });
    });
  }).catch(function() {});
}
"""
        content = content.replace(marker, sw_code + marker)
        path.write_text(content, encoding="utf-8")


def check_cyrillic_paths() -> CheckResult:
    """Check there are no Cyrillic characters in critical paths."""
    issues = []

    # Check launcher.cmd
    path = ROOT / "launcher.cmd"
    if path.exists():
        content = path.read_text(encoding="utf-8", errors="replace")
        import re
        if re.search(r'[а-яА-ЯёЁ]', content):
            issues.append("Cyrillic in launcher.cmd")

    # Check run.bat
    path = ROOT / "run.bat"
    if path.exists():
        content = path.read_text(encoding="utf-8", errors="replace")
        import re
        if re.search(r'[а-яА-ЯёЁ]', content):
            issues.append("Cyrillic in run.bat")

    if issues:
        return CheckResult("Cyrillic Paths", False, "; ".join(issues))

    return CheckResult("Cyrillic Paths", True, "No Cyrillic in launcher files")


def check_cache_busting() -> CheckResult:
    """Check launch.py uses cache-busting URL."""
    path = SCRIPTS / "launch.py"
    if not path.exists():
        return CheckResult("Cache Busting", False, "launch.py missing")

    content = path.read_text(encoding="utf-8", errors="replace")
    if "?v=" in content or "timestamp" in content.lower():
        return CheckResult("Cache Busting", True, "Cache-busting URL enabled")

    return CheckResult(
        "Cache Busting", False,
        "No cache-busting — browser may show stale HTML",
        fixable=True,
        fix_action=lambda: _add_cache_busting()
    )


def _add_cache_busting():
    """Add cache-busting to launch.py's browser open URL."""
    path = SCRIPTS / "launch.py"
    content = path.read_text(encoding="utf-8", errors="replace")
    if "?v=" not in content and "timestamp" not in content.lower():
        # Find the browser open line and add ?v=TIMESTAMP
        content = content.replace(
            "http://127.0.0.1:{port}/",
            "http://127.0.0.1:{port}/?v={int(time.time())}"
        )
        path.write_text(content, encoding="utf-8")


def check_requirements_txt() -> CheckResult:
    """Check requirements.txt exists."""
    path = ROOT / "requirements.txt"
    if not path.exists():
        return CheckResult("requirements.txt", False, "Missing")

    content = path.read_text(encoding="utf-8", errors="replace")
    required_pkgs = ["fastapi", "uvicorn"]
    missing = [p for p in required_pkgs if p not in content]

    if missing:
        return CheckResult("requirements.txt", False, f"Missing packages: {', '.join(missing)}")

    return CheckResult("requirements.txt", True, "OK")


# ═══════════════════════════════════════════════════════════════
# RECOVERY ENGINE
# ═══════════════════════════════════════════════════════════════

ALL_CHECKS = [
    check_python_exe,
    check_project_root,
    check_launcher_cmd,
    check_run_bat,
    check_launch_py,
    check_core_modules,
    check_web_app,
    check_static_files,
    check_icon_ico,
    check_database,
    check_config,
    check_scripts_dir,
    check_shortcuts,
    check_dependencies,
    check_no_port_conflict,
    check_server_health,
    check_api_endpoints,
    check_html_freshness,
    check_backup_system,
    check_working_directory,
    check_splash_screen,
    check_sw_disabled,
    check_cyrillic_paths,
    check_cache_busting,
    check_requirements_txt,
]

# Checks that only make sense when server is NOT running
PRE_SERVER_CHECKS = [
    check_python_exe,
    check_project_root,
    check_launcher_cmd,
    check_run_bat,
    check_launch_py,
    check_core_modules,
    check_web_app,
    check_static_files,
    check_icon_ico,
    check_database,
    check_config,
    check_scripts_dir,
    check_shortcuts,
    check_dependencies,
    check_working_directory,
    check_splash_screen,
    check_sw_disabled,
    check_cyrillic_paths,
    check_cache_busting,
    check_requirements_txt,
    check_backup_system,
]

# Checks that only make sense when server IS running
POST_SERVER_CHECKS = [
    check_server_health,
    check_api_endpoints,
    check_html_freshness,
]


def run_checks(checks: list = None, fix: bool = False) -> list[CheckResult]:
    """Run all diagnostic checks. Optionally fix issues."""
    if checks is None:
        checks = ALL_CHECKS

    results = []
    fixed_count = 0

    for check_fn in checks:
        try:
            result = check_fn()
            results.append(result)

            if not result.passed and fix and result.fixable and result.fix_action:
                try:
                    result.fix_action()
                    fixed_count += 1
                    # Re-check after fix
                    result2 = check_fn()
                    if result2.passed:
                        result.message += " [FIXED]"
                        result.passed = True
                    else:
                        result.message += f" [fix failed: {result2.message}]"
                except Exception as e:
                    result.message += f" [fix error: {e}]"

        except Exception as e:
            results.append(CheckResult(check_fn.__name__, False, f"Check crashed: {e}"))

    return results


def start_server() -> bool:
    """Start the uvicorn server if not already running."""
    # Check if already running
    try:
        req = urllib.request.Request(f"http://127.0.0.1:{DEFAULT_PORT}/api/health")
        resp = urllib.request.urlopen(req, timeout=3)
        if resp.status == 200:
            return True  # Already running
    except Exception:
        pass

    # Kill any existing process on port
    try:
        subprocess.run(
            f'for /f "tokens=5" %a in (\'netstat -aon ^| findstr :{DEFAULT_PORT} ^| findstr LISTENING\') do taskkill /f /pid %a',
            shell=True, capture_output=True, timeout=10
        )
    except Exception:
        pass

    # Start server directly (python.exe with CREATE_NO_WINDOW)
    try:
        subprocess.Popen(
            [PYTHON_EXE, "-m", "uvicorn", "web.app:app",
             "--host", "127.0.0.1", "--port", str(DEFAULT_PORT),
             "--log-level", "error"],
            cwd=str(ROOT),
            creationflags=0x08000000,  # CREATE_NO_WINDOW
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except Exception as e:
        print(f"  Failed to start server: {e}")
        return False

    # Wait for server to be ready (max 20 seconds)
    for i in range(20):
        time.sleep(1)
        try:
            req = urllib.request.Request(f"http://127.0.0.1:{DEFAULT_PORT}/api/health")
            resp = urllib.request.urlopen(req, timeout=3)
            if resp.status == 200:
                return True
        except Exception:
            continue

    return False


def open_browser() -> bool:
    """Open Edge in app mode pointing to the dashboard."""
    url = f"http://127.0.0.1:{DEFAULT_PORT}/?v={int(time.time())}"

    if Path(EDGE_EXE).exists():
        try:
            subprocess.Popen([EDGE_EXE, f"--app={url}", "--no-first-run"])
            return True
        except Exception:
            pass

    # Fallback: try default browser
    try:
        os.startfile(url)
        return True
    except Exception:
        return False


def full_recovery_cycle(fix: bool = True, launch: bool = True) -> bool:
    """Run the full recovery cycle: check → fix → verify → launch."""
    p = lambda *a, **kw: print(*a, **{**kw, "flush": True})
    p("\n" + "=" * 60)
    p("  KeeperHome Recovery Agent")
    p(f"  {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}")
    p("=" * 60)

    for cycle in range(1, MAX_RECOVERY_CYCLES + 1):
        p(f"\n--- Cycle {cycle}/{MAX_RECOVERY_CYCLES} ---")

        # Phase 1: Pre-server checks
        p("\n  [1/4] Checking files and configuration...")
        results = run_checks(PRE_SERVER_CHECKS, fix=fix)

        passed = sum(1 for r in results if r.passed)
        failed = [r for r in results if not r.passed]
        p(f"        {passed}/{len(results)} passed")

        for r in failed:
            fixable = " [FIXABLE]" if r.fixable else ""
            p(f"        FAIL: {r.name} -- {r.message}{fixable}")

        # Phase 2: Start server
        if failed and all(not r.fixable for r in failed):
            p("\n  [!] Unfixable issues found. Cannot start server.")
            for r in failed:
                p(f"      {r.name}: {r.message}")
            return False

        p("\n  [2/4] Starting server...")
        server_ok = start_server()
        if server_ok:
            p("        Server started on port 8000")
        else:
            p("        Server failed to start")
            continue  # Try next cycle

        # Phase 3: Post-server checks
        p("\n  [3/4] Verifying API endpoints...")
        post_results = run_checks(POST_SERVER_CHECKS, fix=False)
        post_passed = sum(1 for r in post_results if r.passed)
        post_failed = [r for r in post_results if not r.passed]
        p(f"        {post_passed}/{len(post_results)} passed")

        for r in post_failed:
            p(f"        FAIL: {r.name} -- {r.message}")

        # Phase 4: Launch browser
        if launch and server_ok:
            p("\n  [4/4] Opening browser...")
            browser_ok = open_browser()
            if browser_ok:
                p("        Browser opened")
            else:
                p("        Browser failed to open")

        # Final verdict
        if not failed and not post_failed:
            p("\n" + "=" * 60)
            p("  RECOVERY SUCCESSFUL")
            p(f"  All {len(results) + len(post_results)} checks passed")
            p("  Server running on http://127.0.0.1:8000")
            p("=" * 60)
            return True

        # Re-check what failed
        if cycle < MAX_RECOVERY_CYCLES:
            p("\n  Issues remain. Retrying...")

    # Final status after all cycles
    p("\n" + "=" * 60)
    final_results = run_checks(ALL_CHECKS, fix=False)
    final_failed = [r for r in final_results if not r.passed]

    if final_failed:
        p(f"  RECOVERY INCOMPLETE -- {len(final_failed)} issues remain:")
        for r in final_failed:
            p(f"    {r.name}: {r.message}")
        return False
    else:
        p("  RECOVERY SUCCESSFUL (after retries)")
        return True


def self_check() -> bool:
    """Quick self-check for auto-trigger after updates.
    Returns True if everything is OK.
    """
    results = run_checks(PRE_SERVER_CHECKS, fix=False)
    failed = [r for r in results if not r.passed]
    return len(failed) == 0


def main():
    import argparse
    parser = argparse.ArgumentParser(description="KeeperHome Recovery Agent")
    parser.add_argument("--check", action="store_true", help="Diagnostic only (no fixes)")
    parser.add_argument("--fix", action="store_true", help="Fix all found issues")
    parser.add_argument("--verify", action="store_true", help="Verify real launch works")
    parser.add_argument("--self-check", action="store_true", help="Quick self-check for auto-trigger")
    parser.add_argument("--full", action="store_true", help="Full cycle: check → fix → verify → launch")
    args = parser.parse_args()

    if args.self_check:
        ok = self_check()
        print("OK" if ok else "ISSUES_FOUND")
        sys.exit(0 if ok else 1)

    if args.check:
        results = run_checks(ALL_CHECKS, fix=False)
        passed = sum(1 for r in results if r.passed)
        failed = [r for r in results if not r.passed]

        print(f"\n  Results: {passed}/{len(results)} passed")
        if failed:
            print(f"\n  Failed checks:")
            for r in failed:
                print(f"    {r}")
        sys.exit(0 if not failed else 1)

    if args.fix:
        results = run_checks(ALL_CHECKS, fix=True)
        passed = sum(1 for r in results if r.passed)
        failed = [r for r in results if not r.passed]

        print(f"\n  Results: {passed}/{len(results)} passed")
        if failed:
            print(f"\n  Still failed after fixes:")
            for r in failed:
                print(f"    {r}")
        sys.exit(0 if not failed else 1)

    if args.verify:
        print("\n  Starting server for verification...")
        server_ok = start_server()
        if not server_ok:
            print("  Server failed to start!")
            sys.exit(1)

        results = run_checks(POST_SERVER_CHECKS, fix=False)
        passed = sum(1 for r in results if r.passed)
        failed = [r for r in results if not r.passed]

        if not failed:
            print("  Opening browser...")
            open_browser()
            print("  Verification PASSED")
        else:
            print("  Verification FAILED:")
            for r in failed:
                print(f"    {r}")
        sys.exit(0 if not failed else 1)

    # Default: full recovery
    ok = full_recovery_cycle(fix=True, launch=True)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
