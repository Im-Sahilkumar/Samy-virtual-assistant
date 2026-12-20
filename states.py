from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Mood(str, Enum):
    IDLE = "idle"
    HAPPY = "happy"
    LAUGH = "laugh"
    CRY = "cry"
    ANGRY = "angry"
    SPEAK = "speak"
    THINK = "think"
    SHOCK = "shock"
    SLEEP = "sleep"
    HIT = "hit"


MOOD_HOTKEYS: dict[str, Mood] = {
    "1": Mood.IDLE,
    "2": Mood.HAPPY,
    "3": Mood.LAUGH,
    "4": Mood.CRY,
    "5": Mood.ANGRY,
    "6": Mood.SPEAK,
    "7": Mood.THINK,
    "8": Mood.SHOCK,
    "9": Mood.SLEEP,
    "0": Mood.HIT,
}


@dataclass(frozen=True)
class MoodStyle:
    label: str
    eye_color: str
    glow_color: str
    cheek_color: str
    mouth_color: str
    breath_speed: float
    shake_intensity: float = 0.0
    auto_revert_seconds: float | None = None
    next_mood: Mood | None = None


MOOD_STYLES: dict[Mood, MoodStyle] = {
    Mood.IDLE: MoodStyle(
        label="Idle",
        eye_color="#38F2FF",
        glow_color="#00B8D4",
        cheek_color="#FF6B9D",
        mouth_color="#67F5FF",
        breath_speed=2.2,
    ),
    Mood.HAPPY: MoodStyle(
        label="Happy / Love",
        eye_color="#7CFFCB",
        glow_color="#00E676",
        cheek_color="#FF4D8D",
        mouth_color="#FF85B3",
        breath_speed=3.4,
    ),
    Mood.LAUGH: MoodStyle(
        label="Laugh",
        eye_color="#FFE66D",
        glow_color="#FFAB00",
        cheek_color="#FF5E7E",
        mouth_color="#FF4D6D",
        breath_speed=7.5,
        shake_intensity=4.5,
    ),
    Mood.CRY: MoodStyle(
        label="Cry",
        eye_color="#64B5F6",
        glow_color="#1E88E5",
        cheek_color="#5C8DFF",
        mouth_color="#90CAF9",
        breath_speed=4.2,
        shake_intensity=1.8,
    ),
    Mood.ANGRY: MoodStyle(
        label="Angry / Fight",
        eye_color="#FF3B30",
        glow_color="#D50000",
        cheek_color="#FF1744",
        mouth_color="#FF5252",
        breath_speed=6.0,
        shake_intensity=7.0,
        auto_revert_seconds=3.0,
        next_mood=Mood.IDLE,
    ),
    Mood.SPEAK: MoodStyle(
        label="Speaking",
        eye_color="#40C4FF",
        glow_color="#0091EA",
        cheek_color="#FF6B9D",
        mouth_color="#80D8FF",
        breath_speed=5.2,
    ),
    Mood.THINK: MoodStyle(
        label="Thinking",
        eye_color="#B388FF",
        glow_color="#7C4DFF",
        cheek_color="#9575CD",
        mouth_color="#D1C4E9",
        breath_speed=2.0,
    ),
    Mood.SHOCK: MoodStyle(
        label="Shock",
        eye_color="#FFF176",
        glow_color="#FFD600",
        cheek_color="#FF8A65",
        mouth_color="#FFEE58",
        breath_speed=9.0,
        shake_intensity=6.0,
    ),
    Mood.SLEEP: MoodStyle(
        label="Sleep",
        eye_color="#5C6BC0",
        glow_color="#283593",
        cheek_color="#3949AB",
        mouth_color="#7986CB",
        breath_speed=1.1,
    ),
    Mood.HIT: MoodStyle(
        label="Hit / Dizzy",
        eye_color="#FF5252",
        glow_color="#FF1744",
        cheek_color="#FF80AB",
        mouth_color="#FF8A80",
        breath_speed=8.0,
        shake_intensity=11.0,
        auto_revert_seconds=1.1,
        next_mood=Mood.IDLE,
    ),
}