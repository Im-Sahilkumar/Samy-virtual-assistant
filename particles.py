from __future__ import annotations

import math
import random
from dataclasses import dataclass

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QPainter, QPen


@dataclass
class Particle:
    kind: str  # "tear", "heart", "star", "sweat", "anger", "zzz"
    x: float
    y: float
    vx: float
    vy: float
    size: float
    life: float
    max_life: float
    color: QColor
    phase: float = 0.0

    @property
    def alpha(self) -> int:
        ratio = max(0.0, min(1.0, self.life / max(0.001, self.max_life)))
        return int(255 * ratio)


class ParticleSystem:
    def __init__(self) -> None:
        self.items: list[Particle] = []
        self._spawn_accum = 0.0

    def clear(self) -> None:
        self.items.clear()

    def spawn_burst(
        self,
        kind: str,
        cx: float,
        cy: float,
        count: int = 8,
        color: str = "#FFD600",
    ) -> None:
        base = QColor(color)
        for i in range(count):
            angle = (2 * math.pi * i / max(1, count)) + random.uniform(-0.25, 0.25)
            speed = random.uniform(45, 130)
            self.items.append(
                Particle(
                    kind=kind,
                    x=cx + random.uniform(-14, 14),
                    y=cy + random.uniform(-10, 10),
                    vx=math.cos(angle) * speed,
                    vy=math.sin(angle) * speed - 20,
                    size=random.uniform(7, 13),
                    life=random.uniform(0.55, 1.05),
                    max_life=1.05,
                    color=base,
                    phase=random.uniform(0, math.tau),
                )
            )

    def update(self, dt: float, mood_value: str, bounds: QRectF) -> None:
        self._spawn_accum += dt
        cx = bounds.center().x()
        top = bounds.top() + 26

        if mood_value == "cry" and self._spawn_accum >= 0.14:
            self._spawn_accum = 0.0
            for side in (-1, 1):
                self.items.append(
                    Particle(
                        kind="tear",
                        x=cx + side * 66 + random.uniform(-6, 6),
                        y=bounds.center().y() + 14,
                        vx=side * random.uniform(2, 10),
                        vy=random.uniform(85, 135),
                        size=random.uniform(5, 8),
                        life=0.95,
                        max_life=0.95,
                        color=QColor("#64B5F6"),
                    )
                )
        elif mood_value == "happy" and self._spawn_accum >= 0.32:
            self._spawn_accum = 0.0
            self.items.append(
                Particle(
                    kind="heart",
                    x=cx + random.uniform(-110, 110),
                    y=bounds.bottom() - 25,
                    vx=random.uniform(-16, 16),
                    vy=random.uniform(-55, -32),
                    size=random.uniform(9, 15),
                    life=1.5,
                    max_life=1.5,
                    color=QColor("#FF4D8D"),
                )
            )
        elif mood_value == "laugh" and self._spawn_accum >= 0.22:
            self._spawn_accum = 0.0
            for side in (-1, 1):
                self.items.append(
                    Particle(
                        kind="tear",
                        x=cx + side * 95,
                        y=bounds.center().y() - 5,
                        vx=side * random.uniform(28, 52),
                        vy=random.uniform(-25, 10),
                        size=random.uniform(4, 6),
                        life=0.55,
                        max_life=0.55,
                        color=QColor("#FFF59D"),
                    )
                )
        elif mood_value == "sleep" and self._spawn_accum >= 0.75:
            self._spawn_accum = 0.0
            self.items.append(
                Particle(
                    kind="zzz",
                    x=cx + 75 + random.uniform(-10, 14),
                    y=top + 25,
                    vx=random.uniform(12, 24),
                    vy=random.uniform(-34, -22),
                    size=random.uniform(13, 20),
                    life=2.1,
                    max_life=2.1,
                    color=QColor("#9FA8DA"),
                )
            )
        elif mood_value == "shock" and self._spawn_accum >= 0.45:
            self._spawn_accum = 0.0
            self.items.append(
                Particle(
                    kind="sweat",
                    x=cx + 98,
                    y=top + 10,
                    vx=2.0,
                    vy=70.0,
                    size=6.5,
                    life=0.9,
                    max_life=0.9,
                    color=QColor("#80DEEA"),
                )
            )
        elif mood_value == "angry" and not any(p.kind == "anger" for p in self.items):
            self.items.append(
                Particle(
                    kind="anger",
                    x=cx + 96,
                    y=top + 14,
                    vx=0.0,
                    vy=0.0,
                    size=15.0,
                    life=1.2,
                    max_life=1.2,
                    color=QColor("#FF3B30"),
                )
            )

        alive: list[Particle] = []
        for p in self.items:
            p.life -= dt
            if p.life <= 0:
                continue
            p.phase += dt * 7.0
            if p.kind == "anger":
                p.x = cx + 96
                p.y = top + 14
                if mood_value == "angry" and p.life < 0.25:
                    p.life = p.max_life
            else:
                p.x += p.vx * dt + (math.sin(p.phase) * 14.0 * dt if p.kind in ("heart", "zzz") else 0.0)
                p.y += p.vy * dt
                if p.kind == "star":
                    p.vy += 180.0 * dt
            alive.append(p)
        self.items = alive

    def draw(self, painter: QPainter) -> None:
        painter.save()
        for p in self.items:
            c = QColor(p.color)
            c.setAlpha(p.alpha)

            if p.kind in ("tear", "sweat"):
                painter.setPen(QPen(c, 2.0))
                painter.setBrush(c)
                rect = QRectF(p.x - p.size * 0.5, p.y - p.size * 0.7, p.size, p.size * 1.4)
                painter.drawEllipse(rect)
            elif p.kind == "heart":
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(c)
                painter.drawEllipse(QPointF(p.x - p.size * 0.25, p.y), p.size * 0.35, p.size * 0.35)
                painter.drawEllipse(QPointF(p.x + p.size * 0.25, p.y), p.size * 0.35, p.size * 0.35)
            elif p.kind == "star":
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(c)
                painter.drawEllipse(QPointF(p.x, p.y), p.size * 0.45, p.size * 0.45)
            elif p.kind == "anger":
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.setPen(QPen(c, 3.0))
                r = p.size
                painter.drawArc(QRectF(p.x - r, p.y - r, r, r), 0, 90 * 16)
                painter.drawArc(QRectF(p.x, p.y - r, r, r), 90 * 16, 90 * 16)
                painter.drawArc(QRectF(p.x - r, p.y, r, r), 270 * 16, 90 * 16)
                painter.drawArc(QRectF(p.x, p.y, r, r), 180 * 16, 90 * 16)
            elif p.kind == "zzz":
                painter.setPen(QPen(c, 2.0))
                painter.setBrush(Qt.BrushStyle.NoBrush)
                font = painter.font()
                font.setBold(True)
                font.setPointSize(max(8, int(p.size)))
                painter.setFont(font)
                painter.drawText(QPointF(p.x, p.y), "Z")
        painter.restore()