from __future__ import annotations

import math
import random

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QLinearGradient, QPainter, QPen, QRadialGradient

from particles import ParticleSystem
from states import MOOD_STYLES, Mood


class SamyRenderer:
    def __init__(self) -> None:
        self.particles = ParticleSystem()
        self.time = 0.0
        self.blink_timer = 2.6
        self.blink_amount = 0.0
        self.look_x = 0.0
        self.look_y = 0.0
        self.speech_level = 0.0

    def update(self, dt: float, mood: Mood, cursor_offset: QPointF, speaking: bool) -> None:
        style = MOOD_STYLES[mood]
        self.time += dt * style.breath_speed

        # Smooth eye tracking
        target_lx = max(-1.0, min(1.0, cursor_offset.x() / 160.0))
        target_ly = max(-1.0, min(1.0, cursor_offset.y() / 120.0))
        self.look_x += (target_lx - self.look_x) * min(1.0, dt * 9.0)
        self.look_y += (target_ly - self.look_y) * min(1.0, dt * 9.0)

        # Blink logic
        if mood not in (Mood.SLEEP, Mood.HAPPY, Mood.LAUGH, Mood.HIT):
            self.blink_timer -= dt
            if self.blink_timer <= 0:
                self.blink_amount = min(1.0, self.blink_amount + dt * 12.0)
                if self.blink_amount >= 1.0:
                    self.blink_timer = random.uniform(2.2, 4.4)
            else:
                self.blink_amount = max(0.0, self.blink_amount - dt * 11.0)
        else:
            self.blink_amount = 0.0

        # Speech waveform level
        active_speak = speaking or mood == Mood.SPEAK
        target_speech = (0.55 + 0.45 * abs(math.sin(self.time * 5.0))) if active_speak else 0.0
        self.speech_level += (target_speech - self.speech_level) * min(1.0, dt * 15.0)

    def paint(
        self,
        painter: QPainter,
        rect: QRectF,
        mood: Mood,
        status_toast: str,
        toast_alpha: float,
        speaking: bool,
    ) -> None:
        style = MOOD_STYLES[mood]
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        # Screen shake + gentle breathing bob + subtle head tilt
        shake_x = random.uniform(-style.shake_intensity, style.shake_intensity) if style.shake_intensity else 0.0
        shake_y = random.uniform(-style.shake_intensity, style.shake_intensity) if style.shake_intensity else 0.0
        bob_y = math.sin(self.time) * (7.5 if mood == Mood.LAUGH else 2.6)
        tilt_deg = self.look_x * 3.5

        face_rect = rect.adjusted(10, 10, -10, -10)
        painter.save()
        painter.translate(face_rect.center().x() + shake_x, face_rect.center().y() + shake_y + bob_y)
        painter.rotate(tilt_deg)
        painter.translate(-face_rect.center().x(), -face_rect.center().y())

        # Deep OLED dark glass housing
        bg_grad = QLinearGradient(face_rect.topLeft(), face_rect.bottomRight())
        bg_grad.setColorAt(0.0, QColor("#0E131D"))
        bg_grad.setColorAt(1.0, QColor("#05070B"))
        painter.setBrush(bg_grad)
        painter.setPen(QPen(QColor(style.glow_color), 2.5))
        painter.drawRoundedRect(face_rect, 46, 46)

        # Soft ambient glow
        glow = QRadialGradient(face_rect.center(), face_rect.width() * 0.56)
        g_col = QColor(style.glow_color)
        g_col.setAlpha(46)
        glow.setColorAt(0.0, g_col)
        glow.setColorAt(1.0, QColor(0, 0, 0, 0))
        painter.setBrush(glow)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(face_rect, 46, 46)

        cx = face_rect.center().x()
        cy = face_rect.center().y() - 10
        eye_x = cx + self.look_x * 14
        eye_y = cy + self.look_y * 9

        # Cheeks
        cheek_col = QColor(style.cheek_color)
        cheek_col.setAlpha(105 if mood in (Mood.HAPPY, Mood.LAUGH, Mood.ANGRY) else 38)
        painter.setBrush(cheek_col)
        painter.drawEllipse(QPointF(cx - 106, cy + 28), 22, 10)
        painter.drawEllipse(QPointF(cx + 106, cy + 28), 22, 10)

        # Symmetric dual OLED eyes
        for side in (-1, 1):
            pos = QPointF(eye_x + side * 66, eye_y)
            self._draw_eye(painter, pos, side, mood, style.eye_color)

        # Mouth / audio wave / think dots
        self._draw_mouth(painter, cx, cy + 62, mood, style.mouth_color, speaking)

        # Particles
        self.particles.update(1.0 / 60.0, mood.value, face_rect)
        self.particles.draw(painter)

        # Subtle glass reflection highlight
        ref_grad = QLinearGradient(face_rect.topLeft(), face_rect.bottomLeft())
        ref_grad.setColorAt(0.0, QColor(255, 255, 255, 24))
        ref_grad.setColorAt(0.32, QColor(255, 255, 255, 0))
        painter.setBrush(ref_grad)
        painter.drawRoundedRect(face_rect.adjusted(4, 4, -4, -face_rect.height() * 0.58), 40, 40)

        # Subtle toast label
        if toast_alpha > 0.02 and status_toast:
            t_col = QColor("#E2E8F0")
            t_col.setAlpha(int(225 * toast_alpha))
            painter.setPen(t_col)
            font = painter.font()
            font.setPointSize(10)
            font.setBold(True)
            painter.setFont(font)
            painter.drawText(
                QRectF(face_rect.left(), face_rect.top() + 10, face_rect.width(), 22),
                Qt.AlignmentFlag.AlignCenter,
                status_toast,
            )

        painter.restore()

    def _draw_eye(self, painter: QPainter, pos: QPointF, side: int, mood: Mood, color_hex: str) -> None:
        col = QColor(color_hex)
        pen = QPen(col, 7.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)

        if mood == Mood.SLEEP:
            painter.drawArc(QRectF(pos.x() - 26, pos.y() - 6, 52, 22), 180 * 16, 180 * 16)
            return

        if mood == Mood.HAPPY:
            painter.drawArc(QRectF(pos.x() - 28, pos.y() - 20, 56, 38), 0, 180 * 16)
            return

        if mood == Mood.LAUGH:
            bounce = math.sin(self.time * 2.4) * 4.0
            painter.drawArc(QRectF(pos.x() - 30, pos.y() - 24 + bounce, 60, 40), 0, 180 * 16)
            return

        if mood == Mood.HIT:
            r = 15.0
            painter.drawLine(QPointF(pos.x() - r, pos.y() - r), QPointF(pos.x() + r, pos.y() + r))
            painter.drawLine(QPointF(pos.x() + r, pos.y() - r), QPointF(pos.x() - r, pos.y() + r))
            return

        if mood == Mood.SHOCK:
            painter.setBrush(QColor("#090D16"))
            painter.drawEllipse(pos, 28, 28)
            painter.setBrush(col)
            painter.drawEllipse(pos, 8, 8)
            return

        # Default / Cry / Angry / Speak / Think
        h = 44.0 * (1.0 - self.blink_amount * 0.92)
        w = 27.0
        rect = QRectF(pos.x() - w, pos.y() - h * 0.5, w * 2, max(4.0, h))
        painter.setBrush(col)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(rect, 15, 15)

        # Eyebrows for Angry / Cry / Think
        painter.setPen(QPen(col, 5.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        if mood == Mood.ANGRY:
            if side == -1:
                painter.drawLine(QPointF(pos.x() - 28, pos.y() - 38), QPointF(pos.x() + 28, pos.y() - 18))
            else:
                painter.drawLine(QPointF(pos.x() - 28, pos.y() - 18), QPointF(pos.x() + 28, pos.y() - 38))
        elif mood == Mood.CRY:
            if side == -1:
                painter.drawLine(QPointF(pos.x() - 26, pos.y() - 22), QPointF(pos.x() + 26, pos.y() - 36))
            else:
                painter.drawLine(QPointF(pos.x() - 26, pos.y() - 36), QPointF(pos.x() + 26, pos.y() - 22))
        elif mood == Mood.THINK:
            painter.drawLine(QPointF(pos.x() - 26, pos.y() - 36), QPointF(pos.x() + 26, pos.y() - 28))

    def _draw_mouth(
        self,
        painter: QPainter,
        cx: float,
        cy: float,
        mood: Mood,
        color_hex: str,
        speaking: bool,
    ) -> None:
        col = QColor(color_hex)
        painter.setPen(QPen(col, 4.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.setBrush(Qt.BrushStyle.NoBrush)

        if speaking or mood == Mood.SPEAK:
            bars = 7
            spacing = 13
            start_x = cx - ((bars - 1) * spacing) / 2
            for i in range(bars):
                amp = (0.35 + 0.65 * abs(math.sin(self.time * 2.5 + i * 0.85))) * (19 * max(0.3, self.speech_level))
                x = start_x + i * spacing
                painter.drawLine(QPointF(x, cy - amp), QPointF(x, cy + amp))
            return

        if mood == Mood.THINK:
            painter.setBrush(col)
            for i in range(-1, 2):
                pulse = 0.6 + 0.4 * math.sin(self.time * 2.2 + i * 1.1)
                painter.drawEllipse(QPointF(cx + i * 18, cy + 6), 4.5 * pulse, 4.5 * pulse)
            return

        if mood == Mood.LAUGH:
            painter.setBrush(QColor("#FF4D6D"))
            painter.drawEllipse(QRectF(cx - 28, cy - 14, 56, 32))
        elif mood == Mood.HAPPY:
            painter.drawArc(QRectF(cx - 24, cy - 16, 48, 28), 180 * 16, 180 * 16)
        elif mood == Mood.CRY:
            painter.drawArc(QRectF(cx - 22, cy + 2, 44, 24), 0, 180 * 16)
        elif mood == Mood.ANGRY:
            painter.drawLine(QPointF(cx - 22, cy + 12), QPointF(cx + 22, cy + 4))
        elif mood == Mood.SHOCK:
            painter.drawEllipse(QPointF(cx, cy + 6), 9, 13)
        else:
            painter.drawLine(QPointF(cx - 15, cy + 8), QPointF(cx + 15, cy + 8))