import random
from ram_map import get_ram_map, MAP_NAMES

# Target lead-Pokemon level before challenging each badge (0 to 8)
BADGE_LEVEL_GOALS = [14, 21, 24, 30, 38, 44, 48, 56, 65]

class PokeBotBrain:
    def __init__(self, game_name, is_jp_green=False):
        self.game = game_name
        self.ram = get_ram_map(game_name, is_jp_green)
        self.tick_counter = 0
        self.last_pos = (0, 0)
        self.stuck_ticks = 0
        self.current_goal = "Starting adventure"
        self.hall_of_fame_reached = False

        # Distinct grind buffer per bot for variety
        self.grind_offset = {"RED": 0, "BLUE": 2, "GREEN": 1, "YELLOW": 3}.get(game_name, 0)

    def read_u16(self, mem, addr_h, addr_l):
        return (mem[addr_h] << 8) | mem[addr_l]

    def get_lead_level(self, mem):
        # Level is stored at offset +33 (0x21) inside the 44-byte party struct
        party_count = mem[self.ram["PARTY_COUNT"]]
        if party_count == 0 or party_count > 6:
            return 0
        return mem[self.ram["PARTY_START"] + 0x21]

    def get_badges(self, mem):
        return bin(mem[self.ram["BADGES"]]).count("1")

    def decide_action(self, pyboy):
        self.tick_counter += 1
        mem = pyboy.memory

        map_id = mem[self.ram["MAP_ID"]]
        badges = self.get_badges(mem)
        lead_lvl = self.get_lead_level(mem)
        battle_type = mem[self.ram["BATTLE_TYPE"]]
        px = mem[self.ram["PLAYER_X"]]
        py = mem[self.ram["PLAYER_Y"]]

        # Check Hall of Fame completion
        if map_id == 246 and not self.hall_of_fame_reached:
            self.hall_of_fame_reached = True
            self.current_goal = "CHAMPION! Entered Hall of Fame!"

        # 1. IN BATTLE (Wild = 1, Trainer = 2)
        if battle_type in (1, 2):
            return self._handle_battle(mem, battle_type, lead_lvl, badges)

        # 2. OVERWORLD / INTRO / DIALOGUE
        return self._handle_overworld(mem, map_id, px, py, lead_lvl, badges)

    def _handle_battle(self, mem, battle_type, lead_lvl, badges):
        enemy_lvl = mem[self.ram["ENEMY_LEVEL"]]
        kind = "Trainer" if battle_type == 2 else f"Wild Lv.{enemy_lvl}"
        self.current_goal = f"Battling {kind} (Lead Lv.{lead_lvl})"

        # Pick first move with remaining PP, biased toward slots 1-4
        pps = [mem[self.ram[f"PLAYER_PP{i}"]] & 0x3F for i in range(1, 5)]
        moves = [mem[self.ram[f"PLAYER_MOVE{i}"]] for i in range(1, 5)]

        # Simple intelligent move selector: prefer non-status/higher-slot moves with PP
        valid_slots = [i for i in range(4) if moves[i] != 0 and pps[i] > 0]
        chosen_slot = valid_slots[self.tick_counter % len(valid_slots)] if valid_slots else 0

        # Navigate battle menu cleanly: Up/Left to 'FIGHT', press A, select move slot, press A
        phase = (self.tick_counter // 8) % 8
        if phase == 0:
            return "up"
        elif phase == 1:
            return "left"
        elif phase == 2:
            return "a"
        elif phase == 3:
            return "up" if chosen_slot < 2 else "down"
        elif phase == 4:
            return "left" if chosen_slot % 2 == 0 else "right"
        elif phase in (5, 6):
            return "a"
        return "b"

    def _handle_overworld(self, mem, map_id, px, py, lead_lvl, badges):
        map_name = MAP_NAMES.get(map_id, f"Area #{map_id}")
        target_lvl = BADGE_LEVEL_GOALS[min(badges, 8)] + self.grind_offset

        # Check if stuck on a wall or NPC
        if (px, py) == self.last_pos:
            self.stuck_ticks += 1
        else:
            self.stuck_ticks = 0
            self.last_pos = (px, py)

        # Early intro / Oak's Lab starter grab
        if lead_lvl == 0:
            self.current_goal = f"Intro / Getting Starter in {map_name}"
            cycle = ["a", "a", "down", "a", "right", "a", "b"]
            return cycle[(self.tick_counter // 10) % len(cycle)]

        # Level grinding mode if under target threshold for next Gym
        if lead_lvl < target_lvl and map_id in (12, 13, 51, 59):
            self.current_goal = f"Grinding {map_name}: Lv.{lead_lvl}/{target_lvl}"
            # Spin in grass to trigger wild encounters rapidly
            dirs = ["left", "right", "up", "down"]
            return dirs[(self.tick_counter // 6) % 4]

        # Progression exploration toward next Gym / Route
        self.current_goal = f"{map_name} | Advancing (Lv.{lead_lvl}, {badges} Badges)"
        if self.stuck_ticks > 40:
            # Unstick maneuver: press A/B to clear dialogue, then pick a fresh direction
            if self.stuck_ticks % 20 < 10:
                return "a"
            return random.choice(["up", "down", "left", "right"])

        # General northward/eastward progression bias with periodic interaction
        if self.tick_counter % 25 == 0:
            return "a"
        weights = ["up", "up", "right", "left", "down"]
        return weights[(self.tick_counter // 12) % len(weights)]

    def export_party_json(self, mem):
        """Extracts final Hall of Fame party data for the Championship Arena."""
        count = min(mem[self.ram["PARTY_COUNT"]], 6)
        party = []
        base = self.ram["PARTY_START"]
        for i in range(count):
            offset = base + (i * 44)
            species = mem[offset]
            level = mem[offset + 0x21]
            moves = [mem[offset + 0x08 + m] for m in range(4)]
            max_hp = (mem[offset + 0x22] << 8) | mem[offset + 0x23]
            atk = (mem[offset + 0x24] << 8) | mem[offset + 0x25]
            dfn = (mem[offset + 0x26] << 8) | mem[offset + 0x27]
            spd = (mem[offset + 0x28] << 8) | mem[offset + 0x29]
            spc = (mem[offset + 0x2A] << 8) | mem[offset + 0x2B]
            party.append({
                "species_id": species,
                "level": level,
                "moves": [m for m in moves if m != 0],
                "stats": {"hp": max_hp, "atk": atk, "def": dfn, "spd": spd, "spc": spc},
            })
        return {"game": self.game, "party": party}
