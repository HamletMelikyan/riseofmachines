"""Таблицы добычи: что падает с обычных врагов, мини-боссов и боссов."""
from __future__ import annotations

import random

from uprising.items import gear
from uprising.items import rarity as rarity_mod

# базовые шансы для обычного врага (сумма < 1: остальное — пусто)
MOB_TABLE = (
    (rarity_mod.COMMON, 0.34),
    (rarity_mod.UNCOMMON, 0.20),
    (rarity_mod.RARE, 0.12),
    (rarity_mod.EPIC, 0.05),
)
HEAL_CHANCE = 0.07
SHARD_CHANCE = 0.05          # обрывок схемы тайника
ELITE_BONUS = 0.12           # мини-боссы и бойцы потолще щедрее


def roll_mob_drop(level_scale=1.0, bonus=0.0, rng=None):
    """Возвращает ('gear', item) / ('heal', None) / ('shard', None) / None."""
    rng = rng or random
    if rng.random() < HEAL_CHANCE:
        return ("heal", None)
    if rng.random() < SHARD_CHANCE:
        return ("shard", None)

    roll = rng.random()
    cursor = 0.0
    for rarity, chance in MOB_TABLE:
        cursor += chance + bonus * chance
        if roll < cursor:
            return ("gear", gear.make_item(rarity, level_scale, rng))
    return None


def roll_elite_drop(level_scale=1.0, rng=None):
    """Мини-босс: гарантированный предмет, редкость подтянута вверх."""
    rng = rng or random
    roll = rng.random()
    if roll < 0.45:
        rarity = rarity_mod.RARE
    elif roll < 0.85:
        rarity = rarity_mod.EPIC
    else:
        rarity = rarity_mod.LEGENDARY
    if rarity == rarity_mod.LEGENDARY:
        # случайная «малая» легендарка: мощная, но без именного эффекта
        weapon = gear.make_weapon(rarity_mod.EPIC, level_scale * 1.25, rng)
        weapon["rarity"] = rarity_mod.LEGENDARY
        weapon["name"] = "Трофейный " + weapon["name"].lower()
        return weapon
    return gear.make_item(rarity, level_scale * 1.1, rng)
