"""Главное меню."""
from __future__ import annotations

import math
import random

import pygame

from uprising import config
from uprising.game import campaign as campaign_mod
from uprising.graphics import ui
from uprising.scenes.base import Scene


class MenuScene(Scene):
    def enter(self, **kwargs):
        self.time = 0.0
        rng = random.Random(11)
        self.sparks = [
            {"x": rng.uniform(0, config.SCREEN_WIDTH), "y": rng.uniform(0, config.SCREEN_HEIGHT),
             "speed": rng.uniform(14, 42), "size": rng.uniform(1.2, 2.8), "phase": rng.uniform(0, 6.3)}
            for _ in range(52)
        ]
        self._build()

    def revealed(self):
        self._build()

    def _build(self):
        cx = config.SCREEN_WIDTH // 2
        width, height, gap = 348, 54, 13
        top = 282
        saved = campaign_mod.has_saved()
        subtitle = campaign_mod.summary(campaign_mod.load()) if saved else "нет сохранений"

        self.buttons = [
            ui.Button((cx - width // 2, top, width, height), "Новая игра", self._new_game),
            ui.Button((cx - width // 2, top + height + gap, width, height), "Продолжить",
                      self._continue, enabled=saved, subtitle=subtitle),
            ui.Button((cx - width // 2, top + 2 * (height + gap), width, height), "Рекорды",
                      self._scores),
            ui.Button((cx - width // 2, top + 3 * (height + gap), width, height), "Настройки",
                      self._settings),
            ui.Button((cx - width // 2, top + 4 * (height + gap), width, height), "Выход",
                      self.app.quit, accent=config.DANGER),
        ]

    # --- переходы ---------------------------------------------------------
    def _new_game(self):
        from uprising.scenes.difficulty import DifficultyScene
        self.app.scenes.push(DifficultyScene())

    def _continue(self):
        from uprising.scenes.gameplay import GameplayScene
        state = campaign_mod.load()
        if state:
            self.app.scenes.push(GameplayScene(), campaign=state, resume=True)

    def _scores(self):
        from uprising.scenes.scores import ScoresScene
        self.app.scenes.push(ScoresScene())

    def _settings(self):
        from uprising.scenes.settings import SettingsScene
        self.app.scenes.push(SettingsScene())

    # --- цикл --------------------------------------------------------------
    def handle_event(self, event):
        for button in self.buttons:
            button.handle_event(event)

    def update(self, dt):
        self.time += dt
        for spark in self.sparks:
            spark["y"] -= spark["speed"] * dt
            if spark["y"] < -8:
                spark["y"] = config.SCREEN_HEIGHT + 8

    def draw(self, surface):
        self._background(surface)
        ui.text(surface, config.TITLE, (config.SCREEN_WIDTH // 2, 158), 62, config.ACCENT,
                bold=True, center=True)
        ui.text(surface, "top-down аркада · город захвачен машинами",
                (config.SCREEN_WIDTH // 2, 212), 19, config.TEXT_DIM, center=True)
        for button in self.buttons:
            button.draw(surface)
        ui.text(surface, f"v{config.VERSION}", (14, config.SCREEN_HEIGHT - 24), 13, config.TEXT_DIM)
        ui.text(surface, "F11 — полный экран · M — звук",
                (config.SCREEN_WIDTH - 14, config.SCREEN_HEIGHT - 24), 13, config.TEXT_DIM,
                right=True)

    def _background(self, surface):
        surface.fill(config.BG)
        horizon = 626
        spacing = 48
        offset = int(self.time * 26) % spacing
        for y in range(horizon, config.SCREEN_HEIGHT + spacing, spacing):
            yy = y - offset
            if yy < horizon:
                continue
            fade = (yy - horizon) / max(1, config.SCREEN_HEIGHT - horizon)
            color = tuple(int(config.BG[i] + (46 - config.BG[i]) * fade + (0 if i != 2 else 14 * fade))
                          for i in range(3))
            pygame.draw.line(surface, color, (0, yy), (config.SCREEN_WIDTH, yy))
        for x in range(0, config.SCREEN_WIDTH + 1, spacing * 2):
            pygame.draw.line(surface, (26, 34, 46), (x, horizon), (x, config.SCREEN_HEIGHT))
        pygame.draw.line(surface, (40, 72, 94), (0, horizon), (config.SCREEN_WIDTH, horizon), 2)

        for spark in self.sparks:
            twinkle = 0.5 + 0.5 * math.sin(self.time * 2 + spark["phase"])
            radius = spark["size"] + 1.6
            dot = pygame.Surface((int(radius * 2 + 2), int(radius * 2 + 2)), pygame.SRCALPHA)
            pygame.draw.circle(dot, (*config.ACCENT, int(80 + 130 * twinkle)),
                                (int(radius + 1), int(radius + 1)), int(radius))
            surface.blit(dot, (spark["x"] - radius, spark["y"] - radius))
