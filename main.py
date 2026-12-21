from __future__ import annotations

import random
import re
import sys
import time
import traceback
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from PyQt6.QtCore import QPointF, QRectF, Qt, QTimer
from PyQt6.QtGui import QAction, QCursor, QMouseEvent, QPainter
from PyQt6.QtWidgets import QApplication, QInputDialog, QMenu, QWidget

from audio_fx import AudioFX
from bridge import SamyBridge
from renderer import SamyRenderer
from states import MOOD_HOTKEYS, MOOD_STYLES, Mood

MOOD_TAG_RE = re.compile(r"\[mood:([a-zA-Z0-9_-]+)\]", re.IGNORECASE)


def _install_excepthook() -> None:
    def _hook(exc_type, exc_value, exc_tb) -> None:
        traceback.print_exception(exc_type, exc_value, exc_tb)

    sys.excepthook = _hook


def _try_load_voice(bridge: SamyBridge) -> Any | None:
    try:
        from voice_out import VoiceOut

        return VoiceOut(bridge)
    except Exception as exc:
        print(f"[main] VoiceOut unavailable: {exc}")
        return None


def _try_load_brain() -> Any | None:
    try:
        from brain import SamyBrain

        return SamyBrain()
    except Exception as exc:
        print(f"[main] SamyBrain unavailable: {exc}")
        return None


def _try_load_vision(bridge: SamyBridge) -> Any | None:
    try:
        from vision import HandWaveSensor

        return HandWaveSensor(bridge)
    except Exception as exc:
        print(f"[main] Vision unavailable: {exc}")
        return None


class SamyWidget(QWidget):
    def __init__(
        self,
        bridge: SamyBridge | None = None,
        voice: Any | None = None,
        brain: Any | None = None,
        vision: Any | None = None,
        auto_react_seconds: float = 45.0,
    ) -> None:
        super().__init__()
        self.setWindowTitle("Samy — Virtual EMO")
        self.resize(340, 230)
        self.move(140, 120)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
        )

        self.mood = Mood.IDLE
        self.speaking = False
        self.renderer = SamyRenderer()
        self.audio = AudioFX(enabled=True)
        self.bridge = bridge or SamyBridge()
        self.voice = voice
        self.brain = brain
        self.vision = vision
        self.listener: Any | None = None

        self._drag_offset = None
        self._last_pat_x = None
        self._pat_reversal_count = 0
        self._last_pat_time = 0.0

        self._toast_text = "Samy Ready"
        self._toast_alpha = 1.0
        self._revert_deadline: float | None = None
        self._last_activity = time.monotonic()

        self.bridge.bind_ui(
            on_mood=self.set_mood_by_name,
            on_speak=self.set_speaking,
            on_reaction=self.trigger_reaction,
        )
        if hasattr(self.bridge, "error_occurred"):
            self.bridge.error_occurred.connect(self._on_bridge_error)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(16)  # ~120 FPS

        self.auto_timer = QTimer(self)
        self.auto_timer.timeout.connect(self._auto_reaction)
        if auto_react_seconds > 0:
            self.auto_timer.start(int(auto_react_seconds * 1000))

    def _on_bridge_error(self, msg: str) -> None:
        print(f"[Bridge] {msg}")

    def set_vision(self, sensor: Any | None, auto_start: bool = False) -> None:
        self.stop_vision()
        self.vision = sensor
        if auto_start and self.vision is not None:
            self.toggle_vision(True)

    def toggle_vision(self, enabled: bool) -> None:
        if enabled:
            if self.vision is None:
                self.vision = _try_load_vision(self.bridge)
            if self.vision is not None and not self.vision.isRunning():
                self.vision.start()
        else:
            self.stop_vision()

    def stop_vision(self) -> None:
        if self.vision is not None and hasattr(self.vision, "stop"):
            try:
                self.vision.stop()
            except Exception:
                pass

    def listen_and_ask(self) -> None:
        if self.listener is not None and self.listener.isRunning():
            return
        try:
            from voice_in import VoiceListener
        except Exception as exc:
            print(f"[main] VoiceListener unavailable: {exc}")
            return

        self.listener = VoiceListener(self.bridge, on_text=self.ask_samy)
        self.listener.start()

    def stop_listener(self) -> None:
        if self.listener is not None and hasattr(self.listener, "stop"):
            try:
                self.listener.stop()
            except Exception:
                pass

    def set_mood_by_name(self, name: str) -> None:
        normalized = name.strip().lower()
        try:
            self.set_mood(Mood(normalized))
        except ValueError:
            play_fx = getattr(self.audio, "play_mood", None) or getattr(self.audio, "play_emote", None)
            if callable(play_fx):
                play_fx(normalized)

    def set_mood(self, mood: Mood) -> None:
        self.mood = mood
        self._last_activity = time.monotonic()
        style = MOOD_STYLES[mood]
        self._toast_text = style.label
        self._toast_alpha = 1.0

        try:
            play_fx = getattr(self.audio, "play_emote", None) or getattr(self.audio, "play_mood", None)
            if callable(play_fx):
                play_fx(mood.value)
        except Exception as exc:
            print(f"[AudioFX] {exc}")

        center = self.rect().center()
        if mood == Mood.HIT:
            self.renderer.particles.spawn_burst("star", center.x(), center.y(), count=10, color="#FFD600")
        elif mood == Mood.HAPPY:
            self.renderer.particles.spawn_burst("heart", center.x(), center.y() - 20, count=6, color="#FF4D8D")

        if style.auto_revert_seconds:
            self._revert_deadline = time.monotonic() + style.auto_revert_seconds
        elif mood == Mood.ANGRY:
            self._revert_deadline = time.monotonic() + 3.0
        else:
            self._revert_deadline = None

    def set_speaking(self, active: bool) -> None:
        self.speaking = active
        if active and self.mood == Mood.IDLE:
            self.set_mood(Mood.SPEAK)
        elif not active and self.mood == Mood.SPEAK:
            self.set_mood(Mood.IDLE)

    def trigger_reaction(self, mood_name: str) -> None:
        self.set_mood_by_name(mood_name)
        self._revert_deadline = time.monotonic() + 2.5

    def speak_text(self, text: str, mood: str | None = None) -> None:
        match = MOOD_TAG_RE.search(text)
        detected_mood = mood or (match.group(1).lower() if match else None)
        cleaned = MOOD_TAG_RE.sub("", text).strip()

        if detected_mood:
            self.set_mood_by_name(detected_mood)
        if not cleaned:
            return

        if self.voice is not None and hasattr(self.voice, "say"):
            try:
                self.voice.say(cleaned, mood=detected_mood or self.mood.value)
            except Exception as exc:
                print(f"[VoiceOut] {exc}")
                self.set_speaking(False)

    def ask_samy(self, prompt: str) -> str:
        if self.brain is None or not hasattr(self.brain, "ask"):
            return ""
        self.set_mood(Mood.THINK)
        try:
            result = self.brain.ask(prompt)
        except Exception as exc:
            print(f"[Brain] {exc}")
            self.set_mood(Mood.IDLE)
            return ""

        if isinstance(result, tuple) and len(result) == 2:
            text, mood = result
            self.speak_text(str(text), mood=str(mood) if mood else None)
            return str(text)

        raw = str(result)
        self.speak_text(raw)
        return raw

    def _prompt_chat_dialog(self) -> None:
        text, ok = QInputDialog.getText(self, "Ask Samy", "Bol ya likh bhai:")
        if ok and text.strip():
            self.ask_samy(text.strip())

    def _auto_reaction(self) -> None:
        if self.speaking or self.mood != Mood.IDLE:
            return
        if time.monotonic() - self._last_activity < 25.0:
            return

        candidates = [
            m
            for m in (
                getattr(Mood, "HAPPY", None),
                getattr(Mood, "THINK", None),
                getattr(Mood, "IDLE", None),
            )
            if m is not None
        ]
        if not candidates:
            return

        choice = random.choice(candidates)
        if choice != Mood.IDLE:
            self.trigger_reaction(choice.value)

    def _tick(self) -> None:
        dt = 1.0 / 60.0
        now = time.monotonic()

        if self._revert_deadline and now >= self._revert_deadline:
            next_m = MOOD_STYLES[self.mood].next_mood
            if next_m is None or next_m == self.mood:
                next_m = Mood.IDLE
            self._revert_deadline = None
            self.set_mood(next_m)

        if self._toast_alpha > 0:
            self._toast_alpha = max(0.0, self._toast_alpha - dt * 0.45)

        cursor_local = self.mapFromGlobal(QCursor.pos())
        offset = QPointF(cursor_local.x() - self.width() / 2.0, cursor_local.y() - self.height() / 2.0)
        self.renderer.update(dt, self.mood, offset, self.speaking)
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        self.renderer.paint(
            painter,
            QRectF(self.rect()),
            self.mood,
            self._toast_text,
            self._toast_alpha,
            self.speaking,
        )

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
        elif event.button() == Qt.MouseButton.RightButton:
            self._show_context_menu(event.globalPosition().toPoint())

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._drag_offset is not None and (event.buttons() & Qt.MouseButton.LeftButton):
            self.move(event.globalPosition().toPoint() - self._drag_offset)
            return

        pos = event.position()
        if pos.y() < self.height() * 0.45:
            now = time.monotonic()
            if self._last_pat_x is not None and abs(pos.x() - self._last_pat_x) > 22:
                self._pat_reversal_count += 1
                self._last_pat_time = now
                if self._pat_reversal_count >= 5:
                    self._pat_reversal_count = 0
                    self.set_mood(Mood.HAPPY)
                    self._revert_deadline = now + 2.2
            elif now - self._last_pat_time > 0.8:
                self._pat_reversal_count = 0
            self._last_pat_x = pos.x()

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.set_mood(Mood.HIT)

    def keyPressEvent(self, event) -> None:
        key = event.text()
        if key in MOOD_HOTKEYS:
            self.set_mood(MOOD_HOTKEYS[key])
        elif event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self._prompt_chat_dialog()
        elif event.key() == Qt.Key.Key_Escape:
            self.close()

    def _show_context_menu(self, global_pos) -> None:
        menu = QMenu(self)

        ask_act = QAction("Ask Samy (Chat + Voice)", self)
        ask_act.triggered.connect(self._prompt_chat_dialog)
        menu.addAction(ask_act)

        mic_act = QAction("Listen Mic (Voice Chat)", self)
        mic_act.triggered.connect(self.listen_and_ask)
        menu.addAction(mic_act)

        test_voice_act = QAction("Test Voice", self)
        test_voice_act.triggered.connect(lambda: self.speak_text("Samy ready hai bhai!", "happy"))
        menu.addAction(test_voice_act)

        menu.addSeparator()
        for m in Mood:
            act = QAction(f"Mood: {MOOD_STYLES[m].label}", self)
            act.triggered.connect(lambda checked=False, mood=m: self.set_mood(mood))
            menu.addAction(act)

        menu.addSeparator()
        top_act = QAction("Always on Top", self)
        top_act.setCheckable(True)
        top_act.setChecked(bool(self.windowFlags() & Qt.WindowType.WindowStaysOnTopHint))
        top_act.triggered.connect(self._toggle_topmost)
        menu.addAction(top_act)

        audio_act = QAction("Sound FX", self)
        audio_act.setCheckable(True)
        audio_act.setChecked(self.audio.enabled)
        audio_act.triggered.connect(lambda checked: setattr(self.audio, "enabled", checked))
        menu.addAction(audio_act)

        vision_running = bool(self.vision is not None and self.vision.isRunning())
        vision_act = QAction("Camera Hand Sensor", self)
        vision_act.setCheckable(True)
        vision_act.setChecked(vision_running)
        vision_act.triggered.connect(self.toggle_vision)
        menu.addAction(vision_act)

        menu.addSeparator()
        quit_act = QAction("Quit Samy", self)
        quit_act.triggered.connect(self.close)
        menu.addAction(quit_act)

        menu.exec(global_pos)

    def _toggle_topmost(self, enabled: bool) -> None:
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, enabled)
        self.show()
        self.raise_()

    def closeEvent(self, event) -> None:
        self.stop_listener()
        self.stop_vision()
        if self.voice is not None and hasattr(self.voice, "shutdown"):
            try:
                self.voice.shutdown()
            except Exception:
                pass
        super().closeEvent(event)


def main() -> None:
    _install_excepthook()
    env_path = Path(__file__).resolve().parent / ".env"
    load_dotenv(env_path, override=True)

    app = QApplication(sys.argv)
    bridge = SamyBridge()
    voice = _try_load_voice(bridge)
    brain = _try_load_brain()
    vision = _try_load_vision(bridge)

    widget = SamyWidget(bridge=bridge, voice=voice, brain=brain, vision=vision)
    widget.show()
    widget.raise_()
    widget.activateWindow()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()