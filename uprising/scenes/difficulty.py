"""Выбор сложности перед новой кампанией."""
from __future__ import annotations

import pygame

from uprising import config
from uprising.game import campaign as campaign_mod
from uprising.game import difficulty as difficulty_mod
from uprising.graphics import ui
from uprising.scenes.base import Scene


class DifficultyScene(Scene):
    def enter(self, **kwargs):
        cx = config.SCREEN_WIDTH // 2
        width, height, gap = 380, 86, 20
        top = 262
        self.buttons = []
        for index, key in enumerate(difficulty_mod.ORDER):
            preset = difficulty_mod.get(key)
            subtitle = f"{preset['desc']} · жизней: {preset['lives']} · очки x{preset['score_mult']}"
            self.buttons.append(ui.Button(
                (cx - width // 2, top + index * (height + gap), width, height),
                preset["name"], lambda k=key: self._start(k), subtitle=subtitle))
        self.buttons.append(ui.Button((cx - 110, top + 3 * (height + gap) + 6, 220, 46),
                                       "Назад", self.app.scenes.pop))

    def _start(self, key):
        from uprising.scenes.gameplay import GameplayScene
        state = campaign_mod.new_campaign(key, seed=self.app.forced_seed)
        campaign_mod.save(state)
        self.app.scenes.pop()
        self.app.scenes.push(GameplayScene(), campaign=state)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and getattr(event, "scancode", None) == pygame.KSCAN_ESCAPE:
            self.app.scenes.pop()
            return
        for button in self.buttons:
            button.handle_event(event)

    def draw(self, surface):
        surface.fill(config.BG)
        ui.text(surface, "Выберите сложность", (config.SCREEN_WIDTH // 2, 170), 40,
                config.ACCENT, bold=True, center=True)
        ui.text(surface, "Сложность влияет на врагов, число жизней и ценность очков",
                (config.SCREEN_WIDTH // 2, 214), 16, config.TEXT_DIM, center=True)
        for button in self.buttons:
            button.draw(surface)
