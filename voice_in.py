from __future__ import annotations

import io
import threading
import wave
from typing import TYPE_CHECKING, Any

from PyQt6.QtCore import QThread

try:
    import speech_recognition as sr  # type: ignore[import-not-found]
except Exception:
    sr = None  # type: ignore[assignment]

try:
    import sounddevice as sd  # type: ignore[import-not-found]
    import numpy as np  # type: ignore[import-not-found]
except Exception:
    sd = None  # type: ignore[assignment]
    np = None  # type: ignore[assignment]

if TYPE_CHECKING:
    from bridge import SamyBridge


class VoiceListener(QThread):
    """Background microphone listener wired to SamyBridge."""

    def __init__(
        self,
        bridge: SamyBridge,
        on_text: Any,
        language: str = "en-IN",
        sample_rate: int = 16000,
        record_seconds: float = 5.0,
    ) -> None:
        super().__init__()
        self.bridge = bridge
        self.on_text = on_text
        self.language = language
        self.sample_rate = sample_rate
        self.record_seconds = record_seconds
        self._stop_event = threading.Event()

    def stop(self, timeout_ms: int = 1500) -> None:
        self._stop_event.set()
        if self.isRunning():
            self.wait(timeout_ms)

    def _record_with_sounddevice(self) -> Any:
        if sr is None or sd is None or np is None:
            raise RuntimeError("sounddevice/numpy/SpeechRecognition available nahi hai.")

        self.bridge.set_state("think")
        frames = int(self.sample_rate * self.record_seconds)
        recording = sd.rec(
            frames,
            samplerate=self.sample_rate,
            channels=1,
            dtype="int16",
        )
        sd.wait()
        if self._stop_event.is_set():
            return None

        pcm_bytes = recording.tobytes()
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(self.sample_rate)
            wf.writeframes(pcm_bytes)

        buf.seek(0)
        recognizer = sr.Recognizer()
        with sr.AudioFile(buf) as source:
            return recognizer.record(source)

    def run(self) -> None:
        if sr is None:
            self.bridge.push_error("SpeechRecognition installed nahi hai.")
            self.bridge.set_state("idle")
            return

        recognizer = sr.Recognizer()
        try:
            if sd is not None and np is not None:
                audio = self._record_with_sounddevice()
            else:
                with sr.Microphone() as source:
                    recognizer.adjust_for_ambient_noise(source, duration=0.5)
                    self.bridge.set_state("think")
                    audio = recognizer.listen(source, timeout=5.0, phrase_time_limit=7.0)

            if self._stop_event.is_set() or audio is None:
                self.bridge.set_state("idle")
                return

            text = recognizer.recognize_google(audio, language=self.language)  # type: ignore[attr-defined]
            cleaned = str(text).strip()
            if cleaned:
                self.bridge.push_transcript("user", cleaned)
                if callable(self.on_text):
                    self.on_text(cleaned)
            else:
                self.bridge.set_state("idle")
        except Exception as exc:
            self.bridge.push_error(f"Mic error: {exc}")
            self.bridge.set_state("idle")