# Project: 4-Way Gen 1 Pokémon AI Livestream & Championship

## Architecture Overview
- **Environment:** Google Colab (Ubuntu) with Xvfb virtual display + FFmpeg RTMP streaming.
- **Emulation:** 4 parallel `PyBoy` processes (`Red`, `Blue`, `Green`, `Yellow`) running via `multiprocessing`.
- **AI Engine:** Hybrid RAM-reading state machine (A* overworld pathfinding + level-grinding thresholds + LLM tactical battle decisions).
- **Broadcast:** 1280x720 2x2 grid compositor using Pillow/NumPy piped to FFmpeg (`libx264` + `aac` silent/chiptune audio).

## Milestone 1: Core Multi-Emulator & Streaming Compositor (`src/stream_master.py`)
- [ ] Spawn 4 `PyBoy` instances in `window="null"` mode (no GUI overhead, direct screen buffer access via `pyboy.screen.ndarray`).
- [ ] Share each 160x144x3 RGB frame buffer + status text (Badges, Party Levels, Current Goal) via `multiprocessing.Array` / `Manager().dict()`.
- [ ] Composite all 4 screens onto a 1280x720 canvas with HUD overlays and a live AI thought ticker.
- [ ] Pipe raw RGB frames at 30 FPS to FFmpeg RTMP endpoint with `anullsrc` audio track.
- [ ] Auto-save `.state` and `.sav` files to `/content/drive/MyDrive/poke_saves/` every 5 minutes.

## Milestone 2: Gen 1 RAM Reader & State Machine (`src/ram_map.py` & `src/bot_brain.py`)
- [ ] Map English Red/Blue/Yellow RAM offsets (`0xD35E` Map ID, `0xD361/62` X/Y coords, `0xD057` Battle Type, `0xD163` Party Data, `0xD356` Badges).
- [ ] Support Japanese Pokémon Green RAM offsets (or English-patched Green ROM fallback).
- [ ] Implement deterministic progression milestones (Starter selection -> Oak's Parcel -> Viridian Forest grind -> Brock -> ... -> Elite Four).
- [ ] Add LLM API hook (Gemini / OpenAI / local Ollama) triggered only during Gym Leader & Elite Four battles.

## Milestone 3: Hall of Fame Extractor & Battle Arena (`src/arena.py`)
- [ ] Parse final `.sav` party structures (Species, Level, DVs, Stat Exp, Moves) into JSON upon entering the Hall of Fame.
- [ ] Launch a headless Pokémon Showdown server or `poke-env` Gen 1 battle room.
- [ ] Run a 4-bot round-robin championship tournament and stream the final battles.
