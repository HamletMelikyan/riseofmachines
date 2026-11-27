"""Хранилище: настройки, сохранение кампании и таблица рекордов в одном JSON."""
from __future__ import annotations

import copy
import json
import os
import time

from uprising import config

MAX_SCORES = 10

DEFAULT_SETTINGS = {
    "music_volume": 0.45,
    "sfx_volume": 0.7,
    "fullscreen": False,
}

_cache = None


def _blank():
    return {"settings": copy.deepcopy(DEFAULT_SETTINGS), "campaign": None, "scores": []}


def _load():
    global _cache
    if _cache is None:
        data = _blank()
        if os.path.exists(config.SAVE_PATH):
            try:
                with open(config.SAVE_PATH, "r", encoding="utf-8") as handle:
                    stored = json.load(handle)
                data["settings"].update(stored.get("settings", {}))
                data["campaign"] = stored.get("campaign")
                data["scores"] = stored.get("scores", [])
            except (OSError, json.JSONDecodeError, TypeError):
                data = _blank()
        _cache = data
    return _cache


def _flush():
    os.makedirs(config.SAVES_DIR, exist_ok=True)
    with open(config.SAVE_PATH, "w", encoding="utf-8") as handle:
        json.dump(_cache, handle, ensure_ascii=False, indent=2)


def reset_cache():
    """Нужно только тестам: забыть прочитанное и перечитать файл заново."""
    global _cache
    _cache = None


# --- настройки ---------------------------------------------------------
def get_settings():
    return _load()["settings"]


def save_settings(values):
    _load()["settings"].update(values)
    _flush()


# --- кампания ----------------------------------------------------------
def has_campaign():
    return _load()["campaign"] is not None


def load_campaign():
    return _load()["campaign"]


def save_campaign(state):
    _load()["campaign"] = state
    _flush()


def clear_campaign():
    _load()["campaign"] = None
    _flush()


# --- рекорды -----------------------------------------------------------
def get_scores():
    return _load()["scores"]


def submit_score(score, levels_cleared, difficulty_name):
    """Кладёт результат в таблицу и возвращает занятое место (0 — не попал)."""
    entry = {
        "score": int(score),
        "levels": int(levels_cleared),
        "difficulty": difficulty_name,
        "date": time.strftime("%d.%m.%Y"),
    }
    scores = _load()["scores"]
    scores.append(entry)
    scores.sort(key=lambda item: item["score"], reverse=True)
    del scores[MAX_SCORES:]
    _flush()
    for index, item in enumerate(scores):
        if item is entry:
            return index + 1
    return 0
