"""Бестиарий: характеристики всех обычных врагов и состав волн по уровням."""
from __future__ import annotations

BESTIARY = {
    "drone": {
        "name": "Дрон-резак", "kind": "melee", "sprite": "drone",
        "hp": 42, "speed": 190, "damage": 14, "radius": 15,
        "attack_cooldown": 0.6, "contact_range": 26, "xp": 5, "score": 40,
    },
    "bruiser": {
        "name": "Тяжёлый штурмовик", "kind": "melee", "sprite": "bruiser",
        "hp": 115, "speed": 126, "damage": 24, "radius": 21,
        "attack_cooldown": 0.9, "contact_range": 32, "xp": 11, "score": 95,
    },
    "gunner": {
        "name": "Стрелок", "kind": "ranged", "sprite": "gunner",
        "hp": 34, "speed": 134, "damage": 13, "radius": 15,
        "attack_cooldown": 0.85, "keep_distance": 250, "projectile_speed": 510,
        "xp": 7, "score": 55,
    },
    "spitter": {
        "name": "Миномётчик", "kind": "ranged", "sprite": "spitter",
        "hp": 52, "speed": 100, "damage": 20, "radius": 17,
        "attack_cooldown": 1.7, "keep_distance": 330, "projectile_speed": 330,
        "splash": 70, "xp": 12, "score": 110,
    },
    "sentry": {
        "name": "Турель", "kind": "ranged", "sprite": "sentry",
        "hp": 80, "speed": 0, "damage": 17, "radius": 18,
        "attack_cooldown": 1.2, "keep_distance": 420, "projectile_speed": 560,
        "xp": 9, "score": 85,
    },
}

# множитель сложности сектора: столица жёстче окраин, логово — ещё жёстче
LEVEL_SCALE = {1: 1.0, 2: 1.62, 3: 2.3}


def stats_for(key, level_index, difficulty=None):
    """Статы конкретного врага с учётом уровня и выбранной сложности."""
    base = BESTIARY[key]
    scale = LEVEL_SCALE.get(level_index, 1.0)
    hp_mult = difficulty["enemy_hp_mult"] if difficulty else 1.0
    damage_mult = difficulty["enemy_damage_mult"] if difficulty else 1.0

    stats = dict(base)
    stats["key"] = key
    stats["hp"] = round(base["hp"] * scale * hp_mult)
    stats["damage"] = round(base["damage"] * scale * damage_mult, 1)
    stats["xp"] = round(base["xp"] * (1 + (scale - 1) * 0.5))
    stats["score"] = round(base["score"] * scale)
    return stats
