"""Сектор — сетка клеток уровня: проходимость, коллизии, видимость, поиск точек."""
from __future__ import annotations

import math

import pygame

from uprising import config
from uprising.world import tiles


class Sector:
    def __init__(self, width, height, theme=1):
        self.width = width
        self.height = height
        self.theme = theme
        self.tiles = [[tiles.FLOOR] * width for _ in range(height)]
        self._passable = [[True] * width for _ in range(height)]

    # --- базовые запросы -------------------------------------------------
    @property
    def pixel_size(self):
        return self.width * config.TILE, self.height * config.TILE

    def in_bounds(self, cx, cy):
        return 0 <= cx < self.width and 0 <= cy < self.height

    def tile_at(self, cx, cy):
        if not self.in_bounds(cx, cy):
            return tiles.WALL
        return self.tiles[cy][cx]

    def set_tile(self, cx, cy, value):
        if self.in_bounds(cx, cy):
            self.tiles[cy][cx] = value

    def refresh_passability(self):
        for y in range(self.height):
            row = self.tiles[y]
            prow = self._passable[y]
            for x in range(self.width):
                prow[x] = row[x] not in tiles.BLOCKS_MOVEMENT

    @property
    def passable(self):
        return self._passable

    def is_passable(self, cx, cy):
        if not self.in_bounds(cx, cy):
            return False
        return self._passable[cy][cx]

    def cell_of(self, pos):
        return int(pos[0]) // config.TILE, int(pos[1]) // config.TILE

    def center_of(self, cell):
        cx, cy = cell
        return pygame.Vector2((cx + 0.5) * config.TILE, (cy + 0.5) * config.TILE)

    # --- коллизии --------------------------------------------------------
    def resolve_circle(self, pos, radius, passes=4):
        """Выталкивает круг из стен. В углах одного прохода мало: выталкивание из
        одной клетки может вдавить тело в соседнюю, поэтому повторяем несколько раз."""
        pos = pygame.Vector2(pos)
        for _ in range(passes):
            if not self._push_once(pos, radius):
                break

        # страховка: если тело всё равно оказалось в стене, переносим на свободную клетку
        if not self.is_passable(*self.cell_of(pos)):
            free = self._nearest_free_cell(self.cell_of(pos))
            if free is not None:
                pos = self.center_of(free)

        w, h = self.pixel_size
        pos.x = max(radius, min(w - radius, pos.x))
        pos.y = max(radius, min(h - radius, pos.y))
        return pos

    def _push_once(self, pos, radius):
        """Один проход выталкивания. True, если что-то сдвинули."""
        moved = False
        cx, cy = self.cell_of(pos)
        span = int(radius // config.TILE) + 1
        for gy in range(cy - span, cy + span + 1):
            for gx in range(cx - span, cx + span + 1):
                if self.is_passable(gx, gy):
                    continue
                left, top = gx * config.TILE, gy * config.TILE
                nearest_x = max(left, min(pos.x, left + config.TILE))
                nearest_y = max(top, min(pos.y, top + config.TILE))
                dx, dy = pos.x - nearest_x, pos.y - nearest_y
                dist_sq = dx * dx + dy * dy
                if dist_sq >= radius * radius:
                    continue
                moved = True
                dist = math.sqrt(dist_sq)
                if dist > 0.0001:
                    push = (radius - dist) / dist
                    pos.x += dx * push
                    pos.y += dy * push
                else:
                    # центр ровно внутри клетки — выходим через ближайшую грань
                    to_left = pos.x - left
                    to_right = left + config.TILE - pos.x
                    to_top = pos.y - top
                    to_bottom = top + config.TILE - pos.y
                    smallest = min(to_left, to_right, to_top, to_bottom)
                    if smallest == to_left:
                        pos.x = left - radius
                    elif smallest == to_right:
                        pos.x = left + config.TILE + radius
                    elif smallest == to_top:
                        pos.y = top - radius
                    else:
                        pos.y = top + config.TILE + radius
        return moved

    def _nearest_free_cell(self, cell, max_ring=6):
        cx, cy = cell
        for ring in range(1, max_ring + 1):
            for dy in range(-ring, ring + 1):
                for dx in range(-ring, ring + 1):
                    if max(abs(dx), abs(dy)) != ring:
                        continue
                    if self.is_passable(cx + dx, cy + dy):
                        return (cx + dx, cy + dy)
        return None

    def blocks_projectile(self, pos):
        cx, cy = self.cell_of(pos)
        return self.tile_at(cx, cy) in tiles.BLOCKS_SIGHT

    def line_of_sight(self, start, end, step=config.TILE * 0.3):
        """Проверка прямой видимости тем же шагом, которым летят пули, —
        иначе враг «видит» цель там, где его выстрел упрётся в угол."""
        delta = pygame.Vector2(end) - pygame.Vector2(start)
        distance = delta.length()
        if distance < 1:
            return True
        direction = delta / distance
        travelled = step
        while travelled < distance:
            point = pygame.Vector2(start) + direction * travelled
            cx, cy = self.cell_of(point)
            if self.tile_at(cx, cy) in tiles.BLOCKS_SIGHT:
                return False
            travelled += step
        return True

    # --- точки появления -------------------------------------------------
    def floor_cells(self):
        return [(x, y) for y in range(self.height) for x in range(self.width)
                if self._passable[y][x]]

    def random_spawn(self, rng, away_from=None, min_distance=320, candidates=None):
        """Случайная проходимая точка подальше от указанной позиции."""
        cells = candidates if candidates is not None else self.floor_cells()
        if not cells:
            w, h = self.pixel_size
            return pygame.Vector2(w / 2, h / 2)
        for _ in range(60):
            cell = cells[rng.randrange(len(cells))]
            pos = self.center_of(cell)
            if away_from is None or pos.distance_to(away_from) >= min_distance:
                return pos
        return self.center_of(cells[rng.randrange(len(cells))])
