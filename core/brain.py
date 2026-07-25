from core.router import Router
from core.memory import Memory
from core.ai_adapter import AIAdapter
from core.context import build_rich_context
from core.logging import get_logger

log = get_logger("brain")


class Brain:
    def __init__(self, ai_adapter: AIAdapter | None = None):
        self.memory = Memory()
        self.router = Router()
        self.ai_adapter = ai_adapter or AIAdapter()

    @property
    def ai_mode(self) -> bool:
        return self.ai_adapter.is_ai_mode

    def process(self, text: str, module_hint: str | None = None):
        context = self.memory.get_context()

        context["history"] = self.memory.get_history()

        try:
            from core.storage import get_routine_context
            context["routine"] = get_routine_context()
        except Exception as e:
            log.warning("Failed to get routine context: %s", e)
            context["routine"] = {}

        context = build_rich_context(context)

        if module_hint:
            context["current_module"] = module_hint

        module, module_name = self.router.route(text)

        if module_hint:
            hint_module, hint_name = self.router.route(module_hint)
            if hint_name != "dashboard":
                module, module_name = hint_module, hint_name

        response = module.handle(text, context)

        response = self.ai_adapter.enhance(
            user_input=text,
            module_response=response,
            module_name=module_name,
            context=context,
        )

        self.memory.save(text, response, module_name)

        return response
