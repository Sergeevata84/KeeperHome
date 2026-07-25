"""Conversation memory — injects recent dialog history into context."""
from typing import Any
from core.storage import get_recent_dialog


def get_conversation_context(limit: int = 5) -> str:
    """Format recent dialog as a readable conversation snippet."""
    rows = get_recent_dialog(limit)
    if not rows:
        return ""
    lines = []
    for r in reversed(rows):
        user = r["user_input"].strip()
        bot = r["response"].strip()
        module = r.get("module", "")
        lines.append(f'Пользователь: {user}')
        lines.append(f'Вы ({module}): {bot}')
    return "\n".join(lines)


def inject_conversation_history(context: dict[str, Any]) -> dict[str, Any]:
    """Add conversation history to the context dict."""
    context["conversation_history"] = get_conversation_context(6)
    return context
