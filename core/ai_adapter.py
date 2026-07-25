import os
import json
from typing import Any

from core.ai_providers.base import AIProvider
from core.ai_providers.dummy import DummyProvider


CONFIG_PATH = os.path.join(os.path.dirname(__file__), "..", "config", "ai.json")


def _load_config() -> dict[str, Any]:
    try:
        with open(CONFIG_PATH, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _save_config(cfg: dict[str, Any]) -> None:
    os.makedirs(os.path.dirname(CONFIG_PATH), exist_ok=True)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)


def _create_provider(config: dict[str, Any]) -> AIProvider:
    provider_name = config.get("provider", "offline")

    if provider_name == "ollama":
        try:
            from core.ai_providers.ollama import OllamaProvider
            return OllamaProvider(
                base_url=config.get("ollama_url", "http://localhost:11434"),
                model=config.get("ollama_model", "qwen2.5:3b"),
            )
        except Exception:
            return DummyProvider()

    if provider_name == "openai":
        try:
            from core.ai_providers.openai import OpenAIProvider
            return OpenAIProvider(
                api_key=config.get("openai_key", ""),
                model=config.get("openai_model", "gpt-4o-mini"),
            )
        except Exception:
            return DummyProvider()

    return DummyProvider()


class AIAdapter:
    def __init__(self, config: dict[str, Any] | None = None):
        self._config = config or _load_config()
        self._provider: AIProvider = _create_provider(self._config)

    @property
    def provider_name(self) -> str:
        return self._provider.name

    @property
    def is_ai_mode(self) -> bool:
        return self._provider.name != "offline"

    def switch_provider(self, provider_name: str, **params) -> None:
        self._config["provider"] = provider_name
        self._config.update(params)
        _save_config(self._config)
        self._provider = _create_provider(self._config)

    def enhance(
        self,
        user_input: str,
        module_response: str,
        module_name: str,
        context: dict | None = None,
    ) -> str:
        return self._provider.enhance(
            user_input=user_input,
            module_response=module_response,
            module_name=module_name,
            context=context,
        )
