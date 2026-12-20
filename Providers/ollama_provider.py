from __future__ import annotations

from .base import BaseLLMProvider



class OllamaProvider(BaseLLMProvider):
    name = "ollama"

    def reply(self, message: str, history: list[dict[str, str]]) -> str:
        # Jab chaaho tab yahan apna Ollama code paste kar dena
        raise NotImplementedError("Paste Ollama call here")
