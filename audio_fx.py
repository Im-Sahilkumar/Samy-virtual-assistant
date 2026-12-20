from __future__ import annotations

import hashlib
import io
import math
import platform
import struct
import tempfile
import threading
import wave
from pathlib import Path


class AudioFX:
    """Plays mood SFX from assets/sfx/*.wav with a cached synthesized WAV fallback."""

    FILE_MAP: dict[str, str] = {
        "happy": "happy.wav",
        "laugh": "laugh.wav",
        "cry": "cry.wav",
        "sad": "cry.wav",
        "angry": "angry.wav",
        "shock": "shock.wav",
        "hit": "hit.wav",
        "sleep": "sleep.wav",
    }
    EXTRA_MOODS: frozenset[str] = frozenset({"think", "thinking", "speak"})

    def __init__(self, enabled: bool = True, sfx_dir: str | Path | None = None) -> None:
        self.enabled = enabled
        self._is_windows = platform.system().lower() == "windows"
        base_dir = Path(__file__).resolve().parent
        self.sfx_dir = Path(sfx_dir) if sfx_dir else (base_dir / "assets" / "sfx")
        self._cache_dir = Path(tempfile.gettempdir()) / "samy_audio_fx"

    def play_emote(self, mood_name: str) -> None:
        self.play_mood(mood_name)

    def play_mood(self, mood_name: str) -> None:
        if not self.enabled or not self._is_windows:
            return
        mood = mood_name.strip().lower()
        if mood not in self.FILE_MAP and mood not in self.EXTRA_MOODS:
            return
        threading.Thread(target=self._play_worker, args=(mood,), daemon=True).start()

    def stop(self) -> None:
        if not self._is_windows:
            return
        try:
            import winsound

            winsound.PlaySound(None, winsound.SND_PURGE)
        except Exception:
            pass

    def _play_worker(self, mood: str) -> None:
        try:
            import winsound

            wav_path = self._resolve_wav(mood)
            if wav_path is None:
                wav_bytes = self._synth_mood_wav(mood)
                if wav_bytes is None:
                    return
                wav_path = self._write_cached_wav(mood, wav_bytes)

            winsound.PlaySound(
                str(wav_path),
                winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT,
            )
        except Exception as exc:
            print(f"[AudioFX] {exc}")

    def _resolve_wav(self, mood: str) -> Path | None:
        filename = self.FILE_MAP.get(mood)
        if not filename:
            return None
        candidate = self.sfx_dir / filename
        return candidate if candidate.exists() else None

    def _write_cached_wav(self, mood: str, wav_bytes: bytes) -> Path:
        self._cache_dir.mkdir(parents=True, exist_ok=True)
        digest = hashlib.sha1(wav_bytes).hexdigest()[:10]
        target = self._cache_dir / f"{mood}_{digest}.wav"
        if not target.exists():
            target.write_bytes(wav_bytes)
        return target

    @staticmethod
    def _synth_mood_wav(mood: str) -> bytes | None:
        sample_rate = 22050
        samples: list[float] = []

        def add_tone(
            freq: float,
            duration: float,
            amp: float = 0.35,
            slide_to: float | None = None,
        ) -> None:
            n = max(1, int(sample_rate * duration))
            for i in range(n):
                t = i / sample_rate
                env = math.sin(math.pi * (i / n))
                cur_freq = freq if slide_to is None else freq + (slide_to - freq) * (i / n)
                samples.append(amp * env * math.sin(2.0 * math.pi * cur_freq * t))

        if mood == "laugh":
            for f in (520, 660, 780, 920, 840):
                add_tone(f, 0.08, 0.4, slide_to=f * 1.12)
                add_tone(1, 0.03, 0.0)
        elif mood in ("cry", "sad"):
            add_tone(540, 0.32, 0.32, slide_to=340)
            add_tone(460, 0.38, 0.28, slide_to=290)
        elif mood == "angry":
            add_tone(210, 0.14, 0.45, slide_to=150)
            add_tone(240, 0.14, 0.45, slide_to=160)
        elif mood == "shock":
            add_tone(420, 0.08, 0.35, slide_to=1280)
        elif mood == "hit":
            add_tone(190, 0.12, 0.5, slide_to=75)
        elif mood == "happy":
            add_tone(660, 0.09, 0.3)
            add_tone(880, 0.12, 0.3)
        elif mood == "sleep":
            add_tone(360, 0.35, 0.2, slide_to=240)
        elif mood in ("think", "thinking"):
            add_tone(480, 0.08, 0.18, slide_to=560)
        else:
            return None

        buf = io.BytesIO()
        with wave.open(buf, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sample_rate)
            pcm = bytearray()
            for s in samples:
                val = max(-32767, min(32767, int(s * 32767)))
                pcm.extend(struct.pack("<h", val))
            wf.writeframes(bytes(pcm))
        return buf.getvalue()