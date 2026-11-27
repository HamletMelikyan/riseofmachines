"""Лут на земле: снаряжение, ремкомплекты и обрывки схемы тайника."""
from __future__ import annotations

import math

import pygame

from uprising import audio
from uprising.graphics import sprites
from uprising.items import rarity as rarity_mod

HEAL_AMOUNT = 18
LIFETIME = 42.0          # ненужный лут исчезает, чтобы сектор не зарастал хламом
BLINK_FROM = 8.0


class Pickup:
    def __init__(self, pos, item=None, kind="gear"):
        self.pos = pygame.Vector2(pos)
        self.kind = kind          # "gear" | "heal" | "shard"
        self.item = item
        self.alive = True
        self.time_left = LIFETIME
        self.spawn_time = pygame.time.get_ticks() / 1000.0

        if kind == "heal":
            self.color = (236, 84, 96)
            self.sprite = sprites.pickup_icon(self.color, "heal")
        elif kind == "shard":
            self.color = (226, 200, 120)
            self.sprite = sprites.shard_icon()
        else:
            self.color = rarity_mod.COLORS.get(item["rarity"], (200, 200, 200))
            self.sprite = sprites.pickup_icon(self.color, item["type"])

    @property
    def label(self):
        if self.kind == "heal":
            return "Ремкомплект"
        if self.kind == "shard":
            return "Обрывок схемы"
        return f"{self.item['name']} · {rarity_mod.NAMES[self.item['rarity']]}"

    def update(self, dt):
        self.time_left -= dt
        if self.time_left <= 0:
            self.alive = False

    def try_collect(self, player, campaign=None):
        """Возвращает строку-событие для подсказки или None."""
        reach = player.hero.get("pickup_radius", 30) + player.radius
        if self.pos.distance_to(player.pos) > reach:
            return None

        if self.kind == "heal":
            player.heal(HEAL_AMOUNT)
            self.alive = False
            audio.play("pickup", 0.5)
            return "heal"
        if self.kind == "shard":
            self.alive = False
            audio.play("shard", 0.6)
            if campaign is not None:
                campaign["shards"] = campaign.get("shards", 0) + 1
            return "shard"

        if player.equip(self.item):
            self.alive = False
            audio.play("pickup", 0.5)
            return "equipped"
        return None

    def draw(self, surface, camera):
        # перед исчезновением предмет начинает мигать
        if self.time_left < BLINK_FROM and int(self.time_left * 6) % 2 == 0:
            return

        bob = math.sin(pygame.time.get_ticks() / 260.0 + self.spawn_time) * 4
        sx, sy = camera.to_screen(self.pos)
        glow_radius = 16
        glow = pygame.Surface((glow_radius * 2, glow_radius * 2), pygame.SRCALPHA)
        pygame.draw.circle(glow, (*self.color, 60), (glow_radius, glow_radius), glow_radius)
        surface.blit(glow, (sx - glow_radius, sy - glow_radius + bob))
        surface.blit(self.sprite, self.sprite.get_rect(center=(sx, sy + bob)))
