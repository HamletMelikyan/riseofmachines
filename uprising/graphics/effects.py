"""Частицы, всплывающий урон и полноэкранные эффекты."""
from __future__ import annotations

import math
import random

import pygame

from uprising import config

_vignettes = {}


class Particles:
    """Лёгкая система частиц: искры от попаданий, обломки, дым."""

    def __init__(self):
        self.items = []

    def burst(self, pos, color, count=8, speed=160, life=0.45, size=3, spread=math.tau):
        base_angle = random.uniform(0, math.tau)
        for _ in range(count):
            angle = base_angle + random.uniform(-spread / 2, spread / 2)
            velocity = pygame.Vector2(math.cos(angle), math.sin(angle)) * random.uniform(0.4, 1.0) * speed
            self.items.append({
                "pos": pygame.Vector2(pos), "vel": velocity, "life": life,
                "max_life": life, "color": color, "size": size,
            })

    def trail(self, pos, color, life=0.25, size=2):
        self.items.append({
            "pos": pygame.Vector2(pos), "vel": pygame.Vector2(0, 0), "life": life,
            "max_life": life, "color": color, "size": size,
        })

    def update(self, dt):
        for p in self.items:
            p["life"] -= dt
            p["pos"] += p["vel"] * dt
            p["vel"] *= 0.90
        self.items = [p for p in self.items if p["life"] > 0]

    def draw(self, surface, camera):
        for p in self.items:
            frac = max(0.0, p["life"] / p["max_life"])
            sx, sy = camera.to_screen(p["pos"])
            if -20 < sx < config.SCREEN_WIDTH + 20 and -20 < sy < config.SCREEN_HEIGHT + 20:
                radius = max(1, int(p["size"] * frac))
                color = (*p["color"][:3], int(230 * frac))
                dot = pygame.Surface((radius * 2 + 2, radius * 2 + 2), pygame.SRCALPHA)
                pygame.draw.circle(dot, color, (radius + 1, radius + 1), radius)
                surface.blit(dot, (sx - radius, sy - radius))


class FloatingText:
    """Цифры урона и короткие подписи, всплывающие над миром."""

    def __init__(self):
        self.items = []

    def add(self, pos, text, color, life=0.8, rise=46):
        self.items.append({"pos": pygame.Vector2(pos), "text": text, "color": color,
                            "life": life, "max_life": life, "rise": rise})

    def update(self, dt):
        for item in self.items:
            item["life"] -= dt
        self.items = [i for i in self.items if i["life"] > 0]

    def draw(self, surface, camera, font_getter):
        for item in self.items:
            frac = item["life"] / item["max_life"]
            sx, sy = camera.to_screen(item["pos"])
            sy -= (1 - frac) * item["rise"]
            label = font_getter(15, True).render(item["text"], True, item["color"])
            label.set_alpha(int(255 * min(1.0, frac * 1.6)))
            surface.blit(label, label.get_rect(center=(sx, sy)))


def _vignette(color):
    if color in _vignettes:
        return _vignettes[color]
    w, h = config.SCREEN_WIDTH, config.SCREEN_HEIGHT
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    max_r = math.hypot(w / 2, h / 2)
    steps = 16
    for i in range(steps, 0, -1):
        frac = i / steps
        alpha = int(150 * (frac ** 3))
        radius = int(max_r * (0.5 + 0.5 * frac))
        pygame.draw.circle(surf, (*color, alpha), (w // 2, h // 2), radius,
                            width=int(max_r * 0.08) + 2)
    _vignettes[color] = surf
    return surf


def damage_vignette(surface, intensity):
    if intensity <= 0:
        return
    vg = _vignette((200, 24, 24)).copy()
    vg.set_alpha(int(255 * min(1.0, intensity)))
    surface.blit(vg, (0, 0))


def low_hp_vignette(surface, hp_fraction):
    if hp_fraction >= 0.28:
        return
    pulse = 0.5 + 0.5 * math.sin(pygame.time.get_ticks() / 210)
    strength = (0.28 - hp_fraction) / 0.28
    vg = _vignette((165, 0, 0)).copy()
    vg.set_alpha(int(120 * strength * pulse))
    surface.blit(vg, (0, 0))


def alarm_vignette(surface):
    pulse = 0.5 + 0.5 * math.sin(pygame.time.get_ticks() / 320)
    vg = _vignette((190, 40, 20)).copy()
    vg.set_alpha(int(70 * pulse))
    surface.blit(vg, (0, 0))
