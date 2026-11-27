"""Статус-эффекты: поджог, заморозка, разряд, паралич, горящая земля."""
from __future__ import annotations


class Status:
    def __init__(self):
        self.ignite = None       # {"dps", "time_left"}
        self.freeze = None       # {"slow_mult", "dmg_amp", "time_left"}
        self.stun = None         # {"time_left"} — разряд/паралич
        self.burning_ground = None

    # --- наложение -------------------------------------------------------
    def apply_payload(self, payload):
        """Принимает описание эффекта из предмета (items/gear.EFFECTS)."""
        key = payload.get("key")
        if key == "ignite":
            self.apply_ignite(payload["dps"], payload["duration"])
        elif key == "freeze":
            self.apply_freeze(payload["slow_mult"], payload["dmg_amp"], payload["duration"])
        elif key == "shock":
            self.apply_stun(payload.get("stun", payload.get("duration", 0.3)))

    def apply_ignite(self, dps, duration):
        if self.ignite is None or self.ignite["time_left"] < duration:
            self.ignite = {"dps": dps, "time_left": duration}

    def apply_freeze(self, slow_mult, dmg_amp, duration):
        self.freeze = {"slow_mult": slow_mult, "dmg_amp": dmg_amp, "time_left": duration}

    def apply_stun(self, duration):
        if self.stun is None or self.stun["time_left"] < duration:
            self.stun = {"time_left": duration}

    def apply_burning_ground(self, dps, duration):
        self.burning_ground = {"dps": dps, "time_left": duration}

    def clear(self):
        self.ignite = self.freeze = self.stun = self.burning_ground = None

    # --- производные ------------------------------------------------------
    @property
    def stunned(self):
        return self.stun is not None

    @property
    def speed_mult(self):
        return self.freeze["slow_mult"] if self.freeze else 1.0

    @property
    def damage_taken_mult(self):
        return 1.0 + self.freeze["dmg_amp"] if self.freeze else 1.0

    @property
    def active_labels(self):
        labels = []
        if self.ignite:
            labels.append("огонь")
        if self.freeze:
            labels.append("лёд")
        if self.stun:
            labels.append("стан")
        return labels

    # --- тик --------------------------------------------------------------
    def update(self, dt, owner):
        if self.ignite:
            owner.take_damage(self.ignite["dps"] * dt, source="status")
            self.ignite["time_left"] -= dt
            if self.ignite["time_left"] <= 0:
                self.ignite = None
        if self.freeze:
            self.freeze["time_left"] -= dt
            if self.freeze["time_left"] <= 0:
                self.freeze = None
        if self.stun:
            self.stun["time_left"] -= dt
            if self.stun["time_left"] <= 0:
                self.stun = None
        if self.burning_ground:
            owner.take_damage(self.burning_ground["dps"] * dt, source="status")
            self.burning_ground["time_left"] -= dt
            if self.burning_ground["time_left"] <= 0:
                self.burning_ground = None
