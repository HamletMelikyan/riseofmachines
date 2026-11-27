"""Терминалы: ремонтная станция (чекпоинт), тайник и выход с уровня."""
from __future__ import annotations

import pygame

from uprising import audio, config
from uprising.graphics import sprites, ui

INTERACT_RADIUS = 54


class Terminal:
    def __init__(self, pos, kind="repair", prompt=None, on_use=None, requirement=None):
        self.pos = pygame.Vector2(pos)
        self.kind = kind                # "repair" | "exit" | "cache"
        self.on_use = on_use
        self.requirement = requirement  # callable() -> (ok, текст)
        self.used = False
        self.prompt = prompt or self._default_prompt()
        self.sprite = sprites.terminal_sprite(active=True)
        self.spent_sprite = sprites.terminal_sprite(active=False)

    def _default_prompt(self):
        if self.kind == "exit":
            return "E — двигаться дальше"
        if self.kind == "cache":
            return "E — вскрыть тайник"
        return "E — ремонт и улучшение"

    def in_range(self, player):
        return self.pos.distance_to(player.pos) <= INTERACT_RADIUS + player.radius

    def try_use(self, player):
        if self.used or not self.in_range(player):
            return False
        if self.requirement is not None:
            ok, _ = self.requirement()
            if not ok:
                return False
        self.used = True
        audio.play("terminal", 0.6)
        if self.on_use:
            self.on_use()
        return True

    def draw(self, surface, camera, player=None):
        sx, sy = camera.to_screen(self.pos)
        sprite = self.spent_sprite if self.used else self.sprite
        surface.blit(sprite, sprite.get_rect(midbottom=(sx, sy + 14)))

        if self.used or player is None:
            return

        glow = 0.5 + 0.5 * ui.pulse(1200, 0.0, 1.0)
        halo = pygame.Surface((INTERACT_RADIUS * 2, INTERACT_RADIUS * 2), pygame.SRCALPHA)
        pygame.draw.circle(halo, (90, 230, 215, int(40 * glow)),
                            (INTERACT_RADIUS, INTERACT_RADIUS), INTERACT_RADIUS)
        surface.blit(halo, (sx - INTERACT_RADIUS, sy - INTERACT_RADIUS))

        if self.in_range(player):
            label, color = self.prompt, config.SUCCESS
            if self.requirement is not None:
                ok, text = self.requirement()
                if not ok:
                    label, color = text, config.WARN
            rendered = ui.font(16, True).render(label, True, color)
            rect = rendered.get_rect(center=(sx, sy - 56))
            ui.panel(surface, rect.inflate(22, 12), fill=config.PANEL_DEEP, border=color, radius=7)
            surface.blit(rendered, rect)
