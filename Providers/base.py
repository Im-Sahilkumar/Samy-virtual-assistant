from __future__ import annotations

from abc import ABC, abstractmethod


class BaseLLMProvider(ABC):
    name: str = "base"

    @abstractmethod
    def reply(self, message: str, history: list[dict[str, str]]) -> str:
        """Return plain text response (optionally with [mood:happy])."""
        raise NotImplementedError
