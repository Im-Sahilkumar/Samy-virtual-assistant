from __future__ import annotations

import time
from typing import TYPE_CHECKING, Any

from PyQt6.QtCore import QThread

try:
    import cv2  # type: ignore[import-not-found]
except Exception:
    cv2 = None  # type: ignore[assignment]

try:
    import numpy as np  # type: ignore[import-not-found]
except Exception:
    np = None  # type: ignore[assignment]

if TYPE_CHECKING:
    from bridge import SamyBridge


class HandWaveSensor(QThread):
    """Background webcam motion/hand-wave detector wired to SamyBridge."""

    def __init__(
        self,
        bridge: SamyBridge,
        camera_index: int = 0,
        cooldown_seconds: float = 3.5,
        motion_area_threshold: float = 14000.0,
        shock_area_threshold: float = 42000.0,
    ) -> None:
        super().__init__()
        self.bridge = bridge
        self.camera_index = camera_index
        self.cooldown_seconds = cooldown_seconds
        self.motion_area_threshold = motion_area_threshold
        self.shock_area_threshold = shock_area_threshold
        self._stop_requested = False

    def stop(self, timeout_ms: int = 1500) -> None:
        self._stop_requested = True
        if self.isRunning():
            self.wait(timeout_ms)

    def run(self) -> None:
        if cv2 is None or np is None:
            self.bridge.push_error(
                "opencv-python / numpy installed nahi hai; pip install opencv-python chalao."
            )
            return

        cap: Any = None
        try:
            cap = cv2.VideoCapture(self.camera_index, cv2.CAP_DSHOW)
            if not cap or not cap.isOpened():
                cap = cv2.VideoCapture(self.camera_index)
            if not cap or not cap.isOpened():
                self.bridge.push_error("Webcam open nahi ho saka.")
                return

            prev_gray = None
            last_trigger = 0.0
            active_streak = 0
            kernel = np.ones((5, 5), dtype=np.uint8)

            while not self._stop_requested:
                ok, frame = cap.read()
                if not ok or frame is None:
                    time.sleep(0.1)
                    continue

                small = cv2.resize(frame, (320, 240))
                gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
                gray = cv2.GaussianBlur(gray, (21, 21), 0)

                if prev_gray is None:
                    prev_gray = gray
                    time.sleep(0.05)
                    continue

                delta = cv2.absdiff(prev_gray, gray)
                prev_gray = gray

                thresh = cv2.threshold(delta, 28, 255, cv2.THRESH_BINARY)[1]
                thresh = cv2.dilate(thresh, kernel, iterations=2)
                contours, _ = cv2.findContours(
                    thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
                )

                motion_area = sum(
                    cv2.contourArea(c) for c in contours if cv2.contourArea(c) > 800
                )
                now = time.monotonic()

                if motion_area >= self.motion_area_threshold:
                    active_streak += 1
                else:
                    active_streak = 0

                if active_streak >= 2 and (now - last_trigger) >= self.cooldown_seconds:
                    last_trigger = now
                    active_streak = 0
                    if motion_area >= self.shock_area_threshold:
                        self.bridge.trigger_reaction("shock")
                    else:
                        self.bridge.trigger_reaction("happy")

                time.sleep(0.06)
        except Exception as exc:
            self.bridge.push_error(f"Vision error: {exc}")
        finally:
            if cap is not None:
                try:
                    cap.release()
                except Exception:
                    pass