"""Три режима сложности: влияют на врагов, число жизней и ценность очков."""
from __future__ import annotations

PRESETS = {
    "rookie": {
        "key": "rookie", "name": "Стажёр", "desc": "Враги мягче, жизней больше",
        "enemy_hp_mult": 0.8, "enemy_damage_mult": 0.7,
        "score_mult": 0.8, "lives": 4,
    },
    "soldier": {
        "key": "soldier", "name": "Боец", "desc": "Задуманный баланс",
        "enemy_hp_mult": 1.0, "enemy_damage_mult": 1.0,
        "score_mult": 1.0, "lives": 3,
    },
    "veteran": {
        "key": "veteran", "name": "Ветеран", "desc": "Жёстко, но очки дороже",
        "enemy_hp_mult": 1.4, "enemy_damage_mult": 1.32,
        "score_mult": 1.6, "lives": 2,
    },
}

DEFAULT = "soldier"
ORDER = ("rookie", "soldier", "veteran")


def get(key):
    return PRESETS.get(key, PRESETS[DEFAULT])
