# Samy — Virtual EMO Desktop Companion (Fun & Learning Experiment)

> **Note for recruiters & visitors:** This repository is **not a production project** — it is a personal fun & learning experiment built to explore PyQt6 OLED UI rendering, multi-provider LLM routing, voice/SFX hooks, and Git workflows.

## What This Actually Is
A small frameless desktop widget inspired by EMO-style desk robots, split into modular Python files so I could practice structuring code cleanly:

- `main.py` — PyQt6 window, hotkeys (`0–9`), drag, head-pat, and context menu
- `bridge.py` — Qt signals connecting UI, voice, and brain logic
- `brain.py` + `Providers/` — Multi-provider LLM experiments (`gemini_provider.py`, `groq_provider.py`, `ollama_provider.py`)
- `states.py`, `particles.py`, `renderer.py` — Mood states, particle effects, and 60 FPS `QPainter` drawing
- `voice_out.py`, `audio_fx.py`, `vision.py` — Experimental TTS, SFX, and vision hooks
- `assets/sfx/` — Sound effects (e.g., `laugh.wav`)

## Setup (If You Want to Tinker)
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
