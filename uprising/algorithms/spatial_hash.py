"""Пространственный хеш: быстрый поиск соседей вместо перебора всех пар.

Нужен, чтобы десятки пуль и врагов проверялись за O(n), а не за O(n^2).
"""
from __future__ import annotations


class SpatialHash:
    def __init__(self, cell_size=96):
        self.cell_size = cell_size
        self.buckets = {}

    def clear(self):
        self.buckets.clear()

    def _key(self, x, y):
        return (int(x) // self.cell_size, int(y) // self.cell_size)

    def insert(self, item, pos, radius=0):
        """Крупные объекты кладём во все перекрытые клетки, иначе их пропустят."""
        if radius <= self.cell_size // 2:
            self.buckets.setdefault(self._key(pos[0], pos[1]), []).append(item)
            return
        x0, y0 = self._key(pos[0] - radius, pos[1] - radius)
        x1, y1 = self._key(pos[0] + radius, pos[1] + radius)
        for cx in range(x0, x1 + 1):
            for cy in range(y0, y1 + 1):
                self.buckets.setdefault((cx, cy), []).append(item)

    def rebuild(self, items, pos_getter, radius_getter=None):
        self.clear()
        for item in items:
            radius = radius_getter(item) if radius_getter else 0
            self.insert(item, pos_getter(item), radius)

    def query(self, pos, radius):
        """Все объекты из клеток, перекрытых окружностью (может быть с запасом)."""
        x0, y0 = self._key(pos[0] - radius, pos[1] - radius)
        x1, y1 = self._key(pos[0] + radius, pos[1] + radius)
        found = []
        seen = set()
        for cx in range(x0, x1 + 1):
            for cy in range(y0, y1 + 1):
                for item in self.buckets.get((cx, cy), ()):
                    key = id(item)
                    if key not in seen:
                        seen.add(key)
                        found.append(item)
        return found
