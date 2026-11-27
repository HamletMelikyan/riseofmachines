"""Окно, главный цикл и стек сцен."""
from __future__ import annotations

import pygame

from uprising import audio, config, inputs, storage
from uprising.scenes.base import SceneStack


class App:
    def __init__(self, seed=None):
        pygame.init()
        audio.init()

        self.settings = storage.get_settings()
        audio.set_volumes(self.settings["music_volume"], self.settings["sfx_volume"])

        self.fullscreen = bool(self.settings.get("fullscreen"))
        flags = pygame.FULLSCREEN | pygame.SCALED if self.fullscreen else pygame.SCALED
        self.screen = pygame.display.set_mode((config.SCREEN_WIDTH, config.SCREEN_HEIGHT), flags)
        pygame.display.set_caption(f"{config.TITLE}")

        self.clock = pygame.time.Clock()
        self.input = inputs.InputState()
        self.scenes = SceneStack(self)
        self.running = True
        self.forced_seed = seed

    # ------------------------------------------------------------------
    def toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        flags = pygame.FULLSCREEN | pygame.SCALED if self.fullscreen else pygame.SCALED
        self.screen = pygame.display.set_mode((config.SCREEN_WIDTH, config.SCREEN_HEIGHT), flags)
        storage.save_settings({"fullscreen": self.fullscreen})

    def quit(self):
        self.running = False

    # ------------------------------------------------------------------
    def run(self):
        from uprising.scenes.menu import MenuScene

        self.scenes.push(MenuScene())
        while self.running:
            dt = min(self.clock.tick(config.FPS) / 1000.0, 0.05)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.quit()
                    break
                self.input.handle_event(event)
                if event.type == pygame.KEYDOWN:
                    scancode = getattr(event, "scancode", None)
                    if scancode == pygame.KSCAN_F11:
                        self.toggle_fullscreen()
                        continue
                    if scancode == pygame.KSCAN_M:
                        audio.toggle_mute()
                        continue
                scene = self.scenes.current
                if scene:
                    scene.handle_event(event)

            scene = self.scenes.current
            if scene:
                scene.update(dt)

            for visible in self.scenes.visible_scenes():
                visible.draw(self.screen)

            pygame.display.flip()
            self.input.end_frame()

        pygame.quit()
