from __future__ import annotations

from collections.abc import Callable
from typing import Any

from PyQt6.QtCore import QObject, pyqtSignal

from states import Mood


class SamyBridge(QObject):
    """Thread-safe signal bridge for connecting STT/TTS/LLM/vision to Samy UI."""

    mood_changed: Any = pyqtSignal(str)  # type: ignore[call-arg]
    speak_toggled: Any = pyqtSignal(bool)  # type: ignore[call-arg]
    reaction_triggered: Any = pyqtSignal(str)  # type: ignore[call-arg]
    transcript_updated: Any = pyqtSignal(str, str)  # type: ignore[call-arg]
    error_occurred: Any = pyqtSignal(str)  # type: ignore[call-arg]

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__()
        if parent is not None:
            self.setParent(parent)  # type: ignore[arg-type]
        self._valid_moods: frozenset[str] = frozenset(m.value for m in Mood)

    def set_state(self, mood_name: str) -> None:
        normalized = mood_name.strip().lower()
        if normalized in self._valid_moods:
            self.mood_changed.emit(normalized)
        else:
            self.error_occurred.emit(f"Unknown mood ignored: {mood_name}")

    def speak_pulse(self, speaking: bool) -> None:
        self.speak_toggled.emit(bool(speaking))

    def trigger_reaction(self, mood_name: str) -> None:
        normalized = mood_name.strip().lower()
        if normalized in self._valid_moods:
            self.reaction_triggered.emit(normalized)
        else:
            self.error_occurred.emit(f"Unknown reaction ignored: {mood_name}")

    def push_transcript(self, speaker: str, text: str) -> None:
        cleaned = text.strip()
        if cleaned:
            self.transcript_updated.emit(speaker.strip().lower(), cleaned)

    def push_error(self, message: str) -> None:
        cleaned = message.strip()
        if cleaned:
            self.error_occurred.emit(cleaned)

    def bind_ui(
        self,
        on_mood: Callable[[str], None],
        on_speak: Callable[[bool], None],
        on_reaction: Callable[[str], None],
    ) -> None:
        self.mood_changed.connect(on_mood)
        self.speak_toggled.connect(on_speak)
        self.reaction_triggered.connect(on_reaction)