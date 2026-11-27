"""Цикл тревоги — аркадный «день/ночь» для города машин.

В спокойном режиме сектор освещён и враги обычные. Когда включается тревога,
роботы ускоряются и наглеют, но и добыча с них лучше — риск против награды.
"""
from __future__ import annotations

from uprising import config


class AlarmCycle:
    def __init__(self, period=config.ALARM_PERIOD, duration=config.ALARM_DURATION):
        self.period = period
        self.duration = duration
        self.timer = 0.0
        self.active = False
        self.just_changed = False

    def update(self, dt):
        self.just_changed = False
        self.timer += dt
        if self.active and self.timer >= self.duration:
            self.active = False
            self.timer = 0.0
            self.just_changed = True
        elif not self.active and self.timer >= self.period:
            self.active = True
            self.timer = 0.0
            self.just_changed = True

    def trigger(self):
        """Принудительно включить тревогу (например, при появлении босса)."""
        if not self.active:
            self.active = True
            self.timer = 0.0
            self.just_changed = True

    @property
    def speed_mult(self):
        return config.ALARM_SPEED_MULT if self.active else 1.0

    @property
    def loot_bonus(self):
        return config.ALARM_LOOT_BONUS if self.active else 0.0

    @property
    def time_left(self):
        return max(0.0, (self.duration if self.active else self.period) - self.timer)

    @property
    def label(self):
        return "ТРЕВОГА" if self.active else "патруль"
