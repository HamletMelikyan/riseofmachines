"""Экран настроек: громкость и режим окна."""
from __future__ import annotations

import pygame

from uprising import audio, config, storage
from uprising.graphics import ui
from uprising.scenes.base import Scene


class SettingsScene(Scene):
    def enter(self, **kwargs):
        values = storage.get_settings()
        cx = config.SCREEN_WIDTH // 2
        self.music = ui.Slider((cx - 170, 300, 340, 20), values["music_volume"], "Музыка")
        self.sfx = ui.Slider((cx - 170, 382, 340, 20), values["sfx_volume"], "Звуки")
        self.fullscreen = ui.Toggle((cx - 22, 452, 44, 26), self.app.fullscreen,
                                     "Полный экран (F11)")
        self.back = ui.Button((cx - 110, 540, 220, 50), "Назад", self._back)
        self._last_fullscreen = self.fullscreen.value

    def _back(self):
        storage.save_settings({
            "music_volume": self.music.value,
            "sfx_volume": self.sfx.value,
            "fullscreen": self.app.fullscreen,
        })
        self.app.scenes.pop()

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and getattr(event, "scancode", None) == pygame.KSCAN_ESCAPE:
            self._back()
            return
        self.music.handle_event(event)
        self.sfx.handle_event(event)
        self.fullscreen.handle_event(event)
        self.back.handle_event(event)

    def update(self, dt):
        audio.set_volumes(self.music.value, self.sfx.value)
        if self.fullscreen.value != self._last_fullscreen:
            self._last_fullscreen = self.fullscreen.value
            self.app.toggle_fullscreen()

    def draw(self, surface):
        surface.fill(config.BG)
        ui.text(surface, "Настройки", (config.SCREEN_WIDTH // 2, 150), 42, config.ACCENT,
                bold=True, center=True)

        panel = pygame.Rect(0, 0, 480, 330)
        panel.center = (config.SCREEN_WIDTH // 2, 408)
        ui.panel(surface, panel, fill=config.PANEL_DEEP)

        self.music.draw(surface)
        self.sfx.draw(surface)
        self.fullscreen.draw(surface)
        self.back.draw(surface)

        status = "звук выключен (M)" if audio.is_muted() else "звук включён (M)"
        ui.text(surface, status, (config.SCREEN_WIDTH // 2, 500), 15, config.TEXT_DIM, center=True)
