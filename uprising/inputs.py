"""Ввод по физическому положению клавиш — чтобы WASD работал и в рус. раскладке.

pygame.key.get_pressed() смотрит на символ раскладки, поэтому в кириллице W
перестаёт быть W. Здесь состояние собирается из scancode'ов событий.
"""
from __future__ import annotations

import pygame

ACTIONS = {
    "up": (pygame.KSCAN_W, pygame.KSCAN_UP),
    "down": (pygame.KSCAN_S, pygame.KSCAN_DOWN),
    "left": (pygame.KSCAN_A, pygame.KSCAN_LEFT),
    "right": (pygame.KSCAN_D, pygame.KSCAN_RIGHT),
    "dash": (pygame.KSCAN_SPACE, pygame.KSCAN_LSHIFT, pygame.KSCAN_RSHIFT),
    "interact": (pygame.KSCAN_E,),
    "map": (pygame.KSCAN_TAB,),
    "pause": (pygame.KSCAN_ESCAPE,),
    "mute": (pygame.KSCAN_M,),
    "fullscreen": (pygame.KSCAN_F11,),
}


class InputState:
    def __init__(self):
        self.held_scancodes = set()
        self.pressed_actions = set()

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            scancode = getattr(event, "scancode", None)
            if scancode is not None:
                self.held_scancodes.add(scancode)
                for action, codes in ACTIONS.items():
                    if scancode in codes:
                        self.pressed_actions.add(action)
        elif event.type == pygame.KEYUP:
            scancode = getattr(event, "scancode", None)
            if scancode is not None:
                self.held_scancodes.discard(scancode)
        elif event.type == pygame.WINDOWFOCUSLOST:
            self.held_scancodes.clear()

    def end_frame(self):
        self.pressed_actions.clear()

    def held(self, action):
        return any(code in self.held_scancodes for code in ACTIONS.get(action, ()))

    def just_pressed(self, action):
        return action in self.pressed_actions

    def move_vector(self):
        x = (1 if self.held("right") else 0) - (1 if self.held("left") else 0)
        y = (1 if self.held("down") else 0) - (1 if self.held("up") else 0)
        return pygame.Vector2(x, y)
