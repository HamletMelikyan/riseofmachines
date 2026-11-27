"""Паттерны стрельбы: каждый архетип оружия ощущается по-своему.

Один выстрел описывается как (поворот в градусах, доля урона, радиус пули,
пробитие, радиус взрыва). Игрок просто разворачивает это в снаряды.
"""
from __future__ import annotations

Shot = tuple  # (angle, damage_mult, radius, pierce, splash)

PATTERNS = {
    # точный одиночный выстрел
    "single": [(0, 1.0, 5, 0, 0)],
    # короткая очередь с небольшим разбросом
    "burst": [(-4, 0.5, 4, 0, 0), (0, 0.5, 4, 0, 0), (4, 0.5, 4, 0, 0)],
    # веер дробовика: страшен вплотную, бесполезен издали
    "spread": [(-18, 0.32, 4, 0, 0), (-9, 0.32, 4, 0, 0), (0, 0.32, 4, 0, 0),
                (9, 0.32, 4, 0, 0), (18, 0.32, 4, 0, 0)],
    # пробивающий луч — прошивает очередь врагов насквозь
    "rail": [(0, 1.35, 7, 3, 0)],
    # ракета: меньше точности, зато урон по площади
    "rocket": [(0, 1.1, 8, 0, 72)],
}

RANGE_MULT = {
    "single": 1.0,
    "burst": 0.95,
    "spread": 0.55,
    "rail": 1.35,
    "rocket": 0.9,
}

SPEED_MULT = {
    "single": 1.0,
    "burst": 1.05,
    "spread": 0.9,
    "rail": 1.3,
    "rocket": 0.75,
}


def pattern_for(archetype):
    return PATTERNS.get(archetype, PATTERNS["single"])


def range_mult(archetype):
    return RANGE_MULT.get(archetype, 1.0)


def speed_mult(archetype):
    return SPEED_MULT.get(archetype, 1.0)
