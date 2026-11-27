"""Поиск пути по сетке: волновой обход (BFS) и flow-field для толпы врагов.

Одна волна BFS от игрока даёт карту расстояний для всех врагов сразу — это
дешевле, чем считать путь каждому отдельно, и именно так ведут себя толпы.
"""
from __future__ import annotations

from collections import deque

# 8 направлений: прямые дешевле диагоналей, но для BFS шаг одинаковый,
# поэтому диагонали разрешаем только если оба соседних прямых прохода открыты.
STRAIGHT = ((1, 0), (-1, 0), (0, 1), (0, -1))
DIAGONAL = ((1, 1), (1, -1), (-1, 1), (-1, -1))
UNREACHABLE = -1


def flood_fill(passable, start):
    """Возвращает множество клеток, достижимых из start (4 направления)."""
    width, height = len(passable[0]), len(passable)
    sx, sy = start
    if not (0 <= sx < width and 0 <= sy < height) or not passable[sy][sx]:
        return set()

    seen = {start}
    queue = deque([start])
    while queue:
        x, y = queue.popleft()
        for dx, dy in STRAIGHT:
            nx, ny = x + dx, y + dy
            if 0 <= nx < width and 0 <= ny < height and (nx, ny) not in seen and passable[ny][nx]:
                seen.add((nx, ny))
                queue.append((nx, ny))
    return seen


class FlowField:
    """Карта расстояний до цели + направление движения в каждой клетке."""

    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.distance = [[UNREACHABLE] * width for _ in range(height)]
        self.target = None

    def rebuild(self, passable, target):
        """BFS от целевой клетки по проходимым клеткам."""
        tx, ty = target
        self.target = target
        for row in self.distance:
            for i in range(self.width):
                row[i] = UNREACHABLE

        if not (0 <= tx < self.width and 0 <= ty < self.height) or not passable[ty][tx]:
            return

        self.distance[ty][tx] = 0
        queue = deque([(tx, ty)])
        while queue:
            x, y = queue.popleft()
            d = self.distance[y][x]
            for dx, dy in STRAIGHT:
                nx, ny = x + dx, y + dy
                if 0 <= nx < self.width and 0 <= ny < self.height:
                    if passable[ny][nx] and self.distance[ny][nx] == UNREACHABLE:
                        self.distance[ny][nx] = d + 1
                        queue.append((nx, ny))

    def direction(self, cell, passable=None):
        """Шаг к цели из клетки: сосед с наименьшим расстоянием. (0, 0) если пути нет."""
        x, y = cell
        if not (0 <= x < self.width and 0 <= y < self.height):
            return (0, 0)
        here = self.distance[y][x]
        if here <= 0:
            return (0, 0)

        best = None
        best_d = here
        for dx, dy in STRAIGHT + DIAGONAL:
            nx, ny = x + dx, y + dy
            if not (0 <= nx < self.width and 0 <= ny < self.height):
                continue
            d = self.distance[ny][nx]
            if d == UNREACHABLE:
                continue
            if dx and dy and passable is not None:
                # не срезаем угол сквозь стену
                if not (passable[y][nx] and passable[ny][x]):
                    continue
            if d < best_d:
                best_d = d
                best = (dx, dy)
        return best or (0, 0)

    def reachable(self, cell):
        x, y = cell
        if not (0 <= x < self.width and 0 <= y < self.height):
            return False
        return self.distance[y][x] != UNREACHABLE
