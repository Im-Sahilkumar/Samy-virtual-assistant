from __future__ import annotations

import os

from google import genai  # type: ignore[import-not-found]

from .base import BaseLLMProvider


class GeminiProvider(BaseLLMProvider):
    name = "gemini"

    def __init__(self, model: str = "gemini-3.5-flash-lite") -> None:
        self.model = model

    def reply(self, message: str, history: list[dict[str, str]]) -> str:
        api_key = os.getenv("GEMINI_API_KEY", "").strip()
        if not api_key:
            raise RuntimeError("GEMINI_API_KEY missing")

        client = genai.Client(api_key=api_key)
        transcript = "\n".join(f"{h['role']}: {h['content']}" for h in history[-6:])
        prompt = (
            "You are Samy, a short, friendly desktop assistant. "
            "End with one mood tag like [mood:happy] or [mood:think].\n"
            f"{transcript}\nuser: {message}"
        )
        res = client.models.generate_content(model=self.model, contents=prompt)
        return (res.text or "").strip()
