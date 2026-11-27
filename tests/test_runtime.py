"""Интеграционные тесты: сектор целиком прогоняется ботом без графики."""
import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from uprising import config
from uprising.game import campaign as campaign_mod
from uprising.game.level import LevelRuntime
from uprising.game.score import Score

DT = 1 / 60


def make_runtime(level_index=1, difficulty="soldier", seed=4242, power=22.0):
    state = campaign_mod.new_campaign(difficulty, seed=seed)
    state["level"] = level_index
    campaign_mod.enter_level(state)
    hero = state["hero"]
    hero["damage_mult"] = power          # бот играет грубо, поэтому даём запас
    hero["fire_rate_mult"] = 4.0
    hero["max_hp"] = 900
    hero["hp"] = 900
    hero["armor"] = 12
    score = Score(state, 1.0)
    completed = {"value": False}

    def on_complete():
        completed["value"] = True

    runtime = LevelRuntime(state, score, on_complete=on_complete)
    return state, runtime, completed


def bot_controls(runtime):
    """Простейший бот: целится в ближайшую угрозу и держит дистанцию."""
    player = runtime.player
    targets = list(runtime.enemies) + list(runtime.adds)
    if runtime.miniboss:
        targets.append(runtime.miniboss)
    if runtime.boss:
        targets.append(runtime.boss)

    if targets:
        target = min(targets, key=lambda t: player.pos.distance_to(t.pos))
        aim = target.pos
        distance = player.pos.distance_to(target.pos)
        direction = (target.pos - player.pos)
        # бот всегда сокращает дистанцию: иначе он может залипнуть, стреляя в угол
        move = direction.normalize() if distance > 110 and direction.length_squared() else \
            pygame.Vector2(0, 0)
        shooting = True
    else:
        aim = player.pos + pygame.Vector2(1, 0)
        move = pygame.Vector2(0, 0)
        shooting = False

    return {"move": move, "aim": aim, "shooting": shooting, "dash": False}


def run_until(runtime, state, completed, max_seconds=180, auto_upgrade=True, auto_interact=True):
    from uprising.game import progression

    frames = int(max_seconds / DT)
    for _ in range(frames):
        if auto_upgrade and runtime.player.pending_upgrades > 0:
            card = progression.draw_cards(3, runtime.rng)[0]
            progression.apply_card(card, runtime.player.hero)
            runtime.player.pending_upgrades -= 1

        runtime.update(DT, bot_controls(runtime))

        if auto_interact:
            for terminal in runtime.terminals:
                if not terminal.used and terminal.in_range(runtime.player):
                    terminal.try_use(runtime.player)
            # подходим к активному терминалу, если бой закончен
            if not runtime.enemies and not runtime.adds and not runtime.boss and not runtime.miniboss:
                for terminal in runtime.terminals:
                    if not terminal.used and terminal.kind in ("repair", "exit"):
                        runtime.player.pos = pygame.Vector2(terminal.pos)
                        terminal.try_use(runtime.player)

        if completed["value"]:
            return True
        if not runtime.player.alive:
            runtime.player.revive(runtime.checkpoint)
    return False


class RuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((64, 64))

    def test_level_one_can_be_completed(self):
        state, runtime, completed = make_runtime(1)
        self.assertTrue(run_until(runtime, state, completed),
                         "первый сектор не удалось пройти за отведённое время")
        self.assertGreater(state["score"], 0)

    def test_level_two_miniboss_requires_adds(self):
        state, runtime, completed = make_runtime(2)
        # доходим до волны мини-босса
        for _ in range(int(120 / DT)):
            runtime.update(DT, bot_controls(runtime))
            if runtime.miniboss:
                break
            for terminal in runtime.terminals:
                if not terminal.used and terminal.kind == "repair":
                    runtime.player.pos = pygame.Vector2(terminal.pos)
                    terminal.try_use(runtime.player)
        self.assertIsNotNone(runtime.miniboss, "мини-босс так и не появился")
        self.assertTrue(runtime.miniboss.invulnerable)
        before = runtime.miniboss.hp
        runtime.miniboss.take_damage(500)
        self.assertEqual(runtime.miniboss.hp, before, "щит мини-босса не защитил")

        for add in runtime.adds:
            add.alive = False
        runtime.update(DT, bot_controls(runtime))
        runtime.update(DT, bot_controls(runtime))
        self.assertFalse(runtime.miniboss.invulnerable)

    def test_level_three_is_boss_only(self):
        state, runtime, completed = make_runtime(3)
        self.assertIsNotNone(runtime.boss)
        self.assertEqual(runtime.boss.name, "Железный Король")
        self.assertFalse(runtime.enemies)

    def test_walls_block_player_movement(self):
        state, runtime, _ = make_runtime(1)
        sector = runtime.sector
        player = runtime.player
        for _ in range(240):
            runtime.update(DT, {"move": pygame.Vector2(1, 0), "aim": player.pos,
                                 "shooting": False, "dash": False})
        cell = sector.cell_of(player.pos)
        self.assertTrue(sector.is_passable(*cell), "игрок оказался внутри стены")

    def test_boss_death_opens_exit(self):
        state, runtime, completed = make_runtime(3)
        runtime.boss.take_damage(runtime.boss.max_hp * 2)
        runtime.update(DT, bot_controls(runtime))
        exits = [t for t in runtime.terminals if t.kind == "exit"]
        self.assertTrue(exits, "после смерти босса не появился выход")

        runtime.player.pos = pygame.Vector2(exits[0].pos)
        exits[0].try_use(runtime.player)
        self.assertTrue(completed["value"])

    def test_player_damage_resets_streak(self):
        state, runtime, _ = make_runtime(1)
        runtime.score.kill(100)
        self.assertGreater(state["streak"], 0)
        runtime.player.take_damage(10, source="projectile")
        runtime.update(DT, bot_controls(runtime))
        self.assertEqual(state["streak"], 0)


if __name__ == "__main__":
    unittest.main()
