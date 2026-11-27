"""Движок одного сектора: волны, бой, добыча, терминалы, тревога.

Сцена gameplay только рисует и передаёт управление — вся логика сектора тут.
"""
from __future__ import annotations

import random

import pygame

from uprising import audio, config
from uprising.algorithms.grid import FlowField
from uprising.algorithms.spatial_hash import SpatialHash
from uprising.entities import bestiary
from uprising.entities.boss import Boss
from uprising.entities.enemy import Enemy
from uprising.entities.pickup import Pickup
from uprising.entities.player import Player
from uprising.entities.terminal import Terminal
from uprising.game import difficulty as difficulty_mod
from uprising.game import levels, loot
from uprising.graphics.effects import FloatingText, Particles
from uprising.items import rarity as rarity_mod
from uprising.world import generator
from uprising.world.alarm import AlarmCycle

SPAWN_GAP = 0.3
WAVE_PAUSE = 1.1
FLOW_REBUILD = 0.22
CACHE_SHARDS = 3
REINFORCE_PERIOD = 7.0      # как часто босс зовёт подкрепление
REINFORCE_CAP = 9           # больше этого числа мобов одновременно не вызываем


class LevelRuntime:
    def __init__(self, campaign, score, on_complete=None):
        self.campaign = campaign
        self.score = score
        self.on_complete = on_complete
        self.difficulty = difficulty_mod.get(campaign.get("difficulty"))
        self.level_index = campaign["level"]
        self.spec = levels.get(self.level_index)
        self.rng = random.Random(campaign["seed"] * 31 + self.level_index)

        self.sector = generator.generate(self.level_index, campaign["seed"])
        self.spawn_cells = self.sector.floor_cells()
        center = self.sector.center_of((self.sector.width // 2, self.sector.height // 2))
        self.spawn_point = center

        self.player = Player(campaign["hero"], center)
        self.flow = FlowField(self.sector.width, self.sector.height)
        self.flow_timer = 0.0
        self.hash = SpatialHash(cell_size=config.TILE * 2)

        self.enemies = []
        self.adds = []
        self.boss = None
        self.miniboss = None
        self.projectiles = []
        self.pickups = []
        self.terminals = []
        self.particles = Particles()
        self.floating = FloatingText()
        self.alarm = AlarmCycle()

        self.wave_index = -1
        self.spawn_queue = []
        self.spawn_timer = 0.0
        self.wave_timer = 0.0
        self.awaiting_advance = False
        self.finished = False
        self.reinforce = None       # состав подкрепления текущего боя с боссом
        self.reinforce_timer = 0.0
        # в поздних секторах враги подходят чаще
        self.spawn_gap = SPAWN_GAP / (1 + 0.16 * (self.level_index - 1))

        self.toasts = []
        self.shake_request = 0.0
        self.checkpoint = pygame.Vector2(center)

        if self.spec.get("cache"):
            self._spawn_cache_terminal()
        self._start_wave(0)

    # ------------------------------------------------------------------
    # вспомогательное
    # ------------------------------------------------------------------
    def toast(self, text, color=None, duration=2.4):
        self.toasts.append({"text": text, "color": color or config.TEXT, "time": duration})

    def shake(self, power):
        self.shake_request = max(self.shake_request, power)

    def take_shake(self):
        value = self.shake_request
        self.shake_request = 0.0
        return value

    @property
    def active_boss(self):
        return self.boss or self.miniboss

    @property
    def wave_label(self):
        if not self.spec["has_waves"]:
            return self.spec["name"]
        total = len(self.spec["waves"])
        return f"Волна {min(self.wave_index + 1, total)}/{total} · {self.spec['name']}"

    def _spawn_position(self, min_distance=360):
        return self.sector.random_spawn(self.rng, self.player.pos, min_distance,
                                         candidates=self.spawn_cells)

    # ------------------------------------------------------------------
    # волны
    # ------------------------------------------------------------------
    def _start_wave(self, index):
        self.wave_index = index
        self.campaign["wave"] = index + 1
        wave = self.spec["waves"][index]
        kind = wave["type"]

        if kind == "mobs":
            queue = []
            for enemy_key, count in wave["spawns"].items():
                queue.extend([enemy_key] * count)
            self.rng.shuffle(queue)
            self.spawn_queue = queue
            self.spawn_timer = 0.0
            self.reinforce = None
            self.toast(f"Волна {index + 1}: противник на подходе", config.WARN)

        elif kind == "miniboss":
            spec = self._scaled_boss(dict(wave["boss"]))
            self.miniboss = Boss(f"mini{self.level_index}", spec["name"],
                                  self._spawn_position(420), spec,
                                  sprite_kind="miniboss")
            adds = wave.get("adds", 0)
            if adds:
                self.miniboss.invulnerable = True
                stats = bestiary.stats_for("bruiser", self.level_index, self.difficulty)
                for _ in range(adds):
                    self.adds.append(Enemy(stats, self._spawn_position(300)))
                self.toast(f"{spec['name']}: сначала уничтожьте приспешников", config.DANGER, 3.2)
            else:
                self.toast(f"{spec['name']} вышел на связь", config.DANGER, 3.0)
            self._arm_reinforcements(wave)
            audio.play("boss_roar", 0.7)
            self.alarm.trigger()

        elif kind == "terminal":
            self._spawn_repair_terminal()

        elif kind == "boss":
            spec = self._scaled_boss(dict(wave["boss"]))
            self.boss = Boss(f"boss{self.level_index}", spec["name"],
                              self._spawn_position(460), spec, sprite_kind="boss")
            self.toast(f"{spec['name']} вступает в бой", config.DANGER, 3.2)
            self._arm_reinforcements(wave)
            audio.play("boss_roar", 0.9)
            self.alarm.trigger()
            self.shake(10)

    def _arm_reinforcements(self, wave):
        """Босс периодически вызывает подмогу — бой перестаёт быть дуэлью."""
        self.reinforce = wave.get("reinforce")
        self.reinforce_timer = REINFORCE_PERIOD

    def _update_reinforcements(self, dt):
        if not self.reinforce or self.active_boss is None:
            return
        self.reinforce_timer -= dt
        if self.reinforce_timer > 0:
            return
        self.reinforce_timer = REINFORCE_PERIOD
        if len(self.enemies) >= REINFORCE_CAP:
            return
        for key, count in self.reinforce.items():
            for _ in range(count):
                stats = bestiary.stats_for(key, self.level_index, self.difficulty)
                self.enemies.append(Enemy(stats, self._spawn_position(300)))
        self.toast("Босс вызвал подкрепление", config.WARN, 2.0)

    def _scaled_boss(self, spec):
        spec = dict(spec)
        spec["hp"] = round(spec["hp"] * self.difficulty["enemy_hp_mult"])
        spec["contact_damage"] = spec.get("contact_damage", 8) * self.difficulty["enemy_damage_mult"]
        scaled_attacks = []
        for attack in spec.get("attacks", []):
            attack = dict(attack)
            if "damage" in attack:
                attack["damage"] = attack["damage"] * self.difficulty["enemy_damage_mult"]
            scaled_attacks.append(attack)
        spec["attacks"] = scaled_attacks
        return spec

    def _advance_wave(self):
        self.score.wave_cleared()
        if self.wave_index + 1 >= len(self.spec["waves"]):
            return
        self._start_wave(self.wave_index + 1)

    # ------------------------------------------------------------------
    # терминалы
    # ------------------------------------------------------------------
    def _spawn_repair_terminal(self):
        def use():
            self.player.heal(self.player.max_hp)
            self.player.pending_upgrades += 1
            self.checkpoint = pygame.Vector2(self.player.pos)
            self.toast("Ремонт завершён. Точка возрождения обновлена", config.SUCCESS, 3.0)
            self._advance_wave()

        self.terminals.append(Terminal(self.spawn_point, "repair", on_use=use))
        self.toast("Ремонтная станция активна в центре сектора", config.SUCCESS, 3.4)

    def _spawn_cache_terminal(self):
        def requirement():
            have = self.campaign.get("shards", 0)
            if have >= CACHE_SHARDS:
                return True, "E — вскрыть тайник"
            return False, f"Нужны обрывки схемы: {have}/{CACHE_SHARDS}"

        def use():
            reward = levels.cache_reward(self.level_index, self.rng)
            self._add_reward(self.player.pos + pygame.Vector2(40, 0), reward)
            self.score.shard_found()
            self.toast("Тайник вскрыт!", rarity_mod.COLORS[rarity_mod.LEGENDARY], 3.0)

        position = self.sector.random_spawn(self.rng, self.spawn_point, 520,
                                             candidates=self.spawn_cells)
        self.terminals.append(Terminal(position, "cache", on_use=use, requirement=requirement))

    def _spawn_exit_terminal(self, position):
        def use():
            self.finished = True
            if self.on_complete:
                self.on_complete()

        self.terminals.append(Terminal(position, "exit", on_use=use))
        self.toast("Открыт выход из сектора", config.ACCENT, 4.0)

    def interact(self):
        for terminal in self.terminals:
            if terminal.try_use(self.player):
                return True
        return False

    # ------------------------------------------------------------------
    # добыча и смерть врагов
    # ------------------------------------------------------------------
    def _add_reward(self, position, item):
        """Награда за босса не исчезает со временем, в отличие от рядового лута."""
        pickup = Pickup(position, item)
        pickup.time_left = float("inf")
        self.pickups.append(pickup)
        return pickup

    def _drop_from(self, position, elite=False):
        if elite:
            item = loot.roll_elite_drop(self.spec["loot_scale"], self.rng)
            self._add_reward(position, item)
            return
        result = loot.roll_mob_drop(self.spec["loot_scale"], self.alarm.loot_bonus, self.rng)
        if result is None:
            return
        kind, item = result
        jitter = pygame.Vector2(self.rng.uniform(-12, 12), self.rng.uniform(-12, 12))
        if kind == "gear":
            self.pickups.append(Pickup(position + jitter, item))
        else:
            self.pickups.append(Pickup(position + jitter, kind=kind))

    def _kill_enemy(self, enemy):
        self.player.gain_xp(enemy.stats["xp"])
        self.score.kill(enemy.stats["score"])
        self.particles.burst(enemy.pos, (240, 150, 90), count=12, speed=190)
        self._drop_from(enemy.pos)

    # ------------------------------------------------------------------
    # обновление
    # ------------------------------------------------------------------
    def update(self, dt, controls):
        self.alarm.update(dt)
        if self.alarm.just_changed:
            if self.alarm.active:
                audio.play("alarm", 0.55)
                self.toast("ТРЕВОГА: машины ускоряются, но и добыча богаче", config.DANGER, 3.0)
            else:
                self.toast("Тревога стихла", config.TEXT_DIM, 2.0)

        self._update_flow(dt)

        new_projectiles = self.player.update(dt, controls, self.sector)
        self.projectiles.extend(new_projectiles)
        if self.player.hit_events:
            self.player.hit_events = 0
            self.score.damage_taken()

        self._update_spawning(dt)
        self._update_reinforcements(dt)
        self._update_enemies(dt)
        self._update_bosses(dt)
        self._update_projectiles(dt)
        self._update_pickups(dt)

        self.particles.update(dt)
        self.floating.update(dt)
        self.score.update(dt)
        for toast in self.toasts:
            toast["time"] -= dt
        self.toasts = [t for t in self.toasts if t["time"] > 0]

        self._update_wave_state(dt)

    def _update_flow(self, dt):
        self.flow_timer -= dt
        if self.flow_timer <= 0:
            self.flow_timer = FLOW_REBUILD
            self.flow.rebuild(self.sector.passable, self.sector.cell_of(self.player.pos))

    def _update_spawning(self, dt):
        if self.wave_index < 0 or self.spec["waves"][self.wave_index]["type"] != "mobs":
            return
        self.spawn_timer -= dt
        if self.spawn_timer <= 0 and self.spawn_queue:
            key = self.spawn_queue.pop()
            stats = bestiary.stats_for(key, self.level_index, self.difficulty)
            self.enemies.append(Enemy(stats, self._spawn_position()))
            self.spawn_timer = self.spawn_gap

    def _update_enemies(self, dt):
        alarm_speed = self.alarm.speed_mult
        self.hash.rebuild(self.enemies + self.adds, lambda e: e.pos, lambda e: e.radius)

        for enemy in self.enemies + self.adds:
            self.projectiles.extend(
                enemy.update(dt, self.player, self.sector, self.flow, alarm_speed))
            enemy.separate(self.hash.query(enemy.pos, enemy.radius * 2))

        for enemy in [e for e in self.enemies if not e.alive]:
            self._kill_enemy(enemy)
        self.enemies = [e for e in self.enemies if e.alive]

        for add in [a for a in self.adds if not a.alive]:
            self._kill_enemy(add)
        self.adds = [a for a in self.adds if a.alive]

    def _update_bosses(self, dt):
        alarm_speed = self.alarm.speed_mult
        for boss, is_mini in ((self.miniboss, True), (self.boss, False)):
            if boss is None:
                continue
            if is_mini:
                boss.invulnerable = bool(self.adds)
            self.projectiles.extend(
                boss.update(dt, self.player, self.sector, self.flow, alarm_speed))
            for event, payload in boss.drain_events():
                if event == "shake":
                    self.shake(payload)
                elif event == "roar":
                    self.toast(f"{boss.name} входит в ярость!", config.DANGER, 2.4)

            if not boss.alive:
                self._on_boss_defeated(boss, is_mini)

    def _on_boss_defeated(self, boss, is_mini):
        self.particles.burst(boss.pos, (255, 190, 90), count=34, speed=300, life=0.8, size=5)
        self.shake(16)
        wave = self.spec["waves"][self.wave_index]
        drop_factory = wave.get("drop")

        if is_mini:
            self.miniboss = None
            self.player.gain_xp(55)
            self.score.kill(900)
            item = drop_factory() if drop_factory else None
            if item:
                self._add_reward(boss.pos, item)
                self.toast(f"Трофей: {item['name']}", rarity_mod.COLORS[item["rarity"]], 3.4)
            else:
                self._drop_from(boss.pos, elite=True)
            self.awaiting_advance = True
            self.wave_timer = WAVE_PAUSE
        else:
            self.boss = None
            self.player.gain_xp(140)
            self.score.kill(2600)
            self.score.level_cleared()
            if drop_factory:
                item = drop_factory()
                if item:
                    self._add_reward(boss.pos, item)
                    self.toast(f"Легендарный трофей: {item['name']}",
                                rarity_mod.COLORS[item["rarity"]], 4.0)
            self._spawn_exit_terminal(pygame.Vector2(boss.pos))

    def _update_projectiles(self, dt):
        targets = list(self.enemies) + list(self.adds)
        if self.miniboss:
            targets.append(self.miniboss)
        if self.boss:
            targets.append(self.boss)
        self.hash.rebuild(targets, lambda t: t.pos, lambda t: t.radius)

        for projectile in self.projectiles:
            projectile.update(dt, self.sector)
            if not projectile.alive:
                if projectile.splash:
                    self._explode(projectile, targets)
                continue

            if projectile.owner == "player":
                for target in self.hash.query(projectile.pos, projectile.radius + 36):
                    if not target.alive or not projectile.can_hit(target):
                        continue
                    if projectile.pos.distance_to(target.pos) <= projectile.radius + target.radius:
                        self._apply_hit(projectile, target)
                        if projectile.splash:
                            self._explode(projectile, targets)
                        if projectile.register_hit(target):
                            break
            else:
                player = self.player
                if projectile.pos.distance_to(player.pos) <= projectile.radius + player.radius:
                    dealt = player.take_damage(projectile.damage, source="projectile")
                    if dealt:
                        self.particles.burst(projectile.pos, (255, 120, 90), count=6, speed=140)
                    if projectile.splash:
                        self._explode(projectile, targets)
                    projectile.register_hit(player)

        self.projectiles = [p for p in self.projectiles if p.alive]

    def _apply_hit(self, projectile, target):
        dealt = target.take_damage(projectile.damage)
        if projectile.effect:
            target.status.apply_payload(projectile.effect)
        color = (255, 232, 140) if not projectile.crit else (255, 150, 70)
        self.floating.add(target.pos, f"{int(dealt)}", color, life=0.7)
        self.particles.burst(projectile.pos, projectile.color, count=5, speed=130, life=0.3, size=2)
        audio.play("hit", 0.18)

    def _explode(self, projectile, targets):
        radius = projectile.splash
        self.particles.burst(projectile.pos, (255, 170, 80), count=18, speed=260, life=0.5, size=4)
        audio.play("explosion", 0.4)
        self.shake(6)
        if projectile.owner == "player":
            for target in targets:
                if not target.alive or not projectile.can_hit(target):
                    continue
                if projectile.pos.distance_to(target.pos) <= radius + target.radius:
                    target.take_damage(projectile.damage * 0.6)
                    if projectile.effect:
                        target.status.apply_payload(projectile.effect)
        else:
            if projectile.pos.distance_to(self.player.pos) <= radius + self.player.radius:
                self.player.take_damage(projectile.damage * 0.6, source="splash")

    def _update_pickups(self, dt):
        for pickup in list(self.pickups):
            pickup.update(dt)
            if not pickup.alive:
                continue
            result = pickup.try_collect(self.player, self.campaign)
            if result == "heal":
                self.floating.add(self.player.pos, "+ремонт", config.SUCCESS)
            elif result == "shard":
                have = self.campaign.get("shards", 0)
                self.toast(f"Обрывок схемы {have}/{CACHE_SHARDS}", (226, 200, 120), 2.2)
                self.score.shard_found()
            elif result == "equipped":
                item = pickup.item
                self.toast(f"Взято: {item['name']}", rarity_mod.COLORS[item["rarity"]], 2.6)
        self.pickups = [p for p in self.pickups if p.alive]

    def _update_wave_state(self, dt):
        if self.wave_index < 0:
            return
        wave = self.spec["waves"][self.wave_index]

        if self.awaiting_advance:
            self.wave_timer -= dt
            if self.wave_timer <= 0:
                self.awaiting_advance = False
                self._advance_wave()
            return

        if wave["type"] == "mobs" and not self.spawn_queue and not self.enemies:
            self.awaiting_advance = True
            self.wave_timer = WAVE_PAUSE

    # ------------------------------------------------------------------
    # возрождение
    # ------------------------------------------------------------------
    def respawn_player(self):
        self.player.revive(self.checkpoint)
        self.projectiles = [p for p in self.projectiles if p.owner == "player"]
        self.toast(f"Резервное тело активировано. Жизней: {self.campaign['lives']}",
                   config.WARN, 3.0)

    # ------------------------------------------------------------------
    # отрисовка мира
    # ------------------------------------------------------------------
    def draw(self, surface, camera):
        from uprising.graphics import terrain
        terrain.draw_sector(surface, self.sector, camera)

        for terminal in self.terminals:
            terminal.draw(surface, camera, self.player)
        for pickup in self.pickups:
            pickup.draw(surface, camera)
        for enemy in self.enemies:
            enemy.draw(surface, camera)
        for add in self.adds:
            add.draw(surface, camera)
        if self.miniboss:
            self.miniboss.draw(surface, camera)
        if self.boss:
            self.boss.draw(surface, camera)
        self.player.draw(surface, camera)
        for projectile in self.projectiles:
            projectile.draw(surface, camera)
        self.particles.draw(surface, camera)

        from uprising.graphics import ui
        self.floating.draw(surface, camera, ui.font)

    def map_markers(self):
        markers = []
        for terminal in self.terminals:
            if not terminal.used:
                color = config.ACCENT if terminal.kind == "exit" else config.SUCCESS
                markers.append((terminal.pos, color, 4))
        for enemy in self.enemies + self.adds:
            markers.append((enemy.pos, (212, 86, 72), 2))
        boss = self.active_boss
        if boss:
            markers.append((boss.pos, config.WARN, 6))
        for pickup in self.pickups:
            markers.append((pickup.pos, pickup.color, 3))
        return markers
