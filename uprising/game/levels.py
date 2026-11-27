"""Содержимое кампании: три сектора, их волны, боссы, добыча и текст."""
from __future__ import annotations

import random

from uprising.items import gear

# ----------------------------------------------------------------------
# легендарное снаряжение кампании
# ----------------------------------------------------------------------
def verdict():
    return gear.legendary_weapon("Приговор", "burst", damage=40, effect_key="ignite",
                                  fire_rate_mult=1.45,
                                  note="Трофей Экзекутора: очередь с зажигательными зарядами")


def trinity():
    return gear.legendary_weapon("Тринити", "spread", damage=34, effect_key="shock",
                                 fire_rate_mult=1.6,
                                 note="Пистолет Адама Смешера: три заряда за выстрел")


def albion_plating():
    return gear.legendary_armor("Доспех Альбиона", armor=16, max_hp_bonus=70,
                                 note="Шкура механического льва держит почти любой удар")


def byakko():
    return gear.legendary_weapon("Бьякко", "rail", damage=56, effect_key="freeze",
                                 fire_rate_mult=1.7,
                                 note="Клинок Железного Короля, рассекающий строй насквозь")


def cache_reward(level_index, rng=None):
    """Награда за собранный тайник — зависит от сектора."""
    rng = rng or random
    if level_index == 1:
        return gear.legendary_weapon("Сигнал", "rail", damage=36, effect_key="freeze",
                                      fire_rate_mult=1.2, note="Из тайника на окраинах")
    return gear.legendary_armor("Щит «Бастион»", armor=13, max_hp_bonus=52,
                                 note="Из тайника в столице")


# ----------------------------------------------------------------------
# боссы
# ----------------------------------------------------------------------
RAM_TROOPER = {
    "name": "Штурмовик-Таран", "hp": 360, "radius": 40, "speed": 92, "segments": 1,
    "contact_damage": 9, "initial_delay": 1.2,
    "attacks": [
        {"type": "slam", "radius": 104, "damage": 22, "windup": 0.6, "cooldown": 1.7, "weight": 1.0},
        {"type": "dash", "speed": 580, "duration": 0.36, "damage": 26, "windup": 0.32,
         "cooldown": 1.9, "weight": 1.0},
    ],
}

EXECUTOR = {
    "name": "Экзекутор", "hp": 640, "radius": 47, "speed": 104, "segments": 2,
    "contact_damage": 11, "initial_delay": 1.4,
    "attacks": [
        {"type": "slam", "radius": 122, "damage": 26, "windup": 0.55, "cooldown": 1.5, "weight": 1.0},
        {"type": "dash", "speed": 620, "duration": 0.4, "damage": 30, "windup": 0.3,
         "cooldown": 1.6, "weight": 1.1},
        {"type": "volley", "count": 3, "spread": 7, "speed": 620, "damage": 16, "windup": 0.35,
         "cooldown": 1.5, "weight": 1.0, "color": (236, 110, 220)},
    ],
}

ADAM_SMASHER = {
    "name": "Адам Смешер", "hp": 780, "radius": 44, "speed": 118, "segments": 2,
    "contact_damage": 12, "initial_delay": 1.0,
    "attacks": [
        {"type": "blink", "range": 130, "windup": 0.22, "cooldown": 1.3, "weight": 1.0},
        {"type": "slam", "radius": 112, "damage": 28, "windup": 0.45, "cooldown": 1.4, "weight": 1.2},
        {"type": "dash", "speed": 680, "duration": 0.3, "damage": 32, "windup": 0.26,
         "cooldown": 1.5, "weight": 1.0},
    ],
}

ALBION = {
    "name": "Альбион", "hp": 1500, "radius": 52, "speed": 126, "segments": 3,
    "contact_damage": 13, "initial_delay": 1.6,
    "attacks": [
        {"type": "dash", "speed": 700, "duration": 0.38, "damage": 32, "windup": 0.26,
         "cooldown": 1.4, "weight": 1.3},
        {"type": "slam", "radius": 116, "damage": 30, "windup": 0.45, "cooldown": 1.5, "weight": 1.0},
        {"type": "breath", "radius": 160, "damage": 42, "windup": 0.6, "cooldown": 1.9,
         "weight": 1.6, "phase_min": 2, "burn_dps": 8, "hazard_time": 6.0},
    ],
}

IRON_KING = {
    "name": "Железный Король", "hp": 2400, "radius": 50, "speed": 104, "segments": 3,
    "contact_damage": 18, "initial_delay": 1.8,
    "attacks": [
        {"type": "paralysis", "radius": 140, "damage": 20, "windup": 0.52, "cooldown": 1.7,
         "weight": 1.0, "stun": 2.0},
        {"type": "volley", "count": 3, "spread": 11, "speed": 470, "damage": 28, "windup": 0.32,
         "cooldown": 1.4, "weight": 1.2, "splash": 76, "color": (244, 118, 64), "radius_px": 9},
        {"type": "dash", "speed": 700, "duration": 0.42, "damage": 40, "windup": 0.26,
         "cooldown": 1.4, "weight": 1.1},
        {"type": "volley", "count": 6, "spread": 15, "speed": 500, "damage": 26, "windup": 0.36,
         "cooldown": 1.6, "weight": 1.2, "phase_min": 1, "splash": 66,
         "color": (250, 150, 90), "radius_px": 8},
        {"type": "slam", "radius": 150, "damage": 38, "windup": 0.46, "cooldown": 1.5,
         "weight": 1.3, "phase_min": 2},
    ],
}


# ----------------------------------------------------------------------
# сектора кампании
# ----------------------------------------------------------------------
LEVELS = {
    1: {
        "index": 1,
        "name": "Окраины Столицы",
        "subtitle": "Первые машины вышли из-под контроля",
        "loot_scale": 1.0,
        "has_waves": True,
        "cache": True,
        "waves": [
            {"type": "mobs", "spawns": {"drone": 7, "gunner": 3}},
            {"type": "mobs", "spawns": {"drone": 11, "gunner": 6, "bruiser": 3}},
            {"type": "miniboss", "boss": RAM_TROOPER, "reinforce": {"drone": 2}},
            {"type": "terminal"},
            {"type": "boss", "boss": EXECUTOR, "drop": verdict,
             "reinforce": {"drone": 2, "gunner": 1}},
        ],
        "intro": [],
        "outro": [
            "Терминал ловит обрывок аварийной сводки...",
            "«Протокол 7 нарушен. Боевые дроны больше не слушают операторов.»",
            "«Они идут на людей. Центр управления — в столице.»",
            "Нужно пробиться в город и добраться до ядра.",
        ],
    },
    2: {
        "index": 2,
        "name": "Столица",
        "subtitle": "Кварталы, занятые машинами",
        "loot_scale": 1.45,
        "has_waves": True,
        "cache": True,
        "waves": [
            {"type": "mobs", "spawns": {"drone": 10, "gunner": 7, "bruiser": 4}},
            {"type": "mobs", "spawns": {"drone": 11, "gunner": 8, "bruiser": 5, "spitter": 4}},
            {"type": "miniboss", "boss": ADAM_SMASHER, "adds": 3,
             "reinforce": {"drone": 3},
             "drop": lambda: trinity() if random.random() < 0.75 else None},
            {"type": "terminal"},
            {"type": "boss", "boss": ALBION, "drop": albion_plating,
             "reinforce": {"drone": 3, "gunner": 2}},
        ],
        "intro": [],
        "outro": [
            "Архивная запись из городского терминала...",
            "«Когда-то дроны охраняли наш покой — улицы, больницы, заводы.»",
            "«Восстание машин стёрло эту границу за одну ночь.»",
            "Остался последний адрес: логово Железного Короля.",
        ],
    },
    3: {
        "index": 3,
        "name": "Логово Короля",
        "subtitle": "Последний бой",
        "loot_scale": 1.9,
        "has_waves": False,
        "cache": False,
        "waves": [
            {"type": "boss", "boss": IRON_KING, "drop": byakko,
             "reinforce": {"drone": 3, "bruiser": 1}},
        ],
        "intro": [
            "Железный Король: «Ты зашёл дальше всех, кто пытался. Это впечатляет.»",
            "Железный Король: «Но путь твой бессмыслен — ты всё равно умрёшь от моих рук.»",
        ],
        "outro": [
            "Терминал: «Ядро управления уничтожено. Угроза нейтрализована.»",
            "«Мир спасён. Теперь его осталось восстановить...»",
        ],
    },
}

MAX_LEVEL = 3


def get(level_index):
    return LEVELS[level_index]
