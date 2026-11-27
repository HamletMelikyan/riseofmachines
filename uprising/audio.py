"""Синтез звука: ни одного аудиофайла, всё считается кодом в сырой PCM.

Микшер инициализируется как 44100 Гц / 16 бит / моно, поэтому буфер можно
отдавать в pygame.mixer.Sound напрямую.
"""
from __future__ import annotations

import math
import random
import struct

import pygame

RATE = 44100
MUSIC_CHANNEL = 0

_sounds = {}
_volumes = {"music": 0.5, "sfx": 0.7}
_muted = False


# ----------------------------------------------------------------------
# генерация сигнала
# ----------------------------------------------------------------------
def _wave_sample(shape, phase):
    if shape == "sine":
        return math.sin(phase)
    if shape == "square":
        return 1.0 if math.sin(phase) >= 0 else -1.0
    if shape == "saw":
        return 2.0 * ((phase / math.tau) % 1.0) - 1.0
    if shape == "triangle":
        value = 2.0 * ((phase / math.tau) % 1.0) - 1.0
        return 2.0 * abs(value) - 1.0
    return random.uniform(-1.0, 1.0)


def _tone(freq, duration, volume=0.5, shape="sine", sweep_to=None, attack=0.01, decay=0.6):
    count = int(RATE * duration)
    data = bytearray()
    phase = 0.0
    for i in range(count):
        t = i / RATE
        frequency = freq if sweep_to is None else freq + (sweep_to - freq) * (i / max(1, count - 1))
        phase += math.tau * frequency / RATE
        envelope = 1.0
        if t < attack:
            envelope = t / attack
        decay_start = duration * (1 - decay)
        if t > decay_start and duration > decay_start:
            envelope *= max(0.0, 1 - (t - decay_start) / (duration - decay_start))
        sample = _wave_sample(shape, phase) * envelope * volume
        data += struct.pack("<h", int(max(-1.0, min(1.0, sample)) * 32767))
    return bytes(data)


def _noise(duration, volume=0.5, decay_power=1.0):
    count = int(RATE * duration)
    data = bytearray()
    for i in range(count):
        envelope = max(0.0, 1 - i / count) ** decay_power
        sample = random.uniform(-1, 1) * envelope * volume
        data += struct.pack("<h", int(max(-1.0, min(1.0, sample)) * 32767))
    return bytes(data)


def _mix(*buffers):
    """Складывает несколько буферов одинаковой длины с ограничением."""
    length = min(len(b) for b in buffers) // 2
    out = bytearray()
    for i in range(length):
        total = 0
        for buf in buffers:
            total += struct.unpack_from("<h", buf, i * 2)[0]
        total = max(-32767, min(32767, total))
        out += struct.pack("<h", total)
    return bytes(out)


# ----------------------------------------------------------------------
# библиотека звуков
# ----------------------------------------------------------------------
BUILDERS = {
    "shoot": lambda: _tone(900, 0.07, 0.3, "square", sweep_to=580),
    "shoot_heavy": lambda: _tone(420, 0.12, 0.38, "saw", sweep_to=180),
    "shoot_rail": lambda: _tone(1500, 0.16, 0.32, "sine", sweep_to=420),
    "crit": lambda: _tone(1250, 0.1, 0.4, "square", sweep_to=1750),
    "hit": lambda: _tone(190, 0.08, 0.32, "saw", sweep_to=95),
    "enemy_death": lambda: _noise(0.26, 0.38, 1.4),
    "player_hurt": lambda: _tone(230, 0.16, 0.45, "saw", sweep_to=110),
    "dash": lambda: _tone(480, 0.13, 0.28, "sine", sweep_to=950),
    "pickup": lambda: _tone(680, 0.12, 0.32, "sine", sweep_to=1020),
    "shard": lambda: _tone(880, 0.18, 0.3, "triangle", sweep_to=1320),
    "levelup": lambda: _mix(_tone(440, 0.34, 0.3, "sine", sweep_to=880),
                             _tone(660, 0.34, 0.2, "triangle", sweep_to=1320)),
    "terminal": lambda: _tone(560, 0.2, 0.3, "square", sweep_to=760),
    "explosion": lambda: _noise(0.42, 0.5, 0.8),
    "boss_roar": lambda: _mix(_tone(84, 0.6, 0.45, "saw", sweep_to=44),
                               _noise(0.6, 0.2, 0.5)),
    "alarm": lambda: _mix(_tone(620, 0.7, 0.3, "square", sweep_to=420),
                           _tone(420, 0.7, 0.25, "square", sweep_to=620)),
    "paralysis": lambda: _tone(300, 0.24, 0.35, "square", sweep_to=340),
    "ignite": lambda: _noise(0.18, 0.22, 1.2),
    "freeze": lambda: _tone(1550, 0.12, 0.22, "sine", sweep_to=1950),
    "ui_click": lambda: _tone(720, 0.05, 0.25, "square"),
    "life_lost": lambda: _tone(320, 0.5, 0.4, "triangle", sweep_to=120),
    "victory": lambda: _mix(_tone(523, 0.6, 0.3, "sine", sweep_to=784),
                             _tone(392, 0.6, 0.2, "triangle", sweep_to=523)),
}

MUSIC_ROOTS = {1: (55.0, 82.5, 110.0), 2: (49.0, 73.5, 98.0), 3: (41.2, 61.8, 82.4)}


def _ambient(level_index, duration=8.0):
    roots = MUSIC_ROOTS.get(level_index, MUSIC_ROOTS[1])
    count = int(RATE * duration)
    data = bytearray()
    for i in range(count):
        t = i / RATE
        value = 0.0
        for index, freq in enumerate(roots):
            lfo = 0.6 + 0.4 * math.sin(math.tau * (0.05 + index * 0.03) * t)
            value += math.sin(math.tau * freq * t) * lfo * (0.5 / (index + 1))
        pulse_env = 0.75 + 0.25 * math.sin(math.tau * 0.25 * t)
        fade = min(1.0, t / 0.6, (duration - t) / 0.6)
        sample = value * pulse_env * fade * 0.4
        data += struct.pack("<h", int(max(-1.0, min(1.0, sample)) * 32767))
    return bytes(data)


# ----------------------------------------------------------------------
# публичный интерфейс
# ----------------------------------------------------------------------
def init():
    pygame.mixer.pre_init(frequency=RATE, size=-16, channels=1)
    try:
        pygame.mixer.init(frequency=RATE, size=-16, channels=1)
        pygame.mixer.set_num_channels(24)
        pygame.mixer.set_reserved(1)  # нулевой канал держим под фоновую музыку
    except pygame.error:
        pass


def set_volumes(music=None, sfx=None):
    if music is not None:
        _volumes["music"] = music
        try:
            channel = pygame.mixer.Channel(MUSIC_CHANNEL)
            if channel.get_busy():
                channel.set_volume(0.0 if _muted else music)
        except pygame.error:
            pass
    if sfx is not None:
        _volumes["sfx"] = sfx


def toggle_mute():
    global _muted
    _muted = not _muted
    set_volumes(music=_volumes["music"])
    return _muted


def is_muted():
    return _muted


def _get(name):
    if name not in _sounds:
        builder = BUILDERS.get(name)
        sound = None
        if builder:
            try:
                sound = pygame.mixer.Sound(buffer=builder())
            except pygame.error:
                sound = None
        _sounds[name] = sound
    return _sounds[name]


def play(name, volume=1.0):
    if _muted:
        return
    sound = _get(name)
    if sound:
        sound.set_volume(max(0.0, min(1.0, volume * _volumes["sfx"])))
        sound.play()


def play_music(level_index):
    key = f"music_{level_index}"
    if key not in _sounds:
        try:
            _sounds[key] = pygame.mixer.Sound(buffer=_ambient(level_index))
        except pygame.error:
            _sounds[key] = None
    track = _sounds[key]
    if track:
        track.set_volume(0.0 if _muted else _volumes["music"])
        try:
            pygame.mixer.Channel(MUSIC_CHANNEL).play(track, loops=-1)
        except pygame.error:
            pass


def stop_music():
    try:
        pygame.mixer.Channel(MUSIC_CHANNEL).stop()
    except pygame.error:
        pass
