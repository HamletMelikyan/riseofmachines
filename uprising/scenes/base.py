"""Базовая сцена и стек сцен."""
from __future__ import annotations


class Scene:
    app = None          # ссылка на App, проставляется при добавлении в стек
    opaque = True       # если False — сцена под ней продолжает рисоваться

    def enter(self, **kwargs):
        pass

    def exit(self):
        pass

    def obscured(self):
        """Поверх положили другую сцену."""

    def revealed(self):
        """Сцену сверху сняли."""

    def handle_event(self, event):
        pass

    def update(self, dt):
        pass

    def draw(self, surface):
        pass


class SceneStack:
    def __init__(self, app):
        self.app = app
        self.scenes = []

    @property
    def current(self):
        return self.scenes[-1] if self.scenes else None

    def push(self, scene, **kwargs):
        if self.scenes:
            self.scenes[-1].obscured()
        scene.app = self.app
        self.scenes.append(scene)
        scene.enter(**kwargs)

    def pop(self):
        if not self.scenes:
            return
        scene = self.scenes.pop()
        scene.exit()
        if self.scenes:
            self.scenes[-1].revealed()

    def replace(self, scene, **kwargs):
        if self.scenes:
            top = self.scenes.pop()
            top.exit()
        scene.app = self.app
        self.scenes.append(scene)
        scene.enter(**kwargs)

    def pop_to_root(self):
        while len(self.scenes) > 1:
            self.pop()

    def visible_scenes(self):
        """Снизу вверх: всё, что нужно отрисовать (с учётом прозрачных сцен)."""
        start = 0
        for index in range(len(self.scenes) - 1, -1, -1):
            if self.scenes[index].opaque:
                start = index
                break
        return self.scenes[start:]
