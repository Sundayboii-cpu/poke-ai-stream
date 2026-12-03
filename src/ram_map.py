# Generation I RAM Addresses (English Red/Blue/Yellow & Patched Green)
RAM_US = {
    "BATTLE_TYPE": 0xD057,      # 0 = Overworld, 1 = Wild, 2 = Trainer
    "ENEMY_HP_H": 0xCFE6,       # Enemy current HP (high byte)
    "ENEMY_HP_L": 0xCFE7,       # Enemy current HP (low byte)
    "ENEMY_TYPE1": 0xCFEA,      # Enemy primary type ID
    "ENEMY_TYPE2": 0xCFEB,      # Enemy secondary type ID
    "ENEMY_LEVEL": 0xCFF3,      # Enemy level
    "PLAYER_MON_HP_H": 0xD015,  # Active player mon HP (high byte)
    "PLAYER_MON_HP_L": 0xD016,  # Active player mon HP (low byte)
    "PLAYER_MOVE1": 0xD01C,     # Move 1 ID
    "PLAYER_MOVE2": 0xD01D,     # Move 2 ID
    "PLAYER_MOVE3": 0xD01E,     # Move 3 ID
    "PLAYER_MOVE4": 0xD01F,     # Move 4 ID
    "PLAYER_PP1": 0xD02D,       # Move 1 PP
    "PLAYER_PP2": 0xD02E,       # Move 2 PP
    "PLAYER_PP3": 0xD02F,       # Move 3 PP
    "PLAYER_PP4": 0xD030,       # Move 4 PP
    "PARTY_COUNT": 0xD163,      # Number of Pokemon in party (1-6)
    "PARTY_SPECIES": 0xD164,    # 6 bytes for species IDs
    "PARTY_START": 0xD16B,      # Start of 44-byte party structs
    "BADGES": 0xD356,           # Bitfield of 8 Gym Badges
    "MAP_ID": 0xD35E,           # Current Map ID
    "PLAYER_Y": 0xD361,         # Player Y tile coordinate
    "PLAYER_X": 0xD362,         # Player X tile coordinate
    "TEXT_BOX_ID": 0xD125,      # Non-zero when dialogue/menu is open
}

# Japanese Pokemon Green shifts WRAM back by 0x05 bytes in most areas
RAM_JP_GREEN = {k: (v - 0x05 if v >= 0xD000 else v) for k, v in RAM_US.items()}

# Key Gen 1 Map IDs for progression tracking
MAP_NAMES = {
    0: "Pallet Town",
    1: "Viridian City",
    2: "Pewter City",
    3: "Cerulean City",
    4: "Lavender Town",
    5: "Vermilion City",
    6: "Celadon City",
    7: "Fuchsia City",
    8: "Cinnabar Island",
    9: "Indigo Plateau",
    10: "Saffron City",
    12: "Route 1",
    13: "Route 2",
    37: "Red's House 1F",
    38: "Red's House 2F",
    40: "Oak's Lab",
    51: "Viridian Forest",
    54: "Pewter Gym",
    59: "Mt. Moon 1F",
    65: "Cerulean Gym",
    92: "Vermilion Gym",
    134: "Celadon Gym",
    157: "Fuchsia Gym",
    166: "Cinnabar Gym",
    178: "Saffron Gym",
    245: "Lance's Room",
    246: "Hall of Fame",
}

def get_ram_map(game_name, is_jp_green=False):
    if game_name == "GREEN" and is_jp_green:
        return RAM_JP_GREEN
    return RAM_US
