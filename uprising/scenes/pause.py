"""Пауза поверх игры."""
from __future__ import annotations

import pygame

from uprising import config
from uprising.graphics import ui
from uprising.scenes.base import Scene

CONTROLS = [
    ("WASD / стрелки", "движение"),
    ("ЛКМ", "огонь по курсору"),
    ("Пробел / Shift", "перекат с неуязвимостью"),
    ("E", "терминал, тайник, выход"),
    ("Tab", "карта сектора"),
    ("M / F11", "звук / полный экран"),
]


class PauseScene(Scene):
    opaque = False

    def enter(self, **kwargs):
        cx = config.SCREEN_WIDTH // 2
        width, height, gap = 300, 50, 14
        top = 380
        self.buttons = [
            ui.Button((cx - width // 2, top, width, height), "Продолжить", self.app.scenes.pop),
            ui.Button((cx - width // 2, top + height + gap, width, height), "Настройки",
                      self._settings),
            ui.Button((cx - width // 2, top + 2 * (height + gap), width, height), "Выйти в меню",
                      self._menu, accent=config.DANGER),
        ]
        self.backdrop = pygame.Surface((config.SCREEN_WIDTH, config.SCREEN_HEIGHT), pygame.SRCALPHA)
        self.backdrop.fill((0, 0, 0, 170))

    def _settings(self):
        from uprising.scenes.settings import SettingsScene
        self.app.scenes.push(SettingsScene())

    def _menu(self):
        self.app.scenes.pop_to_root()

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and getattr(event, "scancode", None) == pygame.KSCAN_ESCAPE:
            self.app.scenes.pop()
            return
        for button in self.buttons:
            button.handle_event(event)

    def draw(self, surface):
        surface.blit(self.backdrop, (0, 0))
        panel = pygame.Rect(0, 0, 520, 480)
        panel.center = (config.SCREEN_WIDTH // 2, config.SCREEN_HEIGHT // 2 + 20)
        ui.panel(surface, panel, fill=config.PANEL_DEEP)

        ui.text(surface, "Пауза", (config.SCREEN_WIDTH // 2, panel.y + 28), 36, config.TEXT,
                bold=True, center=True)
        for index, (keys, action) in enumerate(CONTROLS):
            y = panel.y + 92 + index * 26
            ui.text(surface, keys, (panel.x + 42, y), 16, config.ACCENT, bold=True)
            ui.text(surface, action, (panel.right - 42, y), 16, config.TEXT_DIM, right=True)

        for button in self.buttons:
            button.draw(surface)
