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


class OpenAIProvider(AIProvider):
    def __init__(self, api_key: str = "", model: str = "gpt-4o-mini", api_url: str = ""):
        self.api_key = api_key
        self.model = model
        self.api_url = api_url or "https://api.openai.com/v1"

    @property
    def name(self) -> str:
        return f"openai:{self.model}"

    def is_available(self) -> bool:
        return bool(self.api_key)

    def _build_messages(self, user_input: str, module_response: str, module_name: str) -> list[dict]:
        prompt = SYSTEM_PROMPT.format(
            user_input=user_input,
            module_response=module_response,
            module_name=module_name,
        )
        persona = get_module_persona(module_name)
        if persona:
            prompt = f"{persona}\n\n{prompt}"
        return [
            {"role": "system", "content": prompt},
            {"role": "user", "content": user_input},
        ]

    def enhance(
        self,
        user_input: str,
        module_response: str,
        module_name: str,
        context: dict | None = None,
    ) -> str:
        if not module_response.strip() or not self.api_key:
            return module_response

        messages = self._build_messages(user_input, module_response, module_name)

        try:
            payload = json.dumps({
                "model": self.model,
                "messages": messages,
                "temperature": 0.7,
                "max_tokens": 512,
            }).encode("utf-8")

            req = urllib.request.Request(
                f"{self.api_url}/chat/completions",
                data=payload,
                method="POST",
            )
            req.add_header("Content-Type", "application/json")
            req.add_header("Authorization", f"Bearer {self.api_key}")

            with urllib.request.urlopen(req, timeout=30) as resp:
                result = json.loads(resp.read().decode("utf-8"))
                choice = result.get("choices", [{}])[0]
                return choice.get("message", {}).get("content", module_response).strip()

        except Exception:
            return module_response
