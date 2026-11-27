"""Боссы и мини-боссы: один класс, атаки описываются данными из game/levels.

Каждая атака проходит цикл «замах -> удар -> откат»: по замаху игрок видит
круг на полу и успевает уйти перекатом. Фазы открываются по потере полос HP.
"""
from __future__ import annotations

import random

import pygame

from uprising import audio
from uprising.algorithms.fsm import StateMachine
from uprising.entities.projectile import Projectile
from uprising.entities.status import Status
from uprising.graphics import sprites


class Boss:
    def __init__(self, key, name, pos, spec, sprite_kind="boss"):
        self.key = key
        self.name = name
        self.pos = pygame.Vector2(pos)
        self.spec = spec
        self.radius = spec.get("radius", 46)
        self.max_hp = spec["hp"]
        self.hp = spec["hp"]
        self.segments = spec.get("segments", 1)
        self.base_speed = spec.get("speed", 90)
        self.speed_mult = 1.0
        self.contact_damage = spec.get("contact_damage", 8)
        self.attacks = spec.get("attacks", [])

        self.alive = True
        self.invulnerable = False
        self.status = Status()
        self.sprite = sprites.enemy_sprite(sprite_kind, self.radius)

        self.telegraphs = []
        self.hazards = []
        self.contact_timer = 0.0
        self.hit_flash = 0.0
        self.phase = 0
        self.current_attack = None
        self.dash_state = None

        self.fsm = StateMachine("approach", {
            "approach": self._state_approach,
            "windup": self._state_windup,
            "strike": self._state_strike,
            "recover": self._state_recover,
        })
        self.cooldown = spec.get("initial_delay", 1.4)
        self.pending_projectiles = []
        self.events = []   # ("roar"|"shake", payload) — сцена разбирает и реагирует

    # --- состояние ---------------------------------------------------------
    @property
    def hp_fraction(self):
        return max(0.0, self.hp / self.max_hp)

    def take_damage(self, amount, source=None):
        if self.invulnerable or amount <= 0 or not self.alive:
            return 0.0
        dealt = amount * self.status.damage_taken_mult
        self.hp -= dealt
        self.hit_flash = 0.09
        self._check_phase()
        if self.hp <= 0:
            self.alive = False
            audio.play("explosion", 0.7)
            self.events.append(("shake", 14))
        return dealt

    def _check_phase(self):
        if self.segments <= 1:
            return
        lost = int((1 - self.hp_fraction) * self.segments)
        if lost > self.phase and lost < self.segments:
            self.phase = lost
            self.speed_mult = 1.0 + 0.22 * self.phase
            audio.play("boss_roar", 0.8)
            self.events.append(("roar", self.phase))
            self.events.append(("shake", 10))

    # --- вспомогательное ----------------------------------------------------
    def _pick_attack(self):
        available = [a for a in self.attacks if self.phase >= a.get("phase_min", 0)]
        if not available:
            return None
        weights = [a.get("weight", 1.0) for a in available]
        total = sum(weights)
        roll = random.uniform(0, total)
        upto = 0.0
        for attack, weight in zip(available, weights):
            upto += weight
            if roll <= upto:
                return attack
        return available[-1]

    def _telegraph(self, pos, radius, duration, payload):
        self.telegraphs.append({
            "pos": pygame.Vector2(pos), "radius": radius, "time_left": duration,
            "total": duration, "payload": payload, "done": False,
        })

    def _navigate(self, dt, player, sector, flow_field, speed_mult=1.0):
        to_player = player.pos - self.pos
        distance = to_player.length()
        direction = pygame.Vector2(0, 0)
        if distance < 220 and sector.line_of_sight(self.pos, player.pos):
            if distance:
                direction = to_player.normalize()
        elif flow_field is not None:
            cell = sector.cell_of(self.pos)
            dx, dy = flow_field.direction(cell, sector.passable)
            if dx or dy:
                direction = pygame.Vector2(dx, dy).normalize()
            elif distance:
                direction = to_player.normalize()
        elif distance:
            direction = to_player.normalize()

        if direction.length_squared() > 0:
            self.pos += direction * self.base_speed * self.speed_mult * speed_mult * dt
            self.pos = sector.resolve_circle(self.pos, self.radius)

    # --- состояния FSM ------------------------------------------------------
    def _state_approach(self, _owner, dt, ctx):
        self._navigate(dt, ctx["player"], ctx["sector"], ctx["flow_field"], 0.65)
        self.cooldown -= dt
        if self.cooldown <= 0 and not self.invulnerable:
            attack = self._pick_attack()
            if attack:
                self.current_attack = attack
                self._begin_windup(ctx)
                return "windup"
        return None

    def _begin_windup(self, ctx):
        attack = self.current_attack
        player = ctx["player"]
        kind = attack["type"]
        if kind in ("slam", "paralysis", "breath"):
            self._telegraph(player.pos, attack["radius"], attack.get("windup", 0.55), attack)
        elif kind == "blink":
            audio.play("dash", 0.5)
        self.fsm.force("windup")

    def _state_windup(self, _owner, dt, ctx):
        attack = self.current_attack
        if attack is None:
            return "approach"
        windup = attack.get("windup", 0.4)
        if attack["type"] in ("slam", "paralysis", "breath"):
            # урон нанесёт телеграф, ждём пока он отработает
            if self.fsm.time_in_state >= windup:
                return "recover"
            return None
        if self.fsm.time_in_state >= windup:
            self._execute(ctx)
            return "strike"
        return None

    def _execute(self, ctx):
        attack = self.current_attack
        kind = attack["type"]
        player = ctx["player"]

        if kind == "dash":
            direction = player.pos - self.pos
            if direction.length_squared() == 0:
                direction = pygame.Vector2(1, 0)
            self.dash_state = {
                "dir": direction.normalize(), "speed": attack.get("speed", 580),
                "time_left": attack.get("duration", 0.38), "damage": attack["damage"],
                "hit": False,
            }
            audio.play("shoot_heavy", 0.45)
        elif kind == "volley":
            direction = player.pos - self.pos
            if direction.length_squared() == 0:
                direction = pygame.Vector2(1, 0)
            direction = direction.normalize()
            count = attack.get("count", 3)
            spread = attack.get("spread", 12)
            start = -spread * (count - 1) / 2
            for i in range(count):
                self.pending_projectiles.append(Projectile(
                    self.pos, direction.rotate(start + spread * i), attack.get("speed", 520),
                    attack["damage"], "enemy", color=attack.get("color", (240, 120, 80)),
                    radius=attack.get("radius_px", 7), splash=attack.get("splash", 0),
                    max_range=attack.get("range", 1000),
                ))
            audio.play("shoot_heavy", 0.4)
        elif kind == "blink":
            offset = pygame.Vector2(random.uniform(-1, 1), random.uniform(-1, 1))
            if offset.length_squared() == 0:
                offset = pygame.Vector2(1, 0)
            target = player.pos + offset.normalize() * attack.get("range", 120)
            self.pos = ctx["sector"].resolve_circle(target, self.radius)
            self.events.append(("shake", 5))

    def _state_strike(self, _owner, dt, ctx):
        if self.dash_state:
            dash = self.dash_state
            dash["time_left"] -= dt
            self.pos += dash["dir"] * dash["speed"] * dt
            self.pos = ctx["sector"].resolve_circle(self.pos, self.radius)
            player = ctx["player"]
            if not dash["hit"] and self.pos.distance_to(player.pos) <= self.radius + player.radius:
                player.take_damage(dash["damage"], source="boss")
                dash["hit"] = True
                self.events.append(("shake", 8))
            if dash["time_left"] <= 0:
                self.dash_state = None
                return "recover"
            return None
        return "recover"

    def _state_recover(self, _owner, dt, ctx):
        attack = self.current_attack or {}
        self._navigate(dt, ctx["player"], ctx["sector"], ctx["flow_field"], 0.35)
        if self.fsm.time_in_state >= attack.get("recover", 0.35):
            self.cooldown = attack.get("cooldown", 1.8)
            self.current_attack = None
            return "approach"
        return None

    # --- телеграфы и опасные зоны --------------------------------------------
    def _resolve_telegraphs(self, dt, player):
        for telegraph in self.telegraphs:
            telegraph["time_left"] -= dt
            if telegraph["time_left"] > 0 or telegraph["done"]:
                continue
            telegraph["done"] = True
            attack = telegraph["payload"]
            hit = player.pos.distance_to(telegraph["pos"]) <= telegraph["radius"] + player.radius
            if hit:
                player.take_damage(attack.get("damage", 0), source="boss")
                if attack["type"] == "paralysis":
                    player.status.apply_stun(attack.get("stun", 2.0))
                    audio.play("paralysis", 0.6)
            if attack["type"] == "breath":
                self.hazards.append({
                    "pos": pygame.Vector2(telegraph["pos"]), "radius": telegraph["radius"],
                    "time_left": attack.get("hazard_time", 4.5), "dps": attack.get("burn_dps", 5),
                })
                audio.play("ignite", 0.5)
            else:
                audio.play("explosion", 0.4)
            self.events.append(("shake", 9))
        self.telegraphs = [t for t in self.telegraphs if t["time_left"] > -0.25]

    def _update_hazards(self, dt, player):
        for hazard in self.hazards:
            hazard["time_left"] -= dt
            if player.pos.distance_to(hazard["pos"]) <= hazard["radius"]:
                player.status.apply_ignite(hazard["dps"], 3.0)
        self.hazards = [h for h in self.hazards if h["time_left"] > 0]

    # --- основной тик ---------------------------------------------------------
    def update(self, dt, player, sector, flow_field, alarm_speed=1.0):
        self.status.update(dt, self)
        self.hit_flash = max(0.0, self.hit_flash - dt)
        self.contact_timer = max(0.0, self.contact_timer - dt)
        if not self.alive:
            return []

        self._resolve_telegraphs(dt, player)
        self._update_hazards(dt, player)

        if self.status.stunned:
            return self._flush_projectiles()

        if not self.invulnerable and self.contact_timer <= 0:
            if self.pos.distance_to(player.pos) <= self.radius + player.radius:
                player.take_damage(self.contact_damage, source="boss")
                self.contact_timer = 0.6

        ctx = {"player": player, "sector": sector, "flow_field": flow_field,
               "alarm_speed": alarm_speed}
        self.fsm.update(self, dt, ctx)
        return self._flush_projectiles()

    def _flush_projectiles(self):
        out = self.pending_projectiles
        self.pending_projectiles = []
        return out

    def drain_events(self):
        out = self.events
        self.events = []
        return out

    # --- отрисовка -------------------------------------------------------------
    def draw(self, surface, camera):
        for hazard in self.hazards:
            hx, hy = camera.to_screen(hazard["pos"])
            glow = pygame.Surface((hazard["radius"] * 2, hazard["radius"] * 2), pygame.SRCALPHA)
            pygame.draw.circle(glow, (220, 110, 40, 90), (hazard["radius"], hazard["radius"]),
                                hazard["radius"])
            pygame.draw.circle(glow, (255, 170, 70, 150), (hazard["radius"], hazard["radius"]),
                                hazard["radius"], width=3)
            surface.blit(glow, (hx - hazard["radius"], hy - hazard["radius"]))

        for telegraph in self.telegraphs:
            tx, ty = camera.to_screen(telegraph["pos"])
            progress = 1 - max(0.0, telegraph["time_left"]) / telegraph["total"]
            kind = telegraph["payload"]["type"]
            color = (168, 112, 236) if kind == "paralysis" else (236, 86, 70)
            radius = telegraph["radius"]
            ring = pygame.Surface((radius * 2 + 6, radius * 2 + 6), pygame.SRCALPHA)
            center = (radius + 3, radius + 3)
            pygame.draw.circle(ring, (*color, 50), center, radius)
            pygame.draw.circle(ring, (*color, 220), center, max(2, int(radius * progress)), width=4)
            surface.blit(ring, (tx - radius - 3, ty - radius - 3))

        sx, sy = camera.to_screen(self.pos)
        rect = self.sprite.get_rect(center=(sx, sy))
        if self.hit_flash > 0:
            flash = self.sprite.copy()
            flash.fill((120, 120, 120), special_flags=pygame.BLEND_RGB_ADD)
            surface.blit(flash, rect)
        else:
            surface.blit(self.sprite, rect)

        if self.invulnerable:
            shield_radius = self.radius + 10
            shield = pygame.Surface((shield_radius * 2, shield_radius * 2), pygame.SRCALPHA)
            pygame.draw.circle(shield, (120, 180, 255, 120), (shield_radius, shield_radius),
                                shield_radius, width=3)
            surface.blit(shield, (sx - shield_radius, sy - shield_radius))
