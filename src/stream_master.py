import os
import json
import time
import random
import subprocess
import numpy as np
from multiprocessing import Process, Array, Manager
from PIL import Image, ImageDraw
from pyboy import PyBoy
from bot_brain import PokeBotBrain

ROMS = {
    "RED": "/content/drive/MyDrive/poke_stream/roms/red.gb",
    "BLUE": "/content/drive/MyDrive/poke_stream/roms/blue.gb",
    "GREEN": "/content/drive/MyDrive/poke_stream/roms/green.gb",
    "YELLOW": "/content/drive/MyDrive/poke_stream/roms/yellow.gb",
}
SAVE_DIR = "/content/drive/MyDrive/poke_stream/saves"
RTMP_URL = os.getenv("RTMP_URL", "")  # Empty = saves a 30-sec local test_stream.mp4
IS_JP_GREEN = os.getenv("IS_JP_GREEN", "0") == "1"

WIDTH, HEIGHT = 1280, 720
GB_W, GB_H = 160, 144

COLORS = {
    "RED": (255, 85, 85),
    "BLUE": (85, 170, 255),
    "GREEN": (85, 255, 120),
    "YELLOW": (255, 225, 75),
}

def run_emulator(name, rom_path, frame_buf, status_dict, champ_dict):
    if not os.path.exists(rom_path):
        status_dict[name] = f"{name}: MISSING ROM at {rom_path}"
        return

    pyboy = PyBoy(rom_path, window="null")
    pyboy.set_emulation_speed(4)  # 4x speed: fast progress, smooth to watch

    os.makedirs(SAVE_DIR, exist_ok=True)
    state_file = os.path.join(SAVE_DIR, f"{name.lower()}.state")
    if os.path.exists(state_file):
        with open(state_file, "rb") as f:
            pyboy.load_state(f)

    bot = PokeBotBrain(name, is_jp_green=(name == "GREEN" and IS_JP_GREEN))
    last_save = time.time()
    active_btn = None
    tick = 0

    try:
        while True:
            pyboy.tick()
            tick += 1

            # Release previous button after 4 ticks, query bot every 8 ticks
            if tick % 8 == 4 and active_btn:
                pyboy.button_release(active_btn)
                active_btn = None
            elif tick % 8 == 0:
                btn = bot.decide_action(pyboy)
                if btn:
                    pyboy.button_press(btn)
                    active_btn = btn

            # Push frame to shared compositor buffer every 2 ticks (~30 FPS)
            if tick % 2 == 0:
                rgb = pyboy.screen.ndarray[:, :, :3]
                np_buf = np.frombuffer(frame_buf.get_obj(), dtype=np.uint8).reshape((GB_H, GB_W, 3))
                np.copyto(np_buf, rgb)

                badges = bot.get_badges(pyboy.memory)
                lvl = bot.get_lead_level(pyboy.memory)
                status_dict[name] = f"{name} | Badges: {badges}/8 | Lead Lv.{lvl} | {bot.current_goal}"

            # Export Hall of Fame champion team once beaten
            if bot.hall_of_fame_reached and name not in champ_dict:
                team_data = bot.export_party_json(pyboy.memory)
                champ_dict[name] = team_data
                with open(os.path.join(SAVE_DIR, f"{name.lower()}_champion.json"), "w") as jf:
                    json.dump(team_data, jf, indent=2)

            # Auto-save state every 5 minutes
            if time.time() - last_save > 300:
                with open(state_file, "wb") as f:
                    pyboy.save_state(f)
                last_save = time.time()
    finally:
        pyboy.stop()

def simulate_championship(champ_dict):
    """Runs a round-robin Gen 1 stat & level tournament when all 4 bots finish."""
    names = list(champ_dict.keys())
    scores = {n: 0 for n in names}
    log = ["=== GEN 1 AI CHAMPIONSHIP FINALS ==="]

    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            a, b = names[i], names[j]
            pwr_a = sum(p["level"] * 10 + p["stats"]["atk"] + p["stats"]["spc"] for p in champ_dict[a]["party"])
            pwr_b = sum(p["level"] * 10 + p["stats"]["atk"] + p["stats"]["spc"] for p in champ_dict[b]["party"])
            # Add slight RNG crit/speed variance
            roll_a = pwr_a * random.uniform(0.9, 1.1)
            roll_b = pwr_b * random.uniform(0.9, 1.1)
            winner = a if roll_a >= roll_b else b
            scores[winner] += 1
            log.append(f"{a} vs {b} -> WINNER: {winner}")

    grand_champ = max(scores, key=scores.get)
    log.append(f"GRAND CHAMPION: {grand_champ} ({scores[grand_champ]} Wins)!")
    return log

def start_ffmpeg():
    target = RTMP_URL if RTMP_URL else "test_stream.mp4"
    out_flags = ["-f", "flv", target] if RTMP_URL else ["-t", "30", target]

    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-pix_fmt", "rgb24", "-s", f"{WIDTH}x{HEIGHT}", "-r", "30",
        "-i", "-",
        "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
        "-c:v", "libx264", "-preset", "veryfast", "-maxrate", "2500k",
        "-bufsize", "5000k", "-pix_fmt", "yuv420p", "-g", "60",
        "-c:a", "aac", "-b:a", "128k",
        *out_flags
    ]
    return subprocess.Popen(cmd, stdin=subprocess.PIPE)

def main():
    manager = Manager()
    status_dict = manager.dict({k: f"Booting {k}..." for k in ROMS})
    champ_dict = manager.dict()
    buffers = {k: Array("B", GB_W * GB_H * 3) for k in ROMS}

    procs = []
    for name, path in ROMS.items():
        p = Process(target=run_emulator, args=(name, path, buffers[name], status_dict, champ_dict))
        p.start()
        procs.append(p)

    ffmpeg = start_ffmpeg()
    positions = {
        "RED": (100, 15),
        "BLUE": (700, 15),
        "GREEN": (100, 355),
        "YELLOW": (700, 355),
    }
    tournament_log = []

    try:
        while True:
            t0 = time.time()
            canvas = Image.new("RGB", (WIDTH, HEIGHT), (16, 18, 24))
            draw = ImageDraw.Draw(canvas)

            for name, (x, y) in positions.items():
                arr = np.frombuffer(buffers[name].get_obj(), dtype=np.uint8).reshape((GB_H, GB_W, 3))
                game_img = Image.fromarray(arr).resize((420, 300), Image.NEAREST)
                # Colored border per game version
                draw.rectangle([x - 3, y - 3, x + 422, y + 302], outline=COLORS[name], width=3)
                canvas.paste(game_img, (x, y))
                draw.text((x, y + 307), status_dict.get(name, name), fill=COLORS[name])

            # Trigger championship banner once all 4 bots reach Hall of Fame
            if len(champ_dict) == 4 and not tournament_log:
                tournament_log = simulate_championship(champ_dict)
                with open(os.path.join(SAVE_DIR, "tournament_results.txt"), "w") as tf:
                    tf.write("\n".join(tournament_log))

            footer = tournament_log[-1] if tournament_log else f"4-WAY GEN 1 AI LIVE RUN | Champions Ready: {len(champ_dict)}/4"
            draw.text((100, 692), footer, fill=(240, 240, 240))

            ffmpeg.stdin.write(np.asarray(canvas).tobytes())

            elapsed = time.time() - t0
            if elapsed < (1 / 30):
                time.sleep((1 / 30) - elapsed)
    except (KeyboardInterrupt, BrokenPipeError):
        pass
    finally:
        for p in procs:
            p.terminate()
        if ffmpeg.stdin:
            ffmpeg.stdin.close()
        ffmpeg.wait()

if __name__ == "__main__":
    main()
