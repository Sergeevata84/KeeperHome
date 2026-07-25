from core.storage import save_dialog
from core.logging import get_logger

log = get_logger("memory")


MAX_CACHE_SIZE = 50


class Memory:
    def __init__(self):
        self._cache: list[tuple[str, str]] = []

    def save(self, text: str, response: str, module: str = "") -> None:
        self._cache.append((text, response))
        if len(self._cache) > MAX_CACHE_SIZE:
            self._cache = self._cache[-MAX_CACHE_SIZE:]
        try:
            save_dialog(text, response, module)
        except Exception as e:
            log.warning("Failed to save dialog: %s", e)

    def get_context(self) -> dict:
        history = self._cache[-5:]
        return {"history": history}

    def get_history(self) -> list[tuple[str, str]]:
        return self._cache
