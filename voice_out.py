from __future__ import annotations

import queue
import threading
from typing import TYPE_CHECKING, Any

try:
    import pyttsx3  # type: ignore[import-not-found]
except Exception:
    pyttsx3 = None  # type: ignore[assignment]

if TYPE_CHECKING:
    from bridge import SamyBridge


class VoiceOut:
    """Thread-safe TTS output wired to SamyBridge."""

    def __init__(
        self,
        bridge: SamyBridge,
        rate: int = 175,
        voice_index: int | None = None,
    ) -> None:
        self.bridge = bridge
        self.rate = rate
        self.voice_index = voice_index
        self._queue: queue.Queue[tuple[str, str] | None] = queue.Queue()
        self._stop_event = threading.Event()
        self._io_lock = threading.Lock()
        self._worker = threading.Thread(target=self._run_loop, name="SamyVoiceOut", daemon=True)
        self._worker.start()

    def say(self, text: str, mood: str = "speak") -> None:
        cleaned = text.strip()
        if not cleaned or self._stop_event.is_set():
            return
        self._queue.put((cleaned, mood.strip().lower() or "speak"))

    def shutdown(self, timeout: float = 1.5) -> None:
        if self._stop_event.is_set():
            return
        self._stop_event.set()
        self._queue.put(None)
        if self._worker.is_alive():
            self._worker.join(timeout=timeout)

    def _create_engine(self) -> Any:
        if pyttsx3 is None:
            return None
        try:
            engine = pyttsx3.init(driverName="sapi5")
        except Exception:
            engine = pyttsx3.init()

        engine.setProperty("rate", self.rate)
        if self.voice_index is not None:
            raw_voices = engine.getProperty("voices")
            voices: list[Any] = (
                list(raw_voices)
                if isinstance(raw_voices, (list, tuple))
                else []
            )
            if 0 <= self.voice_index < len(voices):
                voice_id = getattr(voices[self.voice_index], "id", None)
                if voice_id:
                    engine.setProperty("voice", voice_id)
        return engine

    def _run_loop(self) -> None:
        while True:
            item = self._queue.get()
            if item is None:
                break

            text, mood = item
            if pyttsx3 is None:
                self.bridge.push_error("pyttsx3 installed nahi hai; pip install pyttsx3 chalao.")
                continue

            self.bridge.speak_pulse(True)
            self.bridge.set_state(mood if mood else "speak")

            engine: Any = None
            try:
                with self._io_lock:
                    engine = self._create_engine()
                    if engine is None:
                        self.bridge.push_error("TTS engine initialize nahi ho saka.")
                        continue
                    engine.say(text)
                    engine.runAndWait()
            except Exception as exc:
                self.bridge.push_error(f"TTS error: {exc}")
            finally:
                if engine is not None:
                    try:
                        engine.stop()
                    except Exception:
                        pass
                self.bridge.speak_pulse(False)
                self.bridge.set_state("idle")