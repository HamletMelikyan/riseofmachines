import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from uprising import config
from uprising.algorithms.grid import flood_fill
from uprising.world import generator, tiles
from uprising.world.alarm import AlarmCycle


class GeneratorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()

    def test_sector_is_fully_connected(self):
        for level in (1, 2, 3):
            sector = generator.generate(level, seed=1234)
            start = (sector.width // 2, sector.height // 2)
            reachable = flood_fill(sector.passable, start)
            walkable = {(x, y) for y in range(sector.height) for x in range(sector.width)
                        if sector.passable[y][x]}
            self.assertEqual(walkable, reachable,
                              f"в секторе {level} остались отрезанные клетки")

    def test_landing_zone_is_clear(self):
        sector = generator.generate(2, seed=99)
        cx, cy = sector.width // 2, sector.height // 2
        for y in range(cy - 2, cy + 3):
            for x in range(cx - 2, cx + 3):
                self.assertNotIn(sector.tile_at(x, y), tiles.BLOCKS_MOVEMENT)

    def test_same_seed_gives_same_sector(self):
        first = generator.generate(1, seed=777)
        second = generator.generate(1, seed=777)
        self.assertEqual(first.tiles, second.tiles)

    def test_border_is_walled(self):
        sector = generator.generate(1, seed=5)
        for x in range(sector.width):
            self.assertEqual(sector.tile_at(x, 0), tiles.WALL)
            self.assertEqual(sector.tile_at(x, sector.height - 1), tiles.WALL)


class CollisionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()

    def test_circle_pushed_out_of_wall(self):
        sector = generator.generate(1, seed=3)
        wall_cell = None
        for y in range(sector.height):
            for x in range(sector.width):
                if sector.tile_at(x, y) == tiles.WALL:
                    wall_cell = (x, y)
                    break
            if wall_cell:
                break

        inside = sector.center_of(wall_cell)
        resolved = sector.resolve_circle(inside, 16)
        self.assertNotEqual(tuple(resolved), tuple(inside))

    def test_projectile_blocked_by_wall(self):
        sector = generator.generate(1, seed=3)
        for y in range(sector.height):
            for x in range(sector.width):
                if sector.tile_at(x, y) == tiles.WALL:
                    self.assertTrue(sector.blocks_projectile(sector.center_of((x, y))))
                    return


class AlarmTests(unittest.TestCase):
    def test_cycle_switches(self):
        alarm = AlarmCycle(period=1.0, duration=0.5)
        self.assertFalse(alarm.active)
        alarm.update(1.1)
        self.assertTrue(alarm.active)
        self.assertTrue(alarm.just_changed)
        alarm.update(0.6)
        self.assertFalse(alarm.active)

    def test_alarm_speeds_enemies(self):
        alarm = AlarmCycle()
        calm = alarm.speed_mult
        alarm.trigger()
        self.assertGreater(alarm.speed_mult, calm)
        self.assertGreater(alarm.loot_bonus, 0)


if __name__ == "__main__":
    unittest.main()
