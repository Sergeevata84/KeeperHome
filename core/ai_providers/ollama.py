import json
import urllib.request
import urllib.error

from core.ai_providers.base import AIProvider
from core.module_contexts import get_module_persona


SYSTEM_PROMPT = (
    "Ты — Хранитель дома, семейный ассистент. Отвечай кратко и по делу.\n\n"
    "Пользователь сказал: \"{user_input}\"\n"
    "Модуль \"{module_name}\" ответил: \"{module_response}\"\n\n"
    "Правила:\n"
    "1. Если модуль вернул данные (рецепты, списки, планы) — оставь их, "
    "но сделай ответ живым и естественным.\n"
    "2. Если модуль вернул заглушку (\"в разработке\") — предложи "
    "альтернативу из того, что уже умеешь.\n"
    "3. Если пользователь просто общается — поддержи диалог.\n"
    "4. Не выдумывай факты. Не меняй данные, которые вернул модуль.\n"
    "5. Отвечай на том же языке, что и пользователь."
)


class OllamaProvider(AIProvider):
    def __init__(self, base_url: str = "http://localhost:11434", model: str = "qwen2.5:3b"):
        self.base_url = base_url.rstrip("/")
        self.model = model

    @property
    def name(self) -> str:
        return f"ollama:{self.model}"

    def is_available(self) -> bool:
        try:
            req = urllib.request.Request(
                f"{self.base_url}/api/tags",
                method="GET",
            )
            with urllib.request.urlopen(req, timeout=3) as resp:
                return resp.status == 200
        except Exception:
            return False

    def _build_prompt(self, user_input: str, module_response: str, module_name: str, context: dict | None = None) -> str:
        prompt = SYSTEM_PROMPT.format(
            user_input=user_input,
            module_response=module_response,
            module_name=module_name,
        )
        persona = get_module_persona(module_name)
        if persona:
            prompt = f"{persona}\n\n{prompt}"
        return prompt

    def enhance(
        self,
        user_input: str,
        module_response: str,
        module_name: str,
        context: dict | None = None,
    ) -> str:
        if not module_response.strip():
            return module_response

        prompt = self._build_prompt(user_input, module_response, module_name, context)

        try:
            payload = json.dumps({
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.7,
                    "num_predict": 512,
                },
            }).encode("utf-8")

            req = urllib.request.Request(
                f"{self.base_url}/api/generate",
                data=payload,
                method="POST",
            )
            req.add_header("Content-Type", "application/json")

            with urllib.request.urlopen(req, timeout=30) as resp:
                result = json.loads(resp.read().decode("utf-8"))
                return result.get("response", module_response).strip()

        except Exception:
            return module_response
