"""Камера: следит за игроком и не выпускает вид за границы сектора."""
from __future__ import annotations

import random

import pygame

from uprising import config


class Camera:
    def __init__(self, world_size):
        self.world_w, self.world_h = world_size
        self.offset = pygame.Vector2(0, 0)
        self.shake_time = 0.0
        self.shake_power = 0.0

    def follow(self, target_pos, smoothing=0.18):
        desired_x = target_pos.x - config.SCREEN_WIDTH / 2
        desired_y = target_pos.y - config.SCREEN_HEIGHT / 2
        self.offset.x += (desired_x - self.offset.x) * smoothing
        self.offset.y += (desired_y - self.offset.y) * smoothing
        self._clamp()

    def snap(self, target_pos):
        self.offset.x = target_pos.x - config.SCREEN_WIDTH / 2
        self.offset.y = target_pos.y - config.SCREEN_HEIGHT / 2
        self._clamp()

    def _clamp(self):
        self.offset.x = max(0, min(self.offset.x, max(0, self.world_w - config.SCREEN_WIDTH)))
        self.offset.y = max(0, min(self.offset.y, max(0, self.world_h - config.SCREEN_HEIGHT)))

    def add_shake(self, power, duration=0.25):
        self.shake_power = max(self.shake_power, power)
        self.shake_time = max(self.shake_time, duration)

    def update(self, dt):
        if self.shake_time > 0:
            self.shake_time = max(0.0, self.shake_time - dt)
            if self.shake_time == 0:
                self.shake_power = 0.0

    @property
    def shake_offset(self):
        if self.shake_time <= 0:
            return (0, 0)
        power = self.shake_power * (self.shake_time / 0.25)
        return (random.uniform(-power, power), random.uniform(-power, power))

    def to_screen(self, world_pos):
        sx, sy = self.shake_offset
        return (world_pos[0] - self.offset.x + sx, world_pos[1] - self.offset.y + sy)

    def to_world(self, screen_pos):
        return pygame.Vector2(screen_pos[0] + self.offset.x, screen_pos[1] + self.offset.y)

    @property
    def visible_rect(self):
        return pygame.Rect(int(self.offset.x), int(self.offset.y),
                            config.SCREEN_WIDTH, config.SCREEN_HEIGHT)
