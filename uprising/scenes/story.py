"""Текстовые вставки между секторами."""
from __future__ import annotations

import pygame

from uprising import config
from uprising.graphics import ui
from uprising.scenes.base import Scene


class StoryScene(Scene):
    def enter(self, lines=None, on_finish=None, heading=None, **kwargs):
        self.lines = list(lines or ["..."])
        self.on_finish = on_finish
        self.heading = heading
        self.index = 0
        self.reveal = 0.0

    def _advance(self):
        full = len(self.lines[self.index])
        if self.reveal < full:
            self.reveal = full
            return
        self.index += 1
        self.reveal = 0.0
        if self.index >= len(self.lines):
            self.app.scenes.pop()
            if self.on_finish:
                self.on_finish()

    def handle_event(self, event):
        if event.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
            self._advance()

    def update(self, dt):
        if self.index < len(self.lines):
            self.reveal = min(len(self.lines[self.index]), self.reveal + dt * 46)

    def draw(self, surface):
        surface.fill(config.BG)
        if self.heading:
            ui.text(surface, self.heading, (config.SCREEN_WIDTH // 2, 210), 34, config.ACCENT,
                    bold=True, center=True)

        panel = pygame.Rect(config.SCREEN_WIDTH // 2 - 470, 300, 940, 180)
        ui.panel(surface, panel, fill=config.PANEL_DEEP)

        if self.index < len(self.lines):
            shown = self.lines[self.index][:int(self.reveal)]
            for offset, line in enumerate(ui.wrap(shown, 62)):
                ui.text(surface, line, (panel.centerx, panel.y + 60 + offset * 32), 21,
                        config.TEXT, center=True)

        ui.text(surface, f"{self.index + 1} / {len(self.lines)}",
                (panel.right - 20, panel.bottom - 30), 14, config.TEXT_DIM, right=True)
        ui.text(surface, "нажмите любую клавишу, чтобы продолжить",
                (config.SCREEN_WIDTH // 2, panel.bottom + 34), 16, config.TEXT_DIM, center=True)
