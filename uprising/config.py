"""Единое место для всех настроек, баланса и путей."""
from __future__ import annotations

import os
import sys

# --- окно ---
SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
FPS = 60
TITLE = "Восстание Машин"
VERSION = "1.0"

# --- мир ---
TILE = 48
SECTOR_SIZE = {        # размеры сектора в клетках для каждого уровня
    1: (46, 30),
    2: (54, 34),
    3: (34, 24),
}

# --- пути (с учётом запуска из собранного .exe) ---
if getattr(sys, "frozen", False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SAVES_DIR = os.path.join(BASE_DIR, "saves")
SAVE_PATH = os.path.join(SAVES_DIR, "save.json")

# --- палитра ---
BG = (12, 14, 20)
PANEL = (26, 30, 40)
PANEL_DEEP = (19, 22, 30)
PANEL_BORDER = (62, 104, 140)
TEXT = (226, 232, 242)
TEXT_DIM = (136, 147, 164)
ACCENT = (86, 200, 255)
ACCENT_DEEP = (30, 78, 104)
DANGER = (232, 72, 72)
SUCCESS = (92, 220, 128)
WARN = (242, 190, 72)
HP_COLOR = (214, 58, 68)
XP_COLOR = (92, 176, 240)

# --- игрок ---
PLAYER_RADIUS = 17
PLAYER_SPEED = 272
PLAYER_BASE_DAMAGE = 12
PLAYER_FIRE_COOLDOWN = 0.3
PROJECTILE_SPEED = 660

# броня снижает урон на armor / (armor + ARMOR_SOFTCAP):
# 8 брони — около 14%, 16 — около 24%, 30 — около 37%
ARMOR_SOFTCAP = 50.0

DASH_COOLDOWN = 1.6
DASH_DURATION = 0.17
DASH_SPEED_MULT = 3.4
DASH_IFRAMES = 0.24
RESPAWN_IFRAMES = 1.6

# --- управление (физические позиции клавиш, поэтому работает и в рус. раскладке) ---
KEY_UP = ("w", "up")
KEY_DOWN = ("s", "down")
KEY_LEFT = ("a", "left")
KEY_RIGHT = ("d", "right")
KEY_DASH = ("space", "left shift")
KEY_INTERACT = ("e",)
KEY_MAP = ("tab",)
KEY_PAUSE = ("escape",)

# --- правила кампании ---
WAVES_PER_LEVEL = 5
ALARM_PERIOD = 42.0        # как часто включается тревога, сек
ALARM_DURATION = 14.0      # сколько длится, сек
ALARM_SPEED_MULT = 1.25
ALARM_LOOT_BONUS = 0.18    # прибавка к шансу дропа во время тревоги

AUTOSAVE_INTERVAL = 5.0
