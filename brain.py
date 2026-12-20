from __future__ import annotations

import os
import re
from typing import Any


MOOD_TAG_RE = re.compile(r"\[mood:([a-zA-Z0-9_-]+)\]", re.IGNORECASE)
VALID_MOODS = {
    "idle",
    "happy",
    "laugh",
    "cry",
    "angry",
    "speak",
    "think",
    "shock",
    "sleep",
    "hit",
}


class SamyBrain:
    """Switches across configured providers (gemini, groq, ollama) with history."""

    def __init__(self, providers: list[Any] | None = None) -> None:
        self.history: list[dict[str, str]] = []
        self.providers = providers if providers is not None else self._load_default_providers()

    @staticmethod
    def _import_provider(name: str) -> Any:
        modules_and_classes = {
            "gemini": (("Providers.gemini_provider", "providers.gemini_provider"), "GeminiProvider"),
            "groq": (("Providers.groq_provider", "providers.groq_provider"), "GroqProvider"),
            "ollama": (("Providers.ollama_provider", "providers.ollama_provider"), "OllamaProvider"),
        }
        entry = modules_and_classes.get(name)
        if not entry:
            return None
        module_names, class_name = entry
        for mod_name in module_names:
            try:
                module = __import__(mod_name, fromlist=[class_name])
                cls = getattr(module, class_name, None)
                if cls is not None:
                    return cls()
            except Exception:
                continue
        return None

    def _load_default_providers(self) -> list[Any]:
        order = [
            p.strip().lower()
            for p in os.getenv("SAMY_LLM_ORDER", "gemini,groq,ollama").split(",")
            if p.strip()
        ]
        loaded: list[Any] = []
        for name in order:
            provider = self._import_provider(name)
            if provider is not None:
                loaded.append(provider)
        return loaded

    def ask(self, message: str) -> tuple[str, str]:
        cleaned = message.strip()
        if not cleaned:
            return "", "idle"

        last_error: Exception | None = None
        for provider in self.providers:
            try:
                raw = provider.reply(cleaned, self.history[-8:])
                if isinstance(raw, tuple) and len(raw) == 2:
                    raw_text, explicit_mood = str(raw[0]).strip(), str(raw[1]).strip().lower()
                else:
                    raw_text, explicit_mood = str(raw).strip(), ""

                if raw_text:
                    match = MOOD_TAG_RE.search(raw_text)
                    tagged_mood = match.group(1).lower() if match else ""
                    mood = (
                        explicit_mood
                        if explicit_mood in VALID_MOODS
                        else (tagged_mood if tagged_mood in VALID_MOODS else "speak")
                    )
                    clean_text = MOOD_TAG_RE.sub("", raw_text).strip()

                    self.history.append({"role": "user", "content": cleaned})
                    self.history.append({"role": "assistant", "content": clean_text})
                    self.history = self.history[-12:]
                    return clean_text, mood
            except Exception as exc:
                last_error = exc
                continue

        if last_error:
            raise RuntimeError(f"All LLM providers failed: {last_error}") from last_error
        raise RuntimeError("No LLM providers configured.")