"""Отрисовка сектора: рисуем только видимые клетки, плюс тонировка по тревоге."""
from __future__ import annotations

import pygame

from uprising import config
from uprising.graphics import sprites
from uprising.world import tiles

ALARM_TINT = (60, 0, 0, 46)
WALL_EDGE = {1: (108, 94, 78), 2: (92, 112, 142), 3: (116, 58, 58)}


def draw_sector(surface, sector, camera):
    view = camera.visible_rect
    shake_x, shake_y = camera.shake_offset
    x0 = max(0, view.left // config.TILE)
    y0 = max(0, view.top // config.TILE)
    x1 = min(sector.width - 1, (view.right // config.TILE) + 1)
    y1 = min(sector.height - 1, (view.bottom // config.TILE) + 1)

    for cy in range(y0, y1 + 1):
        row = sector.tiles[cy]
        screen_y = cy * config.TILE - camera.offset.y + shake_y
        for cx in range(x0, x1 + 1):
            tile = row[cx]
            texture = sprites.tile_texture(sector.theme, tile, config.TILE)
            surface.blit(texture, (cx * config.TILE - camera.offset.x + shake_x, screen_y))
            if tile == tiles.WALL and cy > 0 and sector.tiles[cy - 1][cx] != tiles.WALL:
                highlight = pygame.Rect(cx * config.TILE - camera.offset.x + shake_x,
                                         screen_y, config.TILE, 4)
                pygame.draw.rect(surface, WALL_EDGE.get(sector.theme, (100, 100, 110)), highlight)


def draw_alarm_tint(surface, alarm):
    if not alarm.active:
        return
    tint = pygame.Surface((config.SCREEN_WIDTH, config.SCREEN_HEIGHT), pygame.SRCALPHA)
    tint.fill(ALARM_TINT)
    surface.blit(tint, (0, 0))


def render_minimap(sector, size, player_pos=None, markers=()):
    """Маленькая схема сектора для экрана карты (Tab)."""
    scale = min(size[0] / sector.width, size[1] / sector.height)
    width = int(sector.width * scale)
    height = int(sector.height * scale)
    surf = pygame.Surface((width, height))
    surf.fill(config.PANEL_DEEP)

    colors = {
        tiles.FLOOR: (46, 52, 66),
        tiles.SCORCH: (40, 44, 56),
        tiles.WALL: (96, 110, 134),
        tiles.RUBBLE: (72, 82, 100),
    }
    cell = max(1, int(scale))
    for cy in range(sector.height):
        for cx in range(sector.width):
            color = colors.get(sector.tiles[cy][cx], (46, 52, 66))
            pygame.draw.rect(surf, color, (int(cx * scale), int(cy * scale), cell, cell))

    for pos, color, radius in markers:
        mx = int(pos[0] / config.TILE * scale)
        my = int(pos[1] / config.TILE * scale)
        pygame.draw.circle(surf, color, (mx, my), radius)

    if player_pos is not None:
        px = int(player_pos[0] / config.TILE * scale)
        py = int(player_pos[1] / config.TILE * scale)
        pygame.draw.circle(surf, config.ACCENT, (px, py), 5)
        pygame.draw.circle(surf, (255, 255, 255), (px, py), 2)

    pygame.draw.rect(surf, config.PANEL_BORDER, surf.get_rect(), width=2)
    return surf
