"""Типы клеток сектора и их свойства."""
from __future__ import annotations

FLOOR = 0
WALL = 1        # сплошная стена: не пройти и не прострелить
RUBBLE = 2      # низкий завал: не пройти, но пули летят поверх
SCORCH = 3      # выжженный пол: просто декор, проходим

BLOCKS_MOVEMENT = {WALL, RUBBLE}
BLOCKS_SIGHT = {WALL}

NAMES = {
    FLOOR: "пол",
    WALL: "стена",
    RUBBLE: "завал",
    SCORCH: "гарь",
}
