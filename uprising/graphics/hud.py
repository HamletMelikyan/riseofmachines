"""Игровой интерфейс: состояние героя, счёт, босс-бар, подсказки, карты улучшений."""
from __future__ import annotations

import math

import pygame

from uprising import config
from uprising.game.progression import CATEGORY_COLORS
from uprising.graphics import ui
from uprising.items import rarity as rarity_mod

MARGIN = 18


# ----------------------------------------------------------------------
# панель героя
# ----------------------------------------------------------------------
def _badge(surface, center, radius, color, glyph):
    pygame.draw.circle(surface, (18, 20, 27), center, radius)
    pygame.draw.circle(surface, color, center, radius, width=2)
    cx, cy = center
    if glyph == "hp":
        pygame.draw.polygon(surface, color, [
            (cx, cy - radius * 0.46), (cx - radius * 0.5, cy),
            (cx, cy + radius * 0.52), (cx + radius * 0.5, cy)])
    elif glyph == "xp":
        pygame.draw.polygon(surface, color, [
            (cx, cy - radius * 0.5), (cx - radius * 0.46, cy + radius * 0.36),
            (cx + radius * 0.46, cy + radius * 0.36)])
    elif glyph == "dash":
        pygame.draw.polygon(surface, color, [
            (cx - radius * 0.42, cy - radius * 0.42), (cx + radius * 0.28, cy - radius * 0.42),
            (cx - radius * 0.08, cy), (cx + radius * 0.42, cy),
            (cx - radius * 0.32, cy + radius * 0.46)])


def _bar(surface, rect, fraction, color, back=(40, 16, 16), radius=5):
    pygame.draw.rect(surface, back, rect, border_radius=radius)
    fill = rect.copy()
    fill.width = max(0, int(rect.width * max(0.0, min(1.0, fraction))))
    if fill.width:
        pygame.draw.rect(surface, color, fill, border_radius=radius)
        sheen = pygame.Surface((fill.width, max(2, fill.height // 3)), pygame.SRCALPHA)
        sheen.fill((255, 255, 255, 34))
        surface.blit(sheen, fill.topleft)
    pygame.draw.rect(surface, config.TEXT_DIM, rect, width=1, border_radius=radius)


def draw_player_panel(surface, player):
    rect = ui.panel(surface, (MARGIN, MARGIN, 310, 150), fill=config.PANEL_DEEP)

    _badge(surface, (rect.x + 26, rect.y + 26), 15, config.HP_COLOR, "hp")
    hp_rect = pygame.Rect(rect.x + 48, rect.y + 15, 240, 21)
    fraction = player.hp / player.max_hp if player.max_hp else 0
    _bar(surface, hp_rect, fraction, config.HP_COLOR if fraction > 0.3 else config.DANGER, radius=6)
    ui.text(surface, f"{int(player.hp)} / {int(player.max_hp)}", hp_rect.center, 13,
            config.TEXT, bold=True, center=True)

    _badge(surface, (rect.x + 26, rect.y + 58), 13, config.XP_COLOR, "xp")
    xp_rect = pygame.Rect(rect.x + 48, rect.y + 52, 200, 10)
    hero = player.hero
    _bar(surface, xp_rect, hero["xp"] / max(1, hero["xp_to_next"]), config.XP_COLOR,
         back=(20, 26, 36), radius=4)
    ui.text(surface, f"Ур. {hero['level']}", (xp_rect.right + 10, xp_rect.y - 5), 14,
            config.TEXT, bold=True)

    ready = player.dash_timer <= 0
    dash_color = config.SUCCESS if ready else config.WARN
    _badge(surface, (rect.x + 26, rect.y + 88), 13, dash_color, "dash")
    dash_rect = pygame.Rect(rect.x + 48, rect.y + 82, 130, 12)
    fraction = 1.0 if ready else 1 - player.dash_timer / player.dash_cooldown
    _bar(surface, dash_rect, fraction, dash_color, back=(20, 26, 36), radius=4)
    ui.text(surface, "рывок", (dash_rect.right + 10, dash_rect.y - 3), 13, config.TEXT_DIM)

    gear_y = rect.y + 104
    weapon = player.hero.get("weapon")
    armor = player.hero.get("armor_item")
    for index, (item, fallback) in enumerate(((weapon, "Оружие: базовое"), (armor, "Броня: нет"))):
        y = gear_y + index * 18
        if item:
            color = rarity_mod.COLORS[item["rarity"]]
            pygame.draw.rect(surface, color, (rect.x + 16, y + 4, 9, 9), border_radius=2)
            ui.text(surface, item["name"], (rect.x + 32, y), 14, color)
        else:
            ui.text(surface, fallback, (rect.x + 16, y), 14, config.TEXT_DIM)

    labels = player.status.active_labels
    if labels:
        ui.text(surface, " · ".join(labels), (rect.right - 12, rect.y + 104), 13,
                config.WARN, right=True)


# ----------------------------------------------------------------------
# панель забега
# ----------------------------------------------------------------------
def _heart(surface, center, radius, filled=True):
    color = config.HP_COLOR if filled else (58, 30, 32)
    cx, cy = center
    r = radius * 0.56
    pygame.draw.circle(surface, color, (int(cx - r * 0.62), int(cy - r * 0.2)), int(r))
    pygame.draw.circle(surface, color, (int(cx + r * 0.62), int(cy - r * 0.2)), int(r))
    pygame.draw.polygon(surface, color, [
        (cx - radius, cy), (cx + radius, cy), (cx, cy + radius * 1.15)])


def draw_run_panel(surface, campaign, score, alarm):
    width = 236
    rect = ui.panel(surface, (config.SCREEN_WIDTH - MARGIN - width, MARGIN, width, 112),
                     fill=config.PANEL_DEEP)

    ui.text(surface, "ОЧКИ", (rect.x + 16, rect.y + 12), 13, config.TEXT_DIM)
    ui.text(surface, f"{campaign['score']}", (rect.right - 16, rect.y + 6), 26,
            config.WARN, bold=True, right=True)

    multiplier = score.multiplier
    if multiplier > 1.01:
        ui.text(surface, f"серия x{multiplier:.1f}", (rect.x + 16, rect.y + 34), 15,
                config.SUCCESS, bold=True)
    else:
        ui.text(surface, "серия сброшена", (rect.x + 16, rect.y + 34), 14, config.TEXT_DIM)

    if score.last_gain_timer > 0 and score.last_gain:
        alpha_color = config.SUCCESS
        ui.text(surface, f"+{score.last_gain}", (rect.right - 16, rect.y + 34), 15,
                alpha_color, bold=True, right=True)

    lives = campaign.get("lives", 0)
    for index in range(max(lives, 0)):
        _heart(surface, (rect.x + 24 + index * 26, rect.y + 70), 9)
    ui.text(surface, "жизни", (rect.x + 16, rect.y + 84), 12, config.TEXT_DIM)

    shards = campaign.get("shards", 0)
    if shards:
        ui.text(surface, f"схема {shards}/3", (rect.right - 16, rect.y + 82), 13,
                (226, 200, 120), right=True)

    if alarm.active:
        pulse = 0.5 + 0.5 * math.sin(pygame.time.get_ticks() / 180)
        banner = pygame.Rect(rect.x, rect.bottom + 8, rect.width, 26)
        ui.panel(surface, banner, fill=(58, 18, 18), border=config.DANGER, radius=7)
        color = (255, int(90 + 80 * pulse), int(70 + 60 * pulse))
        ui.text(surface, f"ТРЕВОГА · {int(alarm.time_left)}с", banner.center, 15, color,
                bold=True, center=True)


def draw_wave_banner(surface, label):
    rendered = ui.font(19, True).render(label, True, config.TEXT)
    rect = rendered.get_rect(midtop=(config.SCREEN_WIDTH // 2, MARGIN))
    ui.panel(surface, rect.inflate(30, 14), fill=config.PANEL_DEEP)
    surface.blit(rendered, rect)


# ----------------------------------------------------------------------
# полоса босса
# ----------------------------------------------------------------------
def draw_boss_bar(surface, boss):
    width, height = 580, 22
    x = config.SCREEN_WIDTH // 2 - width // 2
    y = 88   # ниже баннера волны, чтобы ничего не перекрывалось

    name = ui.font(21, True).render(boss.name, True, config.WARN)
    name_rect = name.get_rect(center=(config.SCREEN_WIDTH // 2, y - 14))
    ui.panel(surface, pygame.Rect(x - 20, y - 28, width + 40, 28), fill=(34, 18, 20),
             border=config.DANGER, radius=8)
    surface.blit(name, name_rect)

    segments = max(1, boss.segments)
    gap = 5
    segment_width = (width - gap * (segments - 1)) / segments
    hp_per_segment = boss.max_hp / segments
    for index in range(segments):
        seg_rect = pygame.Rect(x + index * (segment_width + gap), y, segment_width, height)
        floor_hp = (segments - 1 - index) * hp_per_segment
        fraction = max(0.0, min(1.0, (boss.hp - floor_hp) / hp_per_segment))
        _bar(surface, seg_rect, fraction, config.DANGER, back=(44, 16, 16), radius=4)

    if boss.invulnerable:
        ui.text(surface, "ЗАЩИЩЁН — уничтожьте приспешников",
                (config.SCREEN_WIDTH // 2, y + height + 14), 14, config.ACCENT,
                bold=True, center=True)


# ----------------------------------------------------------------------
# подсказки
# ----------------------------------------------------------------------
def draw_toasts(surface, toasts):
    base_y = config.SCREEN_HEIGHT - 150
    for index, toast in enumerate(toasts[-3:]):
        alpha = min(1.0, toast["time"])
        rendered = ui.font(17, True).render(toast["text"], True, toast["color"])
        rect = rendered.get_rect(center=(config.SCREEN_WIDTH // 2, base_y + index * 30))
        ui.panel(surface, rect.inflate(28, 14), fill=config.PANEL_DEEP,
                 border=toast["color"], radius=8, alpha=int(200 * alpha))
        rendered.set_alpha(int(255 * alpha))
        surface.blit(rendered, rect)


def draw_gear_compare(surface, equip, timer):
    """Табличка «было -> стало» при замене снаряжения."""
    item = equip["new"]
    color = rarity_mod.COLORS[item["rarity"]]
    rows = equip["rows"]

    width = 330
    height = 56 + len(rows) * 22
    rect = pygame.Rect(config.SCREEN_WIDTH - MARGIN - width, config.SCREEN_HEIGHT - MARGIN - height,
                        width, height)
    alpha = int(235 * min(1.0, timer))
    ui.panel(surface, rect, fill=config.PANEL_DEEP, border=color, radius=10, alpha=alpha)

    slot = "Оружие" if item["type"] == "weapon" else "Броня"
    ui.text(surface, f"{slot}: {item['name']}", (rect.x + 14, rect.y + 10), 17, color, bold=True)
    ui.text(surface, rarity_mod.NAMES[item["rarity"]], (rect.right - 14, rect.y + 12), 14,
            color, right=True)

    for index, (label, old_value, new_value) in enumerate(rows):
        y = rect.y + 36 + index * 22
        ui.text(surface, label, (rect.x + 14, y), 14, config.TEXT_DIM)
        text = f"{old_value} → {new_value}"
        better = isinstance(new_value, (int, float)) and isinstance(old_value, (int, float)) \
            and new_value > old_value
        ui.text(surface, text, (rect.right - 14, y), 14,
                config.SUCCESS if better else config.TEXT, right=True)


# ----------------------------------------------------------------------
# выбор карт улучшений
# ----------------------------------------------------------------------
CARD_W, CARD_H, CARD_GAP = 252, 248, 28


class UpgradeOverlay:
    def __init__(self, cards, on_pick, heading="Повышение уровня"):
        self.cards = cards
        self.on_pick = on_pick
        self.heading = heading
        total = CARD_W * len(cards) + CARD_GAP * (len(cards) - 1)
        left = config.SCREEN_WIDTH // 2 - total // 2
        top = config.SCREEN_HEIGHT // 2 - CARD_H // 2 + 26
        self.rects = [pygame.Rect(left + i * (CARD_W + CARD_GAP), top, CARD_W, CARD_H)
                      for i in range(len(cards))]
        self.hover = -1
        self.backdrop = pygame.Surface((config.SCREEN_WIDTH, config.SCREEN_HEIGHT), pygame.SRCALPHA)
        self.backdrop.fill((0, 0, 0, 195))

    def handle_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            self.hover = -1
            for index, rect in enumerate(self.rects):
                if rect.collidepoint(event.pos):
                    self.hover = index
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for index, rect in enumerate(self.rects):
                if rect.collidepoint(event.pos):
                    from uprising import audio
                    audio.play("ui_click", 0.6)
                    self.on_pick(self.cards[index])
                    return

    def draw(self, surface):
        surface.blit(self.backdrop, (0, 0))
        ui.text(surface, self.heading, (config.SCREEN_WIDTH // 2, 150), 38, config.ACCENT,
                bold=True, center=True)
        ui.text(surface, "выберите одно — остальные исчезнут",
                (config.SCREEN_WIDTH // 2, 190), 16, config.TEXT_DIM, center=True)

        for index, (card, rect) in enumerate(zip(self.cards, self.rects)):
            hovered = index == self.hover
            color = CATEGORY_COLORS.get(card["category"], config.ACCENT)
            draw_rect = rect.inflate(10, 10) if hovered else rect
            fill = tuple(min(255, c // 5 + 26) for c in color) if hovered else config.PANEL
            ui.panel(surface, draw_rect, fill=fill, border=color if hovered else config.PANEL_BORDER,
                     radius=12, width=3)

            self._icon(surface, (draw_rect.centerx, draw_rect.y + 58), card["category"], color)
            ui.text(surface, card["name"], (draw_rect.centerx, draw_rect.y + 116), 20,
                    config.TEXT, bold=True, center=True)
            pygame.draw.line(surface, color, (draw_rect.x + 24, draw_rect.y + 140),
                              (draw_rect.right - 24, draw_rect.y + 140), 2)
            for line_index, line in enumerate(ui.wrap(card["desc"], 22)):
                ui.text(surface, line, (draw_rect.centerx, draw_rect.y + 170 + line_index * 22),
                        16, config.TEXT_DIM, center=True)
            if hovered:
                ui.text(surface, "нажмите, чтобы выбрать",
                        (draw_rect.centerx, draw_rect.bottom - 26), 14, color,
                        bold=True, center=True)

    @staticmethod
    def _icon(surface, center, category, color):
        cx, cy = center
        radius = 22
        pygame.draw.circle(surface, tuple(max(0, c - 120) for c in color), center, radius + 7)
        if category == "offense":
            pygame.draw.polygon(surface, color, [
                (cx, cy - radius), (cx + radius * 0.62, cy + radius * 0.52),
                (cx - radius * 0.62, cy + radius * 0.52)])
        elif category == "defense":
            pygame.draw.polygon(surface, color, [
                (cx, cy - radius), (cx + radius, cy - radius * 0.3),
                (cx + radius * 0.6, cy + radius), (cx - radius * 0.6, cy + radius),
                (cx - radius, cy - radius * 0.3)])
        else:
            pygame.draw.circle(surface, color, center, int(radius * 0.86), width=4)
            pygame.draw.polygon(surface, color, [
                (cx + radius * 0.1, cy - radius), (cx + radius * 0.95, cy),
                (cx + radius * 0.1, cy + radius)])
