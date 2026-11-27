"""Карта сектора по Tab."""
from __future__ import annotations

import pygame

from uprising import config
from uprising.graphics import terrain, ui
from uprising.scenes.base import Scene

LEGEND = [
    (config.ACCENT, "вы"),
    (config.SUCCESS, "терминал"),
    (config.WARN, "босс"),
    ((212, 86, 72), "противник"),
]


class MapScene(Scene):
    opaque = False

    def enter(self, runtime=None, **kwargs):
        self.runtime = runtime
        self.backdrop = pygame.Surface((config.SCREEN_WIDTH, config.SCREEN_HEIGHT), pygame.SRCALPHA)
        self.backdrop.fill((6, 8, 12, 242))
        self.surface = terrain.render_minimap(
            runtime.sector, (900, 480), runtime.player.pos, runtime.map_markers())
        self.timer = 0.0

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            self.app.scenes.pop()
        elif event.type == pygame.MOUSEBUTTONDOWN:
            self.app.scenes.pop()

    def update(self, dt):
        self.timer += dt
        if self.timer > 0.2:   # обновляем метки, пока карта открыта
            self.timer = 0.0
            self.surface = terrain.render_minimap(
                self.runtime.sector, (900, 480), self.runtime.player.pos,
                self.runtime.map_markers())

    def draw(self, surface):
        surface.blit(self.backdrop, (0, 0))
        ui.text(surface, f"Карта · {self.runtime.spec['name']}",
                (config.SCREEN_WIDTH // 2, 70), 34, config.ACCENT, bold=True, center=True)

        rect = self.surface.get_rect(center=(config.SCREEN_WIDTH // 2, config.SCREEN_HEIGHT // 2))
        ui.panel(surface, rect.inflate(24, 24), fill=config.PANEL_DEEP)
        surface.blit(self.surface, rect)

        legend_y = rect.bottom + 34
        start_x = config.SCREEN_WIDTH // 2 - (len(LEGEND) * 150) // 2
        for index, (color, label) in enumerate(LEGEND):
            x = start_x + index * 150
            pygame.draw.circle(surface, color, (x, legend_y), 6)
            ui.text(surface, label, (x + 14, legend_y - 9), 15, config.TEXT_DIM)

        ui.text(surface, "любая клавиша — закрыть", (config.SCREEN_WIDTH // 2, legend_y + 34),
                15, config.TEXT_DIM, center=True)
