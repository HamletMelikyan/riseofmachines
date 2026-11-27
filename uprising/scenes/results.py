"""Итоговые экраны: сектор провален и кампания пройдена."""
from __future__ import annotations

import pygame

from uprising import audio, config, storage
from uprising.game import campaign as campaign_mod
from uprising.game import levels
from uprising.graphics import ui
from uprising.scenes.base import Scene


class SectorLostScene(Scene):
    """Жизни кончились: сектор начинается заново, кампания и очки остаются."""

    def enter(self, campaign=None, **kwargs):
        self.campaign = campaign
        self.level = levels.get(campaign["level"])
        cx = config.SCREEN_WIDTH // 2
        self.buttons = [
            ui.Button((cx - 140, 470, 280, 52), "Пройти заново", self._retry),
            ui.Button((cx - 140, 536, 280, 52), "В главное меню", self._menu,
                      accent=config.DANGER),
        ]
        audio.play("life_lost", 0.7)

    def _retry(self):
        from uprising.scenes.gameplay import GameplayScene
        self.app.scenes.pop()          # этот экран
        self.app.scenes.pop()          # проигранный сектор
        self.app.scenes.push(GameplayScene(), campaign=self.campaign, restore=True)

    def _menu(self):
        self.app.scenes.pop_to_root()

    def handle_event(self, event):
        for button in self.buttons:
            button.handle_event(event)

    def draw(self, surface):
        surface.fill((22, 11, 13))
        ui.text(surface, "Сектор потерян", (config.SCREEN_WIDTH // 2, 250), 48, config.DANGER,
                bold=True, center=True)
        ui.text(surface, f"{self.level['name']} придётся зачистить заново",
                (config.SCREEN_WIDTH // 2, 312), 20, config.TEXT, center=True)
        ui.text(surface, "Снаряжение вернётся к тому, с которым вы вошли в сектор",
                (config.SCREEN_WIDTH // 2, 346), 16, config.TEXT_DIM, center=True)

        panel = pygame.Rect(0, 0, 420, 70)
        panel.center = (config.SCREEN_WIDTH // 2, 408)
        ui.panel(surface, panel, fill=config.PANEL_DEEP)
        ui.text(surface, f"Очки кампании: {self.campaign['score']}",
                (panel.centerx, panel.centery - 10), 22, config.WARN, bold=True, center=True)
        ui.text(surface, f"лучшая серия: x{1 + 0.1 * self.campaign.get('best_streak', 0):.1f}",
                (panel.centerx, panel.centery + 16), 15, config.TEXT_DIM, center=True)

        for button in self.buttons:
            button.draw(surface)


class VictoryScene(Scene):
    """Кампания пройдена: результат уходит в таблицу рекордов."""

    def enter(self, campaign=None, **kwargs):
        self.campaign = campaign
        preset = campaign_mod.preset(campaign)
        self.rank = storage.submit_score(campaign["score"],
                                          campaign.get("levels_cleared", 3),
                                          preset["name"])
        campaign_mod.clear()
        audio.play("victory", 0.8)

        cx = config.SCREEN_WIDTH // 2
        self.buttons = [
            ui.Button((cx - 140, 500, 280, 52), "Таблица рекордов", self._scores),
            ui.Button((cx - 140, 566, 280, 52), "В главное меню", self._menu),
        ]

    def _scores(self):
        from uprising.scenes.scores import ScoresScene
        self.app.scenes.push(ScoresScene(), highlight=self.rank)

    def _menu(self):
        self.app.scenes.pop_to_root()

    def handle_event(self, event):
        for button in self.buttons:
            button.handle_event(event)

    def draw(self, surface):
        surface.fill((10, 18, 15))
        ui.text(surface, "Мир спасён", (config.SCREEN_WIDTH // 2, 190), 54, config.SUCCESS,
                bold=True, center=True)
        ui.text(surface, "Железный Король уничтожен. Теперь город нужно восстановить.",
                (config.SCREEN_WIDTH // 2, 248), 19, config.TEXT_DIM, center=True)

        panel = pygame.Rect(0, 0, 520, 180)
        panel.center = (config.SCREEN_WIDTH // 2, 380)
        ui.panel(surface, panel, fill=config.PANEL_DEEP)

        rows = [
            ("Очки кампании", f"{self.campaign['score']}"),
            ("Лучшая серия", f"x{1 + 0.1 * self.campaign.get('best_streak', 0):.1f}"),
            ("Сложность", campaign_mod.preset(self.campaign)["name"]),
            ("Место в рекордах", f"{self.rank}" if self.rank else "вне таблицы"),
        ]
        for index, (label, value) in enumerate(rows):
            y = panel.y + 26 + index * 34
            ui.text(surface, label, (panel.x + 32, y), 18, config.TEXT_DIM)
            ui.text(surface, value, (panel.right - 32, y), 19, config.TEXT, bold=True, right=True)

        for button in self.buttons:
            button.draw(surface)
