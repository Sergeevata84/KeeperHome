from core.ai_providers.base import AIProvider


class DummyProvider(AIProvider):
    @property
    def name(self) -> str:
        return "offline"

    def is_available(self) -> bool:
        return True

    def enhance(
        self,
        user_input: str,
        module_response: str,
        module_name: str,
        context: dict | None = None,
    ) -> str:
        return module_response
