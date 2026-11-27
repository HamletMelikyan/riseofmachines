"""Маленький конечный автомат — на нём держатся фазы боссов и режимы врагов."""
from __future__ import annotations


class StateMachine:
    def __init__(self, initial, states=None):
        self.states = dict(states or {})
        self.current = initial
        self.time_in_state = 0.0

    def add(self, name, handler):
        """handler(owner, dt, ctx) -> имя следующего состояния или None."""
        self.states[name] = handler

    def force(self, name):
        if name != self.current:
            self.current = name
            self.time_in_state = 0.0

    def update(self, owner, dt, ctx=None):
        self.time_in_state += dt
        handler = self.states.get(self.current)
        if handler is None:
            return None
        result = handler(owner, dt, ctx)
        if isinstance(result, str) and result != self.current:
            self.force(result)
        return result
