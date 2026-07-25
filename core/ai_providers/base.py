from abc import ABC, abstractmethod


class AIProvider(ABC):
    @abstractmethod
    def enhance(
        self,
        user_input: str,
        module_response: str,
        module_name: str,
        context: dict | None = None,
    ) -> str:
        pass

    @abstractmethod
    def is_available(self) -> bool:
        pass

    @property
    @abstractmethod
    def name(self) -> str:
        pass
