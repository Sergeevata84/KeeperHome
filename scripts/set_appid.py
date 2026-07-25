"""Set Windows AppUserModelID for proper taskbar behavior."""
import ctypes

APP_USER_MODEL_ID = "KeeperHome.Assistant.1"

try:
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_USER_MODEL_ID)
    print(f"AppUserModelID set: {APP_USER_MODEL_ID}")
except Exception as e:
    print(f"Failed: {e}")
