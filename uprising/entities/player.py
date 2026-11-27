"""Игрок: движение, рывок, стрельба по архетипу оружия, опыт и снаряжение."""
from __future__ import annotations

import math
import random

import pygame

from uprising import audio, config
from uprising.entities.projectile import Projectile
from uprising.entities.status import Status
from uprising.graphics import sprites
from uprising.items import firing, gear


def new_hero():
    """Чистый герой для новой кампании."""
    return {
        "max_hp": 100,
        "hp": 100,
        "level": 1,
        "xp": 0,
        "xp_to_next": 16,
        "damage_mult": 1.0,
        "speed_mult": 1.0,
        "fire_rate_mult": 1.0,
        "armor": 0.0,
        "crit_chance": 0.05,
        "dash_cooldown_mult": 1.0,
        "pickup_radius": 30.0,
        "weapon": None,
        "armor_item": None,
    }


class Player:
    def __init__(self, hero, pos):
        self.hero = hero
        self.pos = pygame.Vector2(pos)
        self.radius = config.PLAYER_RADIUS
        self.facing = pygame.Vector2(1, 0)
        self.status = Status()
        self.sprite = sprites.player_sprite(self.radius)

        self.fire_timer = 0.0
        self.dash_timer = 0.0
        self.dash_active = 0.0
        self.iframes = 0.0
        self.dash_direction = pygame.Vector2(1, 0)
        self._dash_held = False

        self.alive = True
        self.pending_upgrades = 0
        self.last_equip = None     # для подсказки «было -> стало»
        self.damage_flash = 0.0    # таймер красной виньетки
        self.hit_events = 0        # счётчик попаданий, который считывает сектор

    # --- производные характеристики --------------------------------------
    @property
    def max_hp(self):
        bonus = (self.hero.get("armor_item") or {}).get("max_hp_bonus", 0)
        return self.hero["max_hp"] + bonus

    @property
    def hp(self):
        return self.hero["hp"]

    @hp.setter
    def hp(self, value):
        self.hero["hp"] = max(0.0, min(self.max_hp, value))

    @property
    def armor(self):
        return self.hero["armor"] + (self.hero.get("armor_item") or {}).get("armor", 0)

    @property
    def speed(self):
        return config.PLAYER_SPEED * self.hero["speed_mult"] * self.status.speed_mult

    @property
    def weapon(self):
        return self.hero.get("weapon")

    @property
    def archetype(self):
        return (self.weapon or {}).get("archetype", "single")

    @property
    def damage(self):
        weapon_damage = (self.weapon or {}).get("damage", 0)
        return (config.PLAYER_BASE_DAMAGE + weapon_damage) * self.hero["damage_mult"]

    @property
    def fire_interval(self):
        weapon_mult = (self.weapon or {}).get("fire_rate_mult", 1.0)
        total = max(0.2, self.hero["fire_rate_mult"] * weapon_mult)
        return config.PLAYER_FIRE_COOLDOWN / total

    @property
    def dash_cooldown(self):
        return config.DASH_COOLDOWN * self.hero["dash_cooldown_mult"]

    @property
    def dashing(self):
        return self.dash_active > 0

    @property
    def invulnerable(self):
        return self.iframes > 0

    # --- снаряжение --------------------------------------------------------
    def equip(self, item, force=False):
        """Берём вещь, если она лучше текущей. Возвращает True, если надели."""
        slot = "weapon" if item["type"] == "weapon" else "armor_item"
        current = self.hero.get(slot)
        if not force and gear.power_score(item) <= gear.power_score(current):
            return False

        if slot == "armor_item":
            old_bonus = (current or {}).get("max_hp_bonus", 0)
            self.hero[slot] = item
            self.hero["hp"] = min(self.max_hp, self.hero["hp"] + item.get("max_hp_bonus", 0) - old_bonus)
        else:
            self.hero[slot] = item

        self.last_equip = {"slot": slot, "old": current, "new": item,
                            "rows": gear.compare(current, item)}
        return True

    def heal(self, amount):
        self.hp = self.hp + amount

    # --- урон и опыт -------------------------------------------------------
    def take_damage(self, amount, source=None):
        if amount <= 0 or not self.alive:
            return 0.0
        if source != "status" and self.invulnerable:
            return 0.0
        # броня режет урон в долях, а не вычитается: иначе хорошая броня делает
        # обычных врагов совершенно безобидными
        mitigation = self.armor / (self.armor + config.ARMOR_SOFTCAP)
        reduced = max(1.0, amount * (1.0 - mitigation)) * self.status.damage_taken_mult
        self.hp -= reduced
        if source != "status":
            self.damage_flash = 0.4
            self.hit_events += 1
            audio.play("player_hurt", 0.55)
        if self.hp <= 0:
            self.alive = False
        return reduced

    def gain_xp(self, amount):
        self.hero["xp"] += amount
        gained_level = False
        while self.hero["xp"] >= self.hero["xp_to_next"]:
            self.hero["xp"] -= self.hero["xp_to_next"]
            self.hero["level"] += 1
            self.hero["xp_to_next"] = round(self.hero["xp_to_next"] * 1.42 + 7)
            self.pending_upgrades += 1
            gained_level = True
        if gained_level:
            audio.play("levelup", 0.6)
        return gained_level

    def revive(self, pos):
        self.alive = True
        self.hp = self.max_hp
        self.status.clear()
        self.iframes = config.RESPAWN_IFRAMES
        self.pos = pygame.Vector2(pos)
        self.dash_active = 0.0

    # --- обновление ---------------------------------------------------------
    def update(self, dt, controls, sector):
        """controls: dict с move (Vector2), aim (Vector2 в мире), shooting, dash."""
        self.status.update(dt, self)
        self.fire_timer = max(0.0, self.fire_timer - dt)
        self.dash_timer = max(0.0, self.dash_timer - dt)
        self.iframes = max(0.0, self.iframes - dt)
        self.dash_active = max(0.0, self.dash_active - dt)
        self.damage_flash = max(0.0, self.damage_flash - dt)

        move = pygame.Vector2(controls["move"])
        if move.length_squared() > 0:
            move = move.normalize()

        dash_pressed = controls["dash"] and not self._dash_held
        self._dash_held = controls["dash"]
        if dash_pressed and self.dash_timer <= 0 and not self.status.stunned:
            self.dash_active = config.DASH_DURATION
            self.dash_timer = self.dash_cooldown
            self.iframes = max(self.iframes, config.DASH_IFRAMES)
            self.dash_direction = move if move.length_squared() > 0 else pygame.Vector2(self.facing)
            audio.play("dash", 0.45)

        if self.status.stunned:
            direction, speed_mult = pygame.Vector2(0, 0), 0.0
        elif self.dashing:
            direction, speed_mult = self.dash_direction, config.DASH_SPEED_MULT
        else:
            direction, speed_mult = move, 1.0

        if direction.length_squared() > 0:
            self.pos += direction * self.speed * speed_mult * dt
            self.pos = sector.resolve_circle(self.pos, self.radius)

        aim = pygame.Vector2(controls["aim"]) - self.pos
        if aim.length_squared() > 0:
            self.facing = aim.normalize()

        if controls["shooting"] and self.fire_timer <= 0 and not self.status.stunned:
            self.fire_timer = self.fire_interval
            return self._fire()
        return []

    def _fire(self):
        archetype = self.archetype
        base_damage = self.damage
        crit = random.random() < self.hero["crit_chance"]
        if crit:
            base_damage *= 2

        color = (255, 230, 120)
        if self.weapon:
            from uprising.items import rarity as rarity_mod
            color = rarity_mod.COLORS.get(self.weapon["rarity"], color)
        if archetype == "rail":
            color = (238, 248, 255)

        effect = (self.weapon or {}).get("effect")
        speed = config.PROJECTILE_SPEED * firing.speed_mult(archetype)
        max_range = 900 * firing.range_mult(archetype)

        shots = []
        for angle, damage_mult, radius, pierce, splash in firing.pattern_for(archetype):
            shots.append(Projectile(
                self.pos, self.facing.rotate(angle), speed, base_damage * damage_mult,
                "player", color=color, radius=radius, effect=effect, pierce=pierce,
                splash=splash, max_range=max_range, crit=crit,
            ))

        if crit:
            audio.play("crit", 0.4)
        elif archetype == "rail":
            audio.play("shoot_rail", 0.4)
        elif archetype in ("spread", "rocket"):
            audio.play("shoot_heavy", 0.38)
        else:
            audio.play("shoot", 0.34)
        return shots

    # --- отрисовка ----------------------------------------------------------
    def draw(self, surface, camera):
        sx, sy = camera.to_screen(self.pos)
        if self.invulnerable and int(pygame.time.get_ticks() / 70) % 2 == 0:
            return

        if self.dashing:
            trail = self.sprite.copy()
            trail.set_alpha(90)
            back = self.pos - self.dash_direction * 18
            bx, by = camera.to_screen(back)
            surface.blit(trail, trail.get_rect(center=(bx, by)))

        surface.blit(self.sprite, self.sprite.get_rect(center=(sx, sy)))

        angle = math.atan2(self.facing.y, self.facing.x)
        muzzle = (sx + math.cos(angle) * (self.radius + 12), sy + math.sin(angle) * (self.radius + 12))
        pygame.draw.line(surface, config.ACCENT, (sx, sy), muzzle, 3)
        pygame.draw.circle(surface, config.ACCENT, (int(muzzle[0]), int(muzzle[1])), 3)
