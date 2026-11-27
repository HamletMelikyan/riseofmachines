"""Пять уровней редкости и сила эффектов, которую они дают."""
from __future__ import annotations

COMMON = "common"
UNCOMMON = "uncommon"
RARE = "rare"
EPIC = "epic"
LEGENDARY = "legendary"

ORDER = [COMMON, UNCOMMON, RARE, EPIC, LEGENDARY]

NAMES = {
    COMMON: "обычное",
    UNCOMMON: "необычное",
    RARE: "редкое",
    EPIC: "эпическое",
    LEGENDARY: "легендарное",
}

COLORS = {
    COMMON: (178, 184, 190),
    UNCOMMON: (110, 200, 120),
    RARE: (72, 142, 232),
    EPIC: (172, 92, 232),
    LEGENDARY: (242, 172, 48),
}

POWER = {
    COMMON: 1.0,
    UNCOMMON: 1.22,
    RARE: 1.5,
    EPIC: 1.9,
    LEGENDARY: 2.5,
}

# какой силы эффект вешает предмет этой редкости (None — эффекта нет)
EFFECT_TIER = {
    COMMON: None,
    UNCOMMON: "weak",
    RARE: "normal",
    EPIC: "strong",
    LEGENDARY: "strong",
}


def index(rarity):
    return ORDER.index(rarity) if rarity in ORDER else 0


def is_better(new_rarity, old_rarity):
    return index(new_rarity) > index(old_rarity)
