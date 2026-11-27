"""Снаряды игрока и врагов: летят, гаснут о стены, могут взрываться."""
from __future__ import annotations

import pygame

from uprising.graphics import sprites

DEFAULT_RANGE = 900


class Projectile:
    def __init__(self, pos, direction, speed, damage, owner, color=(255, 230, 120),
                 radius=5, effect=None, pierce=0, splash=0, max_range=DEFAULT_RANGE,
                 crit=False):
        self.pos = pygame.Vector2(pos)
        self.start = pygame.Vector2(pos)
        direction = pygame.Vector2(direction)
        if direction.length_squared() > 0:
            direction = direction.normalize()
        else:
            direction = pygame.Vector2(1, 0)
        self.direction = direction
        self.velocity = direction * speed
        self.damage = damage
        self.owner = owner            # "player" | "enemy"
        self.color = color
        self.radius = radius
        self.effect = effect
        self.pierce = pierce
        self.splash = splash
        self.max_range = max_range
        self.crit = crit
        self.alive = True
        self.hit_targets = set()
        self.sprite = sprites.projectile_sprite(color, radius)

    def update(self, dt, sector):
        self.pos += self.velocity * dt
        if self.pos.distance_to(self.start) > self.max_range:
            self.alive = False
            return
        if sector is not None and sector.blocks_projectile(self.pos):
            self.alive = False

    def register_hit(self, target=None):
        """Возвращает True, если снаряд после попадания исчез."""
        if target is not None:
            self.hit_targets.add(id(target))
        if self.pierce > 0:
            self.pierce -= 1
            return False
        self.alive = False
        return True

    def can_hit(self, target):
        return id(target) not in self.hit_targets

    def draw(self, surface, camera):
        sx, sy = camera.to_screen(self.pos)
        surface.blit(self.sprite, self.sprite.get_rect(center=(sx, sy)))
