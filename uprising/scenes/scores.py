"""Таблица рекордов."""
from __future__ import annotations

import pygame

from uprising import config, storage
from uprising.graphics import ui
from uprising.scenes.base import Scene


class ScoresScene(Scene):
    def enter(self, highlight=None, **kwargs):
        self.scores = storage.get_scores()
        self.highlight = highlight
        self.back = ui.Button((config.SCREEN_WIDTH // 2 - 110, 612, 220, 50), "Назад",
                               self.app.scenes.pop)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and getattr(event, "scancode", None) == pygame.KSCAN_ESCAPE:
            self.app.scenes.pop()
            return
        self.back.handle_event(event)

    def draw(self, surface):
        surface.fill(config.BG)
        ui.text(surface, "Рекорды", (config.SCREEN_WIDTH // 2, 110), 42, config.ACCENT,
                bold=True, center=True)

        panel = pygame.Rect(0, 0, 640, 440)
        panel.center = (config.SCREEN_WIDTH // 2, 360)
        ui.panel(surface, panel, fill=config.PANEL_DEEP)

        if not self.scores:
            ui.text(surface, "Пока ни одного забега", panel.center, 18, config.TEXT_DIM,
                    center=True)
        else:
            header_y = panel.y + 18
            ui.text(surface, "#", (panel.x + 26, header_y), 14, config.TEXT_DIM)
            ui.text(surface, "очки", (panel.x + 70, header_y), 14, config.TEXT_DIM)
            ui.text(surface, "секторы", (panel.x + 240, header_y), 14, config.TEXT_DIM)
            ui.text(surface, "сложность", (panel.x + 360, header_y), 14, config.TEXT_DIM)
            ui.text(surface, "дата", (panel.right - 26, header_y), 14, config.TEXT_DIM, right=True)

            for index, entry in enumerate(self.scores):
                y = panel.y + 46 + index * 36
                is_new = self.highlight == index + 1
                color = config.SUCCESS if is_new else (config.WARN if index == 0 else config.TEXT)
                if is_new:
                    ui.panel(surface, pygame.Rect(panel.x + 12, y - 6, panel.width - 24, 32),
                             fill=(28, 44, 34), border=config.SUCCESS, radius=6)
                ui.text(surface, f"{index + 1}", (panel.x + 26, y), 18, color, bold=True)
                ui.text(surface, f"{entry['score']}", (panel.x + 70, y), 18, color, bold=True)
                ui.text(surface, f"{entry.get('levels', 0)}/3", (panel.x + 248, y), 17, config.TEXT)
                ui.text(surface, entry.get("difficulty", "-"), (panel.x + 360, y), 16,
                        config.TEXT_DIM)
                ui.text(surface, entry.get("date", ""), (panel.right - 26, y), 15,
                        config.TEXT_DIM, right=True)

        self.back.draw(surface)
