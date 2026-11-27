"""Процедурные спрайты: в проекте нет ни одной скачанной картинки.

Всё рисуется примитивами pygame один раз и кладётся в кэш по ключу.
"""
from __future__ import annotations

import math
import random

import pygame

_CACHE = {}


def cached(key, builder):
    if key not in _CACHE:
        _CACHE[key] = builder()
    return _CACHE[key]


def lighten(color, amount=40):
    return tuple(min(255, c + amount) for c in color[:3])


def darken(color, amount=40):
    return tuple(max(0, c - amount) for c in color[:3])


def _chassis(surface, center, radius, body, accent, plates=6):
    """Корпус робота: бронеплиты по кругу и светящееся ядро."""
    cx, cy = center
    pygame.draw.circle(surface, darken(body, 55), (cx, cy + 2), radius)
    pygame.draw.circle(surface, body, (cx, cy), radius)

    for i in range(plates):
        angle = (2 * math.pi / plates) * i + 0.3
        px = cx + math.cos(angle) * radius * 0.62
        py = cy + math.sin(angle) * radius * 0.62
        plate = max(2, int(radius * 0.26))
        pygame.draw.circle(surface, darken(body, 24), (int(px), int(py)), plate)

    pygame.draw.circle(surface, accent, (cx, cy), radius, width=max(2, radius // 9))
    pygame.draw.circle(surface, lighten(body, 28), (int(cx - radius * 0.32), int(cy - radius * 0.34)),
                       max(2, int(radius * 0.22)))


def _eye(surface, center, radius, color):
    cx, cy = center
    pygame.draw.circle(surface, darken(color, 90), (cx, cy), int(radius * 0.42))
    pygame.draw.circle(surface, color, (cx, cy), int(radius * 0.33))
    pygame.draw.circle(surface, lighten(color, 90), (cx, cy), max(1, int(radius * 0.15)))


def _spikes(surface, center, radius, color, count):
    cx, cy = center
    for i in range(count):
        angle = (2 * math.pi / count) * i
        tip = (cx + math.cos(angle) * (radius + radius * 0.3),
               cy + math.sin(angle) * (radius + radius * 0.3))
        base_a = (cx + math.cos(angle + 0.22) * radius * 0.92,
                  cy + math.sin(angle + 0.22) * radius * 0.92)
        base_b = (cx + math.cos(angle - 0.22) * radius * 0.92,
                  cy + math.sin(angle - 0.22) * radius * 0.92)
        pygame.draw.polygon(surface, color, [base_a, base_b, tip])


def robot(radius, body, accent, eye_color=(255, 70, 70), spikes=0, antenna=False):
    pad = int(radius * 0.55) + 6
    size = radius * 2 + pad * 2
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    center = (size // 2, size // 2)

    if spikes:
        _spikes(surf, center, radius, darken(accent, 30), spikes)
    if antenna:
        pygame.draw.line(surf, darken(accent, 20), (center[0], center[1] - radius),
                          (center[0], center[1] - radius - pad * 0.7), 3)
        pygame.draw.circle(surf, eye_color, (center[0], int(center[1] - radius - pad * 0.7)), 3)

    _chassis(surf, center, radius, body, accent)
    _eye(surf, center, radius, eye_color)
    return surf


def player_sprite(radius=17):
    return cached(("player", radius), lambda: robot(
        radius, (58, 128, 196), (158, 226, 255), eye_color=(130, 255, 205), antenna=True))


ENEMY_PALETTE = {
    "drone": ((186, 72, 62), (248, 150, 120)),
    "gunner": ((78, 150, 96), (168, 240, 170)),
    "bruiser": ((150, 96, 48), (238, 182, 92)),
    "spitter": ((120, 92, 176), (206, 174, 255)),
    "sentry": ((70, 118, 160), (170, 222, 255)),
    "miniboss": ((168, 94, 40), (255, 190, 96)),
    "boss": ((132, 44, 160), (236, 150, 255)),
}


def enemy_sprite(kind, radius):
    body, accent = ENEMY_PALETTE.get(kind, ((120, 120, 128), (200, 200, 210)))
    spikes = 9 if kind in ("miniboss", "boss") else (5 if kind == "bruiser" else 0)
    antenna = kind in ("gunner", "spitter")
    return cached(("enemy", kind, radius), lambda: robot(
        radius, body, accent, spikes=spikes, antenna=antenna))


def projectile_sprite(color, radius=5):
    def build():
        size = radius * 5
        surf = pygame.Surface((size, size), pygame.SRCALPHA)
        c = size // 2
        pygame.draw.circle(surf, (*color[:3], 60), (c, c), int(radius * 2.1))
        pygame.draw.circle(surf, (*color[:3], 130), (c, c), int(radius * 1.4))
        pygame.draw.circle(surf, color[:3], (c, c), radius)
        pygame.draw.circle(surf, lighten(color, 90), (c, c), max(1, radius // 2))
        return surf

    return cached(("proj", tuple(color[:3]), radius), build)


def terminal_sprite(size=50, active=True):
    def build():
        surf = pygame.Surface((size, size + 10), pygame.SRCALPHA)
        base = pygame.Rect(6, size - 12, size - 12, 16)
        pygame.draw.ellipse(surf, (0, 0, 0, 70), base)
        body = pygame.Rect(5, 4, size - 10, size - 14)
        pygame.draw.rect(surf, (42, 52, 64), body, border_radius=7)
        glow = (118, 248, 232) if active else (110, 118, 128)
        pygame.draw.rect(surf, glow, body, width=3, border_radius=7)
        screen = body.inflate(-16, -22)
        screen.y -= 3
        pygame.draw.rect(surf, (10, 58, 68) if active else (30, 32, 36), screen, border_radius=4)
        for i in range(3):
            y = screen.y + 6 + i * 7
            pygame.draw.line(surf, glow, (screen.x + 5, y), (screen.right - 7 - i * 4, y), 2)
        return surf

    return cached(("terminal", size, active), build)


def pickup_icon(color, kind="weapon", size=28):
    def build():
        surf = pygame.Surface((size, size), pygame.SRCALPHA)
        c = size // 2
        pygame.draw.circle(surf, (*color[:3], 55), (c, c), c - 1)
        if kind == "weapon":
            rect = pygame.Rect(5, 9, size - 10, size - 18)
            pygame.draw.rect(surf, darken(color, 70), rect, border_radius=3)
            pygame.draw.rect(surf, color[:3], rect.inflate(-5, -5), border_radius=2)
            pygame.draw.rect(surf, lighten(color, 60), rect, width=2, border_radius=3)
        elif kind == "armor":
            pts = [(c, 4), (size - 5, 10), (size - 8, size - 5), (c, size - 2),
                   (7, size - 5), (4, 10)]
            pygame.draw.polygon(surf, darken(color, 70), pts)
            pygame.draw.polygon(surf, color[:3], [(x, y * 0.94 + 1) for x, y in pts])
            pygame.draw.polygon(surf, lighten(color, 60), pts, width=2)
        else:  # аптечка
            pygame.draw.circle(surf, darken(color, 60), (c, c), c - 3)
            pygame.draw.circle(surf, color[:3], (c, c), c - 5)
            pygame.draw.rect(surf, (250, 250, 250), (c - 7, c - 2, 14, 5), border_radius=2)
            pygame.draw.rect(surf, (250, 250, 250), (c - 2, c - 7, 5, 14), border_radius=2)
        return surf

    return cached(("pickup", tuple(color[:3]), kind, size), build)


def shard_icon(size=26):
    """Обрывок схемы тайника."""
    def build():
        surf = pygame.Surface((size, size), pygame.SRCALPHA)
        pts = [(4, 6), (size - 7, 3), (size - 3, size - 8), (9, size - 4)]
        pygame.draw.polygon(surf, (218, 196, 120), pts)
        pygame.draw.polygon(surf, (140, 118, 58), pts, width=2)
        pygame.draw.line(surf, (120, 100, 48), (8, 12), (size - 9, 10), 2)
        pygame.draw.line(surf, (120, 100, 48), (8, 18), (size - 12, 17), 2)
        return surf

    return cached(("shard", size), build)


def tile_texture(theme, tile_type, size):
    """Текстура одной клетки: пол, стена, завал, гарь."""
    palettes = {
        1: {"floor": (40, 36, 32), "line": (56, 49, 42), "wall": (74, 64, 54), "rubble": (88, 78, 64)},
        2: {"floor": (26, 32, 44), "line": (36, 46, 62), "wall": (56, 68, 88), "rubble": (70, 80, 98)},
        3: {"floor": (30, 18, 20), "line": (48, 24, 26), "wall": (72, 34, 36), "rubble": (92, 48, 44)},
    }
    pal = palettes.get(theme, palettes[1])

    def build():
        surf = pygame.Surface((size, size))
        rng = random.Random(theme * 31 + tile_type * 7 + size)
        if tile_type == 1:  # стена
            surf.fill(pal["wall"])
            pygame.draw.rect(surf, darken(pal["wall"], 30), surf.get_rect(), width=3)
            for _ in range(3):
                x, y = rng.randint(4, size - 10), rng.randint(4, size - 10)
                pygame.draw.rect(surf, lighten(pal["wall"], 12), (x, y, rng.randint(5, 12), 4))
        elif tile_type == 2:  # завал
            surf.fill(pal["floor"])
            for _ in range(6):
                x, y = rng.randint(6, size - 6), rng.randint(6, size - 6)
                r = rng.randint(5, 12)
                pygame.draw.circle(surf, pal["rubble"], (x, y), r)
                pygame.draw.circle(surf, darken(pal["rubble"], 30), (x, y), r, width=2)
        elif tile_type == 3:  # гарь
            surf.fill(darken(pal["floor"], 10))
            for _ in range(5):
                x, y = rng.randint(2, size - 2), rng.randint(2, size - 2)
                pygame.draw.circle(surf, darken(pal["floor"], 22), (x, y), rng.randint(3, 9))
        else:  # пол
            surf.fill(pal["floor"])
            pygame.draw.line(surf, pal["line"], (0, 0), (size, 0))
            pygame.draw.line(surf, pal["line"], (0, 0), (0, size))
            for _ in range(2):
                x, y = rng.randint(0, size), rng.randint(0, size)
                pygame.draw.line(surf, pal["line"], (x, y), (x + rng.randint(4, 14), y))
        return surf

    return cached(("tile", theme, tile_type, size), build)
