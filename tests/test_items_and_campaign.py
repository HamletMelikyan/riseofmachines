import os
import random
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from uprising.entities import bestiary
from uprising.game import campaign as campaign_mod
from uprising.game import difficulty as difficulty_mod
from uprising.game import levels, loot, progression
from uprising.game.score import Score
from uprising.items import firing, gear
from uprising.items import rarity as rarity_mod


class GearTests(unittest.TestCase):
    def test_rarity_increases_power(self):
        rng = random.Random(1)
        common = gear.make_weapon(rarity_mod.COMMON, rng=rng)
        epic = gear.make_weapon(rarity_mod.EPIC, rng=rng)
        self.assertGreater(epic["damage"], common["damage"])

    def test_common_has_no_effect_but_rare_does(self):
        rng = random.Random(2)
        self.assertIsNone(gear.make_weapon(rarity_mod.COMMON, rng=rng).get("effect"))
        self.assertIsNotNone(gear.make_weapon(rarity_mod.RARE, rng=rng).get("effect"))

    def test_power_score_prefers_better_gear(self):
        rng = random.Random(3)
        weak = gear.make_weapon(rarity_mod.COMMON, rng=rng)
        strong = gear.make_weapon(rarity_mod.EPIC, rng=rng)
        self.assertGreater(gear.power_score(strong), gear.power_score(weak))
        self.assertGreater(gear.power_score(weak), gear.power_score(None))

    def test_compare_rows_cover_both_items(self):
        rng = random.Random(4)
        old = gear.make_armor(rarity_mod.COMMON, rng=rng)
        new = gear.make_armor(rarity_mod.RARE, rng=rng)
        rows = gear.compare(old, new)
        self.assertTrue(any(label == "Броня" for label, _, _ in rows))

    def test_every_weapon_archetype_has_pattern(self):
        for pool in gear.WEAPON_POOL.values():
            for _name, archetype in pool:
                self.assertIn(archetype, firing.PATTERNS)

    def test_legendary_campaign_weapons_are_valid(self):
        for factory in (levels.verdict, levels.trinity, levels.byakko):
            item = factory()
            self.assertEqual(item["rarity"], rarity_mod.LEGENDARY)
            self.assertIn(item["archetype"], firing.PATTERNS)
            self.assertIn("effect", item)


class LootTests(unittest.TestCase):
    def test_mob_drop_shapes(self):
        rng = random.Random(5)
        seen = set()
        for _ in range(500):
            result = loot.roll_mob_drop(1.0, 0.0, rng)
            if result is None:
                seen.add("none")
                continue
            kind, item = result
            seen.add(kind)
            if kind == "gear":
                self.assertIn(item["type"], ("weapon", "armor"))
        self.assertIn("gear", seen)
        self.assertIn("none", seen)

    def test_elite_drop_always_returns_item(self):
        rng = random.Random(6)
        for _ in range(50):
            item = loot.roll_elite_drop(1.0, rng)
            self.assertIn(item["type"], ("weapon", "armor"))


class BestiaryTests(unittest.TestCase):
    def test_level_scaling_increases_stats(self):
        easy = bestiary.stats_for("drone", 1)
        hard = bestiary.stats_for("drone", 3)
        self.assertGreater(hard["hp"], easy["hp"])
        self.assertGreater(hard["damage"], easy["damage"])

    def test_difficulty_scaling_applies(self):
        rookie = bestiary.stats_for("drone", 1, difficulty_mod.get("rookie"))
        veteran = bestiary.stats_for("drone", 1, difficulty_mod.get("veteran"))
        self.assertLess(rookie["damage"], veteran["damage"])

    def test_all_wave_enemies_exist(self):
        for level in levels.LEVELS.values():
            for wave in level["waves"]:
                for key in wave.get("spawns", {}):
                    self.assertIn(key, bestiary.BESTIARY)


class CampaignTests(unittest.TestCase):
    def test_new_campaign_defaults(self):
        state = campaign_mod.new_campaign("veteran", seed=10)
        self.assertEqual(state["level"], 1)
        self.assertEqual(state["lives"], difficulty_mod.get("veteran")["lives"])
        self.assertEqual(state["score"], 0)

    def test_enter_level_snapshots_gear(self):
        state = campaign_mod.new_campaign(seed=10)
        state["hero"]["weapon"] = gear.make_weapon(rarity_mod.EPIC, rng=random.Random(1))
        campaign_mod.enter_level(state)
        state["hero"]["weapon"] = None            # потеряли в бою
        campaign_mod.enter_level(state, restore=True)
        self.assertIsNotNone(state["hero"]["weapon"])

    def test_lose_life_until_exhausted(self):
        state = campaign_mod.new_campaign("veteran", seed=1)   # 2 жизни
        self.assertTrue(campaign_mod.lose_life(state))
        self.assertFalse(campaign_mod.lose_life(state))

    def test_advance_level_finishes_campaign(self):
        state = campaign_mod.new_campaign(seed=1)
        self.assertFalse(campaign_mod.advance_level(state))
        self.assertEqual(state["level"], 2)
        self.assertFalse(campaign_mod.advance_level(state))
        self.assertTrue(campaign_mod.advance_level(state))


class ScoreTests(unittest.TestCase):
    def test_streak_grows_multiplier(self):
        state = campaign_mod.new_campaign(seed=1)
        score = Score(state, 1.0)
        base = score.multiplier
        for _ in range(5):
            score.kill(100)
        self.assertGreater(score.multiplier, base)

    def test_damage_resets_streak(self):
        state = campaign_mod.new_campaign(seed=1)
        score = Score(state, 1.0)
        score.kill(100)
        score.damage_taken()
        self.assertEqual(score.streak, 0)
        self.assertEqual(score.multiplier, 1.0)

    def test_difficulty_multiplier_applies(self):
        state_a = campaign_mod.new_campaign(seed=1)
        state_b = campaign_mod.new_campaign(seed=1)
        Score(state_a, 1.0).kill(100)
        Score(state_b, 2.0).kill(100)
        self.assertGreater(state_b["score"], state_a["score"])


class ProgressionTests(unittest.TestCase):
    def test_cards_are_unique_draw(self):
        cards = progression.draw_cards(3, random.Random(7))
        self.assertEqual(len({card["id"] for card in cards}), 3)

    def test_every_card_changes_hero(self):
        from uprising.entities.player import new_hero
        for card in progression.CARDS:
            hero = new_hero()
            before = dict(hero)
            progression.apply_card(card, hero)
            self.assertNotEqual(before, hero, f"карта {card['id']} ничего не изменила")


if __name__ == "__main__":
    unittest.main()
