import unittest

from uprising.algorithms.grid import UNREACHABLE, FlowField, flood_fill
from uprising.algorithms.noise import fractal_noise, value_noise
from uprising.algorithms.spatial_hash import SpatialHash


class NoiseTests(unittest.TestCase):
    def test_deterministic(self):
        self.assertEqual(value_noise(7, 3.2, 4.8), value_noise(7, 3.2, 4.8))

    def test_range(self):
        for x in range(10):
            for y in range(10):
                value = fractal_noise(42, x * 0.7, y * 0.7)
                self.assertGreaterEqual(value, 0.0)
                self.assertLessEqual(value, 1.0)

    def test_different_seeds_differ(self):
        a = [fractal_noise(1, x, 0) for x in range(20)]
        b = [fractal_noise(2, x, 0) for x in range(20)]
        self.assertNotEqual(a, b)


class FlowFieldTests(unittest.TestCase):
    def _open_grid(self, width, height):
        return [[True] * width for _ in range(height)]

    def test_distances_grow_from_target(self):
        passable = self._open_grid(5, 5)
        field = FlowField(5, 5)
        field.rebuild(passable, (0, 0))
        self.assertEqual(field.distance[0][0], 0)
        self.assertEqual(field.distance[0][1], 1)
        self.assertEqual(field.distance[4][4], 8)

    def test_direction_points_towards_target(self):
        passable = self._open_grid(5, 5)
        field = FlowField(5, 5)
        field.rebuild(passable, (0, 0))
        dx, dy = field.direction((4, 4), passable)
        self.assertLess(dx, 1)
        self.assertLess(dy, 1)

    def test_path_goes_around_wall(self):
        passable = self._open_grid(5, 5)
        for y in range(4):            # стена с проходом снизу
            passable[y][2] = False
        field = FlowField(5, 5)
        field.rebuild(passable, (0, 0))
        self.assertTrue(field.reachable((4, 0)))
        # кратчайший путь длиннее прямой линии, значит обходит стену
        self.assertGreater(field.distance[0][4], 4)

    def test_blocked_target_leaves_field_empty(self):
        passable = self._open_grid(3, 3)
        passable[1][1] = False
        field = FlowField(3, 3)
        field.rebuild(passable, (1, 1))
        self.assertEqual(field.distance[0][0], UNREACHABLE)

    def test_flood_fill_ignores_isolated_pocket(self):
        passable = self._open_grid(5, 5)
        for i in range(5):
            passable[3][i] = False
        reachable = flood_fill(passable, (0, 0))
        self.assertIn((4, 2), reachable)
        self.assertNotIn((0, 4), reachable)


class SpatialHashTests(unittest.TestCase):
    def test_query_finds_nearby_only(self):
        grid = SpatialHash(cell_size=50)
        near, far = object(), object()
        grid.insert(near, (10, 10))
        grid.insert(far, (500, 500))
        found = grid.query((12, 12), 20)
        self.assertIn(near, found)
        self.assertNotIn(far, found)

    def test_large_item_spans_cells(self):
        grid = SpatialHash(cell_size=50)
        big = object()
        grid.insert(big, (50, 50), radius=60)
        self.assertIn(big, grid.query((0, 0), 5))
        self.assertIn(big, grid.query((100, 100), 5))


if __name__ == "__main__":
    unittest.main()
