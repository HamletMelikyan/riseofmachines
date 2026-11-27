"""Состояние кампании: прогресс, жизни, очки и сохранение между секторами."""
from __future__ import annotations

import copy
import random

from uprising import storage
from uprising.entities.player import new_hero
from uprising.game import difficulty as difficulty_mod
from uprising.game import levels


def new_campaign(difficulty_key=difficulty_mod.DEFAULT, seed=None):
    preset = difficulty_mod.get(difficulty_key)
    hero = new_hero()
    return {
        "level": 1,
        "wave": 1,
        "difficulty": difficulty_key,
        "lives": preset["lives"],
        "score": 0,
        "streak": 0,
        "best_streak": 0,
        "shards": 0,
        "levels_cleared": 0,
        "seed": seed if seed is not None else random.randint(1, 2_000_000_000),
        "hero": hero,
        "entry_hero": copy.deepcopy(hero),
    }


def preset(state):
    return difficulty_mod.get(state.get("difficulty", difficulty_mod.DEFAULT))


def enter_level(state, restore=False):
    """Готовит кампанию к входу в сектор: жизни, снимок снаряжения, обрывки схемы."""
    if restore:
        state["hero"] = copy.deepcopy(state["entry_hero"])
    else:
        state["entry_hero"] = copy.deepcopy(state["hero"])
    state["hero"]["hp"] = _max_hp(state["hero"])
    state["lives"] = preset(state)["lives"]
    state["shards"] = 0
    state["wave"] = 1
    return state


def _max_hp(hero):
    bonus = (hero.get("armor_item") or {}).get("max_hp_bonus", 0)
    return hero["max_hp"] + bonus


def advance_level(state):
    """Переход в следующий сектор. Возвращает True, если кампания пройдена."""
    state["levels_cleared"] = state.get("levels_cleared", 0) + 1
    if state["level"] >= levels.MAX_LEVEL:
        return True
    state["level"] += 1
    state["wave"] = 1
    return False


def lose_life(state):
    """Отнимает жизнь. Возвращает True, если жизни ещё остались."""
    state["lives"] -= 1
    state["streak"] = 0
    return state["lives"] > 0


def save(state):
    storage.save_campaign(state)


def load():
    return storage.load_campaign()


def clear():
    storage.clear_campaign()


def has_saved():
    return storage.has_campaign()


def summary(state):
    """Короткая строка для кнопки «Продолжить» (сектор перезапускается с начала)."""
    if not state:
        return "нет сохранений"
    level = levels.get(state["level"])
    return f"{level['name']} · {preset(state)['name']} · очки {state.get('score', 0)}"
