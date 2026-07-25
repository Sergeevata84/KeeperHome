"""KeeperHome Launcher v3.0
Complete rebuild of the launch system.

Chain: launcher.cmd -> pythonw.exe -> launch.py -> uvicorn -> Edge
"""
import os
import sys
import time
import subprocess
import socket
import urllib.request
import shutil
import json

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_PORT = 8000
MAX_PORT_TRIES = 10
HEALTH_TIMEOUT = 30

try:
    import ctypes
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("KeeperHome.Assistant.1")
except Exception:
    pass


def find_python():
    """Find a working python.exe. Returns path string."""
    # 1. Try shutil.which (checks PATH)
    for name in ("python.exe", "pythonw.exe"):
        p = shutil.which(name)
        if p:
            return p
    # 2. Try known install locations
    local = os.environ.get("LOCALAPPDATA", "")
    for ver in ("Python313", "Python314", "Python312", "Python311"):
        p = os.path.join(local, "Programs", "Python", ver, "python.exe")
        if os.path.isfile(p):
            return p
    # 3. Fallback
    return sys.executable


def port_in_use(port):
    """Check if port is in use."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(1)
        result = s.connect_ex(("127.0.0.1", port))
        s.close()
        return result == 0
    except Exception:
        return False


def server_responding(port):
    """Check if our server is healthy."""
    try:
        req = urllib.request.Request(f"http://127.0.0.1:{port}/api/health")
        with urllib.request.urlopen(req, timeout=2) as r:
            return r.status == 200
    except Exception:
        return False


def find_free_port():
    """Find a port we can use. Prefer 8000."""
    if not port_in_use(DEFAULT_PORT):
        return DEFAULT_PORT
    # Port 8000 in use - check if it's OUR server
    if server_responding(DEFAULT_PORT):
        return DEFAULT_PORT
    # Someone else on 8000, try others
    for port in range(DEFAULT_PORT + 1, DEFAULT_PORT + MAX_PORT_TRIES):
        if not port_in_use(port):
            return port
    return DEFAULT_PORT


def wait_for_server(port, timeout=HEALTH_TIMEOUT):
    """Poll until server responds, up to timeout seconds."""
    for _ in range(timeout):
        if server_responding(port):
            return True
        time.sleep(1)
    return False


def find_browser():
    """Find Edge or Chrome executable path."""
    candidates = [
        os.path.join(os.environ.get("ProgramFiles(x86)", ""), "Microsoft", "Edge", "Application", "msedge.exe"),
        os.path.join(os.environ.get("ProgramFiles", ""), "Microsoft", "Edge", "Application", "msedge.exe"),
        os.path.join(os.environ.get("LOCALAPPDATA", ""), "Google", "Chrome", "Application", "chrome.exe"),
        os.path.join(os.environ.get("ProgramFiles", ""), "Google", "Chrome", "Application", "chrome.exe"),
    ]
    for p in candidates:
        if p and os.path.isfile(p):
            return p
    return None


def open_browser(port):
    """Open the app in browser. No creationflags - they break Edge."""
    browser = find_browser()
    ts = int(time.time())
    url = f"http://127.0.0.1:{port}/?v={ts}"

    if browser:
        subprocess.Popen([browser, f"--app={url}", "--no-first-run"])
    else:
        os.startfile(url)


def ensure_dirs():
    """Create required directories."""
    for d in ("memory", "config", "docs/generated", "web/static", "backups"):
        os.makedirs(os.path.join(ROOT, d), exist_ok=True)


def ensure_configs():
    """Create config files if missing."""
    cfg_app = os.path.join(ROOT, "config", "app.json")
    if not os.path.isfile(cfg_app):
        with open(cfg_app, "w", encoding="utf-8") as f:
            json.dump({"app_name": "KeeperHome", "version": "1.0.0", "db_path": "memory/keeper.db"}, f, indent=2)


def start_server(port):
    """Start uvicorn in background."""
    py = find_python()
    subprocess.Popen(
        [py, "-m", "uvicorn", "web.app:app",
         "--host", "127.0.0.1", "--port", str(port),
         "--log-level", "error"],
        cwd=ROOT,
        creationflags=0x08000000,  # CREATE_NO_WINDOW
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def main():
    os.chdir(ROOT)
    ensure_dirs()
    ensure_configs()

    # Determine port
    port = find_free_port()

    # Start server if needed
    if not server_responding(port):
        start_server(port)
        if not wait_for_server(port):
            return

    # Open browser
    open_browser(port)


if __name__ == "__main__":
    main()
