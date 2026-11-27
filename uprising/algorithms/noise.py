"""Детерминированный value-noise для процедурной генерации секторов.

Без внешних зависимостей: решётка псевдослучайных значений по seed +
сглаженная интерполяция между узлами, несколько октав для детализации.
"""
from __future__ import annotations

import math


def _hash01(seed, x, y):
    """Псевдослучайное значение 0..1, устойчивое для одной пары (x, y) и seed."""
    h = (x * 374_761_393 + y * 668_265_263 + seed * 2_246_822_519) & 0xFFFFFFFF
    h = (h ^ (h >> 13)) * 1_274_126_177 & 0xFFFFFFFF
    h = h ^ (h >> 16)
    return (h & 0xFFFFFF) / 0xFFFFFF


def _smooth(t):
    return t * t * (3 - 2 * t)


def value_noise(seed, x, y):
    """Сглаженный шум в точке (x, y) в координатах решётки."""
    x0, y0 = math.floor(x), math.floor(y)
    fx, fy = _smooth(x - x0), _smooth(y - y0)

    v00 = _hash01(seed, x0, y0)
    v10 = _hash01(seed, x0 + 1, y0)
    v01 = _hash01(seed, x0, y0 + 1)
    v11 = _hash01(seed, x0 + 1, y0 + 1)

    top = v00 + (v10 - v00) * fx
    bottom = v01 + (v11 - v01) * fx
    return top + (bottom - top) * fy


def fractal_noise(seed, x, y, octaves=3, persistence=0.5, scale=0.12):
    """Сумма нескольких октав шума, нормализованная в 0..1."""
    total = 0.0
    amplitude = 1.0
    frequency = scale
    max_value = 0.0
    for i in range(octaves):
        total += value_noise(seed + i * 101, x * frequency, y * frequency) * amplitude
        max_value += amplitude
        amplitude *= persistence
        frequency *= 2
    return total / max_value if max_value else 0.0
