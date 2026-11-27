"""Тесты правил баланса: броня, прокачка, живучесть лута, подкрепления босса."""
import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from uprising import config
from uprising.entities import bestiary
from uprising.entities.pickup import LIFETIME, Pickup
from uprising.entities.player import Player, new_hero
from uprising.game import campaign as campaign_mod
from uprising.game import difficulty as difficulty_mod
from uprising.game import levels
from uprising.game.level import REINFORCE_PERIOD, LevelRuntime
from uprising.game.score import Score
from uprising.items import gear
from uprising.items import rarity as rarity_mod
from uprising.world import generator

DT = 1 / 60


class ArmorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((64, 64))
        cls.sector = generator.generate(1, seed=7)

    def _player(self, armor):
        hero = new_hero()
        hero["armor"] = armor
        return Player(hero, self.sector.center_of((self.sector.width // 2, self.sector.height // 2)))

    def test_armor_reduces_in_proportion_not_flat(self):
        """Старое плоское вычитание делало обычных врагов безобидными."""
        player = self._player(armor=16)
        taken = player.take_damage(20, source="contact")
        expected = 20 * (1 - 16 / (16 + config.ARMOR_SOFTCAP))
        self.assertAlmostEqual(taken, expected, places=3)
        self.assertGreater(taken, 10, "броня не должна почти обнулять удар")

    def test_armor_never_makes_player_immune(self):
        player = self._player(armor=200)
        self.assertGreater(player.take_damage(14, source="contact"), 0.9)

    def test_more_armor_means_less_damage(self):
        weak = self._player(armor=0).take_damage(30, source="contact")
        strong = self._player(armor=30).take_damage(30, source="contact")
        self.assertLess(strong, weak)

    def test_common_enemy_hit_is_noticeable(self):
        """Обычный враг должен снимать заметную часть полоски, иначе бой скучный."""
        player = self._player(armor=0)
        player.equip(gear.make_armor(rarity_mod.RARE))
        stats = bestiary.stats_for("drone", 1, difficulty_mod.get("soldier"))
        taken = player.take_damage(stats["damage"], source="contact")
        self.assertGreater(taken / player.max_hp, 0.05)


class ProgressionPaceTests(unittest.TestCase):
    def test_level_up_curve_slows_down(self):
        hero = new_hero()
        player = Player.__new__(Player)      # нужен только расчёт опыта
        player.hero = hero
        player.pending_upgrades = 0
        steps = []
        for _ in range(5):
            steps.append(hero["xp_to_next"])
            player.gain_xp(hero["xp_to_next"])
        self.assertTrue(all(b > a for a, b in zip(steps, steps[1:])),
                         "каждый следующий уровень должен стоить дороже")
        self.assertGreater(steps[-1] / steps[0], 2.5)


class PickupLifetimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((64, 64))

    def test_ordinary_loot_expires(self):
        pickup = Pickup((0, 0), gear.make_weapon(rarity_mod.COMMON))
        pickup.update(LIFETIME + 1)
        self.assertFalse(pickup.alive)

    def test_reward_loot_stays(self):
        state = campaign_mod.new_campaign(seed=5)
        campaign_mod.enter_level(state)
        runtime = LevelRuntime(state, Score(state, 1.0))
        reward = runtime._add_reward(pygame.Vector2(100, 100), levels.verdict())
        reward.update(LIFETIME * 10)
        self.assertTrue(reward.alive, "награда за босса не должна исчезать")


class ReinforcementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((64, 64))

    def test_boss_calls_reinforcements(self):
        state = campaign_mod.new_campaign(seed=9)
        campaign_mod.enter_level(state)
        runtime = LevelRuntime(state, Score(state, 1.0))
        runtime._start_wave(len(runtime.spec["waves"]) - 1)      # волна с боссом
        self.assertIsNotNone(runtime.boss)
        self.assertTrue(runtime.reinforce)

        before = len(runtime.enemies)
        runtime._update_reinforcements(REINFORCE_PERIOD + 0.1)
        self.assertGreater(len(runtime.enemies), before)

    def test_no_reinforcements_without_boss(self):
        state = campaign_mod.new_campaign(seed=9)
        campaign_mod.enter_level(state)
        runtime = LevelRuntime(state, Score(state, 1.0))     # первая волна — обычная
        runtime._update_reinforcements(REINFORCE_PERIOD + 0.1)
        self.assertIsNone(runtime.reinforce)


class DifficultySpreadTests(unittest.TestCase):
    def test_presets_are_ordered(self):
        rookie = difficulty_mod.get("rookie")
        soldier = difficulty_mod.get("soldier")
        veteran = difficulty_mod.get("veteran")
        self.assertLess(rookie["enemy_damage_mult"], soldier["enemy_damage_mult"])
        self.assertLess(soldier["enemy_damage_mult"], veteran["enemy_damage_mult"])
        self.assertGreater(rookie["lives"], veteran["lives"])
        self.assertLess(rookie["score_mult"], veteran["score_mult"])

    def test_miniboss_hp_scales_once(self):
        """Раньше HP мини-босса умножался на сложность дважды."""
        pygame.init()
        pygame.display.set_mode((64, 64))
        state = campaign_mod.new_campaign("veteran", seed=3)
        campaign_mod.enter_level(state)
        runtime = LevelRuntime(state, Score(state, 1.0))
        runtime._start_wave(2)                               # волна с мини-боссом
        expected = levels.RAM_TROOPER["hp"] * difficulty_mod.get("veteran")["enemy_hp_mult"]
        self.assertAlmostEqual(runtime.miniboss.max_hp, round(expected), delta=1)

    def test_sector_scaling_grows(self):
        first = bestiary.stats_for("drone", 1)
        second = bestiary.stats_for("drone", 2)
        third = bestiary.stats_for("drone", 3)
        self.assertLess(first["hp"], second["hp"])
        self.assertLess(second["hp"], third["hp"])


if __name__ == "__main__":
    unittest.main()
