"""Карты улучшений: после уровня и у терминала дают выбрать одну из трёх."""
from __future__ import annotations

import random

OFFENSE = "offense"
DEFENSE = "defense"
MOBILITY = "mobility"

CATEGORY_COLORS = {
    OFFENSE: (228, 96, 92),
    DEFENSE: (92, 168, 228),
    MOBILITY: (108, 220, 150),
}


def _bump(hero, key, amount, cap=None):
    value = hero[key] + amount
    if cap is not None:
        value = min(cap, value)
    hero[key] = round(value, 3)


CARDS = [
    {"id": "hp", "name": "Запас прочности", "desc": "+22 к максимальному HP",
     "category": DEFENSE,
     "apply": lambda hero: (_bump(hero, "max_hp", 22), hero.update(hp=hero["hp"] + 22))},
    {"id": "damage", "name": "Усиленные боеприпасы", "desc": "+16% урона",
     "category": OFFENSE, "apply": lambda hero: _bump(hero, "damage_mult", 0.16)},
    {"id": "fire_rate", "name": "Ускоренный затвор", "desc": "+15% скорострельности",
     "category": OFFENSE, "apply": lambda hero: _bump(hero, "fire_rate_mult", 0.15)},
    {"id": "crit", "name": "Точный прицел", "desc": "+7% к шансу крита",
     "category": OFFENSE, "apply": lambda hero: _bump(hero, "crit_chance", 0.07, cap=0.75)},
    {"id": "armor", "name": "Композитная обшивка", "desc": "+2.5 к броне",
     "category": DEFENSE, "apply": lambda hero: _bump(hero, "armor", 2.5)},
    {"id": "speed", "name": "Сервоускорители", "desc": "+9% скорости движения",
     "category": MOBILITY, "apply": lambda hero: _bump(hero, "speed_mult", 0.09)},
    {"id": "dash", "name": "Лёгкие приводы", "desc": "-13% к откату уклонения",
     "category": MOBILITY,
     "apply": lambda hero: hero.update(dash_cooldown_mult=round(max(0.4, hero["dash_cooldown_mult"] - 0.13), 3))},
    {"id": "magnet", "name": "Магнитный захват", "desc": "+30 к радиусу подбора",
     "category": MOBILITY, "apply": lambda hero: _bump(hero, "pickup_radius", 30)},
]


def draw_cards(count=3, rng=None):
    rng = rng or random
    return rng.sample(CARDS, k=min(count, len(CARDS)))


def apply_card(card, hero):
    card["apply"](hero)
