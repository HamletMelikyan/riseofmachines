"""Очки и серия без урона: аркадный множитель, который легко потерять."""
from __future__ import annotations

MAX_MULT = 4.0
STEP = 0.1
WAVE_BONUS = 180
LEVEL_BONUS = 1200
SHARD_BONUS = 150


class Score:
    def __init__(self, campaign, score_mult=1.0):
        self.campaign = campaign
        self.score_mult = score_mult
        self.last_gain = 0
        self.last_gain_timer = 0.0

    @property
    def total(self):
        return self.campaign["score"]

    @property
    def streak(self):
        return self.campaign["streak"]

    @property
    def multiplier(self):
        return min(MAX_MULT, 1.0 + STEP * self.campaign["streak"])

    def _award(self, base):
        gain = int(round(base * self.multiplier * self.score_mult))
        self.campaign["score"] += gain
        self.last_gain = gain
        self.last_gain_timer = 1.2
        return gain

    def kill(self, points):
        self.campaign["streak"] += 1
        self.campaign["best_streak"] = max(self.campaign.get("best_streak", 0),
                                            self.campaign["streak"])
        return self._award(points)

    def wave_cleared(self):
        return self._award(WAVE_BONUS)

    def level_cleared(self):
        return self._award(LEVEL_BONUS)

    def shard_found(self):
        return self._award(SHARD_BONUS)

    def damage_taken(self):
        self.campaign["streak"] = 0

    def update(self, dt):
        self.last_gain_timer = max(0.0, self.last_gain_timer - dt)
