from __future__ import annotations

from .base import BaseLLMProvider



class GroqProvider(BaseLLMProvider):
    name = "groq"

    def reply(self, message: str, history: list[dict[str, str]]) -> str:
        # Jab chaaho tab yahan apna Groq code paste kar dena
        raise NotImplementedError("Paste Groq SDK call here")
