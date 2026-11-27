"""Оружие и броня: генерация по редкости, эффекты, сравнение «было -> стало»."""
from __future__ import annotations

import random

from uprising.items import rarity as rarity_mod

EFFECTS = {
    "ignite": {
        "name": "Поджог",
        "weak": {"dps": 5, "duration": 2.0},
        "normal": {"dps": 9, "duration": 2.5},
        "strong": {"dps": 15, "duration": 3.0},
    },
    "freeze": {
        "name": "Заморозка",
        "weak": {"slow_mult": 0.75, "dmg_amp": 0.05, "duration": 2.0},
        "normal": {"slow_mult": 0.6, "dmg_amp": 0.1, "duration": 2.5},
        "strong": {"slow_mult": 0.45, "dmg_amp": 0.18, "duration": 3.0},
    },
    "shock": {
        "name": "Разряд",
        "weak": {"stun": 0.25, "duration": 0.25},
        "normal": {"stun": 0.45, "duration": 0.45},
        "strong": {"stun": 0.7, "duration": 0.7},
    },
}

# имя -> архетип стрельбы (см. items/firing.py)
WEAPON_POOL = {
    rarity_mod.COMMON: [("Пистолет", "single"), ("Автомат", "burst"), ("Обрез", "spread")],
    rarity_mod.UNCOMMON: [("Импульсник", "burst"), ("Картечница", "spread"), ("Маркер", "single")],
    rarity_mod.RARE: [("Плазменный пистолет", "single"), ("Импульсная винтовка", "burst"),
                      ("Разрядник", "spread")],
    rarity_mod.EPIC: [("Рельсотрон", "rail"), ("Квантовый дробовик", "spread"),
                      ("Ракетный модуль", "rocket")],
}

ARMOR_POOL = {
    rarity_mod.COMMON: ["Лёгкая броня", "Каркасный жилет"],
    rarity_mod.UNCOMMON: ["Пластинчатый жилет", "Служебная броня"],
    rarity_mod.RARE: ["Укреплённая броня", "Плазменный щит"],
    rarity_mod.EPIC: ["Экзо-броня", "Адаптивная броня"],
}

BASE_WEAPON_DAMAGE = 10
BASE_ARMOR = 4
BASE_ARMOR_HP = 10


def _effect_for(rarity, rng, forced_key=None):
    tier = rarity_mod.EFFECT_TIER.get(rarity)
    if tier is None:
        return None
    key = forced_key or rng.choice(list(EFFECTS.keys()))
    payload = dict(EFFECTS[key][tier])
    payload["key"] = key
    payload["name"] = EFFECTS[key]["name"]
    return payload


def make_weapon(rarity, level_scale=1.0, rng=None, effect_key=None):
    rng = rng or random
    name, archetype = rng.choice(WEAPON_POOL.get(rarity, WEAPON_POOL[rarity_mod.COMMON]))
    power = rarity_mod.POWER[rarity] * level_scale
    weapon = {
        "type": "weapon",
        "rarity": rarity,
        "name": name,
        "archetype": archetype,
        "damage": round(BASE_WEAPON_DAMAGE * power, 1),
        "fire_rate_mult": round(1.0 + 0.07 * rarity_mod.index(rarity), 2),
    }
    effect = _effect_for(rarity, rng, effect_key)
    if effect:
        weapon["effect"] = effect
    return weapon


def make_armor(rarity, level_scale=1.0, rng=None):
    rng = rng or random
    power = rarity_mod.POWER[rarity] * level_scale
    return {
        "type": "armor",
        "rarity": rarity,
        "name": rng.choice(ARMOR_POOL.get(rarity, ARMOR_POOL[rarity_mod.COMMON])),
        "armor": round(BASE_ARMOR * power, 1),
        "max_hp_bonus": round(BASE_ARMOR_HP * power, 1),
    }


def make_item(rarity, level_scale=1.0, rng=None, kind=None):
    rng = rng or random
    kind = kind or rng.choice(("weapon", "armor"))
    if kind == "weapon":
        return make_weapon(rarity, level_scale, rng)
    return make_armor(rarity, level_scale, rng)


def legendary_weapon(name, archetype, damage, effect_key=None, fire_rate_mult=1.4, note=""):
    weapon = {
        "type": "weapon",
        "rarity": rarity_mod.LEGENDARY,
        "name": name,
        "archetype": archetype,
        "damage": damage,
        "fire_rate_mult": fire_rate_mult,
        "note": note,
    }
    if effect_key:
        payload = dict(EFFECTS[effect_key]["strong"])
        payload["key"] = effect_key
        payload["name"] = EFFECTS[effect_key]["name"]
        weapon["effect"] = payload
    return weapon


def legendary_armor(name, armor, max_hp_bonus, note=""):
    return {
        "type": "armor",
        "rarity": rarity_mod.LEGENDARY,
        "name": name,
        "armor": armor,
        "max_hp_bonus": max_hp_bonus,
        "note": note,
    }


def power_score(item):
    """Грубая оценка полезности — нужна, чтобы решать, стоит ли менять вещь."""
    if item is None:
        return -1.0
    if item["type"] == "weapon":
        score = item["damage"] * item.get("fire_rate_mult", 1.0)
    else:
        score = item.get("armor", 0) * 2.5 + item.get("max_hp_bonus", 0) * 0.5
    if item.get("effect"):
        score *= 1.15
    return score + rarity_mod.index(item["rarity"]) * 0.5


def compare(old, new):
    """Строки сравнения для всплывающей подсказки при замене снаряжения."""
    rows = []
    if new["type"] == "weapon":
        fields = (("Урон", "damage", 1), ("Скорострельность", "fire_rate_mult", 2))
    else:
        fields = (("Броня", "armor", 1), ("Запас HP", "max_hp_bonus", 1))

    for label, key, digits in fields:
        new_value = new.get(key, 0)
        old_value = old.get(key, 0) if old else 0
        rows.append((label, round(old_value, digits), round(new_value, digits)))

    if new.get("effect"):
        rows.append(("Эффект", (old or {}).get("effect", {}).get("name", "нет"),
                      new["effect"]["name"]))
    return rows
