"""Процедурная генерация сектора: у каждого уровня свой приём застройки.

Общая схема: рамка стен -> застройка по теме уровня -> расчистка зоны высадки
-> волновой обход из центра, чтобы отрезанные карманы не стали ловушками.
"""
from __future__ import annotations

import math
import random

from uprising import config
from uprising.algorithms import grid
from uprising.algorithms.noise import fractal_noise
from uprising.world import tiles
from uprising.world.sector import Sector

SPAWN_CLEAR_RADIUS = 4  # в клетках


def generate(level_index, seed):
    width, height = config.SECTOR_SIZE.get(level_index, (44, 28))
    sector = Sector(width, height, theme=level_index)
    rng = random.Random(seed * 7919 + level_index)

    _frame(sector)
    if level_index == 1:
        _outskirts(sector, rng, seed)
    elif level_index == 2:
        _capital(sector, rng)
    else:
        _lair(sector, rng)

    _clear_landing_zone(sector)
    _drop_unreachable(sector)
    sector.refresh_passability()
    return sector


# ----------------------------------------------------------------------
def _frame(sector):
    for x in range(sector.width):
        sector.set_tile(x, 0, tiles.WALL)
        sector.set_tile(x, sector.height - 1, tiles.WALL)
    for y in range(sector.height):
        sector.set_tile(0, y, tiles.WALL)
        sector.set_tile(sector.width - 1, y, tiles.WALL)


def _outskirts(sector, rng, seed):
    """Окраины: обломки по шуму плюс редкие остовы зданий."""
    for y in range(2, sector.height - 2):
        for x in range(2, sector.width - 2):
            value = fractal_noise(seed, x, y, octaves=3, scale=0.16)
            if value > 0.68:
                sector.set_tile(x, y, tiles.WALL)
            elif value > 0.60:
                sector.set_tile(x, y, tiles.RUBBLE)
            elif value < 0.18:
                sector.set_tile(x, y, tiles.SCORCH)

    for _ in range(rng.randint(4, 6)):
        w, h = rng.randint(3, 6), rng.randint(3, 5)
        x = rng.randint(2, sector.width - w - 3)
        y = rng.randint(2, sector.height - h - 3)
        _hollow_building(sector, x, y, w, h, rng)


def _capital(sector, rng):
    """Столица: кварталы зданий, между ними улицы."""
    block_w, block_h = 7, 6
    street = 3
    y = 2
    while y + block_h < sector.height - 2:
        x = 2
        while x + block_w < sector.width - 2:
            if rng.random() < 0.82:
                w = block_w - rng.randint(0, 2)
                h = block_h - rng.randint(0, 2)
                _hollow_building(sector, x, y, w, h, rng)
            x += block_w + street
        y += block_h + street

    for _ in range(rng.randint(6, 10)):
        x = rng.randint(2, sector.width - 3)
        y = rng.randint(2, sector.height - 3)
        if sector.tile_at(x, y) == tiles.FLOOR:
            sector.set_tile(x, y, tiles.RUBBLE)


def _lair(sector, rng):
    """Логово: арена с симметричными колоннами — место для манёвра боссу."""
    cx, cy = sector.width // 2, sector.height // 2
    for ring, step in ((5, 4), (9, 5)):
        for i in range(0, 360, 360 // step):
            x = int(cx + math.cos(math.radians(i)) * ring)
            y = int(cy + math.sin(math.radians(i)) * ring * 0.7)
            for ox in range(2):
                for oy in range(2):
                    sector.set_tile(x + ox, y + oy, tiles.WALL)

    for _ in range(rng.randint(8, 12)):
        x = rng.randint(3, sector.width - 4)
        y = rng.randint(3, sector.height - 4)
        if sector.tile_at(x, y) == tiles.FLOOR:
            sector.set_tile(x, y, tiles.SCORCH)


def _hollow_building(sector, x, y, w, h, rng):
    """Коробка стен с проёмом — внутрь можно зайти, но она делит пространство."""
    for ix in range(x, x + w):
        for iy in range(y, y + h):
            edge = ix in (x, x + w - 1) or iy in (y, y + h - 1)
            sector.set_tile(ix, iy, tiles.WALL if edge else tiles.FLOOR)

    side = rng.choice(("top", "bottom", "left", "right"))
    if side == "top":
        sector.set_tile(x + w // 2, y, tiles.FLOOR)
    elif side == "bottom":
        sector.set_tile(x + w // 2, y + h - 1, tiles.FLOOR)
    elif side == "left":
        sector.set_tile(x, y + h // 2, tiles.FLOOR)
    else:
        sector.set_tile(x + w - 1, y + h // 2, tiles.FLOOR)


def _clear_landing_zone(sector):
    """Центр всегда свободен: там появляется игрок и стоит терминал."""
    cx, cy = sector.width // 2, sector.height // 2
    for y in range(cy - SPAWN_CLEAR_RADIUS, cy + SPAWN_CLEAR_RADIUS + 1):
        for x in range(cx - SPAWN_CLEAR_RADIUS, cx + SPAWN_CLEAR_RADIUS + 1):
            if sector.in_bounds(x, y) and sector.tile_at(x, y) in tiles.BLOCKS_MOVEMENT:
                sector.set_tile(x, y, tiles.FLOOR)


def _drop_unreachable(sector):
    """Закрытые карманы превращаем в стены, чтобы там не появлялись враги и лут."""
    sector.refresh_passability()
    start = (sector.width // 2, sector.height // 2)
    reachable = grid.flood_fill(sector.passable, start)
    for y in range(sector.height):
        for x in range(sector.width):
            if sector.passable[y][x] and (x, y) not in reachable:
                sector.set_tile(x, y, tiles.WALL)
