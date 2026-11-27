"""Обычные враги. Ходят по flow-field, поэтому обходят стены, а не упираются в них."""
from __future__ import annotations

import pygame

from uprising import audio
from uprising.entities.projectile import Projectile
from uprising.entities.status import Status
from uprising.graphics import sprites

SEPARATION_PUSH = 46  # чтобы толпа не слипалась в одну точку


class Enemy:
    def __init__(self, stats, pos):
        self.stats = stats
        self.key = stats["key"]
        self.kind = stats["kind"]
        self.name = stats["name"]
        self.pos = pygame.Vector2(pos)
        self.radius = stats["radius"]
        self.max_hp = stats["hp"]
        self.hp = stats["hp"]
        self.alive = True
        self.status = Status()
        self.attack_timer = 0.3
        self.contact_timer = 0.0
        self.hit_flash = 0.0
        self.sprite = sprites.enemy_sprite(stats["sprite"], self.radius)

    # --- урон ------------------------------------------------------------
    def take_damage(self, amount, source=None):
        if amount <= 0 or not self.alive:
            return 0.0
        dealt = amount * self.status.damage_taken_mult
        self.hp -= dealt
        self.hit_flash = 0.09
        if self.hp <= 0:
            self.alive = False
            audio.play("enemy_death", 0.3)
        return dealt

    # --- движение и атака --------------------------------------------------
    def _navigate(self, dt, player, sector, flow_field, speed):
        """Шаг по полю направлений; если цель рядом — идём напрямую."""
        to_player = player.pos - self.pos
        distance = to_player.length()

        direction = pygame.Vector2(0, 0)
        if distance < 180 and sector.line_of_sight(self.pos, player.pos):
            direction = to_player.normalize() if distance else direction
        elif flow_field is not None:
            cell = sector.cell_of(self.pos)
            dx, dy = flow_field.direction(cell, sector.passable)
            if dx or dy:
                direction = pygame.Vector2(dx, dy).normalize()
                # подмешиваем смещение к центру клетки, чтобы не тереться об углы
                target = sector.center_of((cell[0] + dx, cell[1] + dy))
                to_target = target - self.pos
                if to_target.length_squared() > 0:
                    direction = (direction * 0.65 + to_target.normalize() * 0.35)
                    if direction.length_squared() > 0:
                        direction = direction.normalize()
            elif distance:
                direction = to_player.normalize()
        elif distance:
            direction = to_player.normalize()

        if direction.length_squared() > 0:
            self.pos += direction * speed * dt
            self.pos = sector.resolve_circle(self.pos, self.radius)
        return distance

    def separate(self, neighbours):
        """Мягкое расталкивание, чтобы враги не стояли друг в друге."""
        for other in neighbours:
            if other is self or not other.alive:
                continue
            delta = self.pos - other.pos
            distance = delta.length()
            overlap = self.radius + other.radius - distance
            if 0 < distance < self.radius + other.radius:
                self.pos += delta.normalize() * min(overlap, 4) * 0.5

    def update(self, dt, player, sector, flow_field, alarm_speed=1.0):
        self.status.update(dt, self)
        self.hit_flash = max(0.0, self.hit_flash - dt)
        self.contact_timer = max(0.0, self.contact_timer - dt)
        if not self.alive:
            return []
        if self.status.stunned:
            return []

        speed = self.stats["speed"] * self.status.speed_mult * alarm_speed
        projectiles = []

        if self.kind == "melee":
            distance = self._navigate(dt, player, sector, flow_field, speed)
            if distance <= self.stats["contact_range"] + player.radius and self.contact_timer <= 0:
                player.take_damage(self.stats["damage"], source="contact")
                self.contact_timer = self.stats["attack_cooldown"]
        else:
            distance = (player.pos - self.pos).length()
            keep = self.stats["keep_distance"]
            visible = sector.line_of_sight(self.pos, player.pos)

            if speed > 0:
                if not visible or distance > keep + 40:
                    self._navigate(dt, player, sector, flow_field, speed)
                elif distance < keep - 50:
                    away = (self.pos - player.pos)
                    if away.length_squared() > 0:
                        self.pos += away.normalize() * speed * 0.8 * dt
                        self.pos = sector.resolve_circle(self.pos, self.radius)

            self.attack_timer -= dt
            if self.attack_timer <= 0 and visible and distance < keep + 220:
                self.attack_timer = self.stats["attack_cooldown"]
                aim = player.pos - self.pos
                projectiles.append(Projectile(
                    self.pos, aim, self.stats["projectile_speed"], self.stats["damage"],
                    "enemy", color=(150, 240, 160) if self.key != "spitter" else (240, 170, 90),
                    radius=5 if self.key != "spitter" else 7,
                    splash=self.stats.get("splash", 0),
                    max_range=keep + 260,
                ))
        return projectiles

    # --- отрисовка ----------------------------------------------------------
    def draw(self, surface, camera):
        sx, sy = camera.to_screen(self.pos)
        rect = self.sprite.get_rect(center=(sx, sy))
        if self.hit_flash > 0:
            flash = self.sprite.copy()
            # RGB_ADD, а не RGBA_ADD: иначе подсветится и прозрачный фон спрайта
            flash.fill((130, 130, 130), special_flags=pygame.BLEND_RGB_ADD)
            surface.blit(flash, rect)
        else:
            surface.blit(self.sprite, rect)

        if self.status.ignite:
            pygame.draw.circle(surface, (250, 140, 60), (int(sx), int(sy)), self.radius + 4, width=2)
        elif self.status.freeze:
            pygame.draw.circle(surface, (130, 210, 255), (int(sx), int(sy)), self.radius + 4, width=2)

        if self.hp < self.max_hp:
            width = self.radius * 2
            bar = pygame.Rect(sx - width / 2, sy - self.radius - 12, width, 5)
            pygame.draw.rect(surface, (48, 18, 18), bar, border_radius=2)
            fill = bar.copy()
            fill.width = max(0, int(width * self.hp / self.max_hp))
            pygame.draw.rect(surface, (214, 62, 62), fill, border_radius=2)
