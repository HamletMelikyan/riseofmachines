"""Базовые виджеты интерфейса: шрифты, панели, кнопки, слайдеры, тумблеры."""
from __future__ import annotations

import math

import pygame

from uprising import config

_FONTS = {}


def font(size, bold=False):
    key = (size, bold)
    if key not in _FONTS:
        _FONTS[key] = pygame.font.SysFont("arial", size, bold=bold)
    return _FONTS[key]


def pulse(period_ms=900, low=0.35, high=1.0):
    t = (pygame.time.get_ticks() % period_ms) / period_ms
    return low + (high - low) * (0.5 + 0.5 * math.sin(t * math.tau))


def panel(surface, rect, fill=None, border=None, radius=12, width=2, shade=True, alpha=None):
    rect = pygame.Rect(rect)
    fill = fill or config.PANEL
    border = border or config.PANEL_BORDER
    if alpha is not None:
        layer = pygame.Surface(rect.size, pygame.SRCALPHA)
        pygame.draw.rect(layer, (*fill[:3], alpha), layer.get_rect(), border_radius=radius)
        surface.blit(layer, rect.topleft)
    else:
        pygame.draw.rect(surface, fill, rect, border_radius=radius)
    if shade:
        top = pygame.Surface((rect.width, max(1, rect.height // 2)), pygame.SRCALPHA)
        pygame.draw.rect(top, (255, 255, 255, 13), top.get_rect(),
                          border_top_left_radius=radius, border_top_right_radius=radius)
        surface.blit(top, rect.topleft)
    pygame.draw.rect(surface, border, rect, width=width, border_radius=radius)
    return rect


def text(surface, value, pos, size=18, color=None, bold=False, center=False, right=False):
    label = font(size, bold).render(value, True, color or config.TEXT)
    rect = label.get_rect()
    if center:
        rect.center = pos
    elif right:
        rect.topright = pos
    else:
        rect.topleft = pos
    surface.blit(label, rect)
    return rect


def wrap(value, max_chars):
    words = value.split(" ")
    lines, current = [], ""
    for word in words:
        if len(current) + len(word) + 1 > max_chars and current:
            lines.append(current)
            current = word
        else:
            current = f"{current} {word}".strip()
    if current:
        lines.append(current)
    return lines


class Button:
    def __init__(self, rect, label, on_click=None, enabled=True, subtitle=None, accent=None):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.on_click = on_click
        self.enabled = enabled
        self.subtitle = subtitle
        self.accent = accent or config.ACCENT
        self.hovered = False

    def handle_event(self, event):
        if not self.enabled:
            return False
        if event.type == pygame.MOUSEMOTION:
            self.hovered = self.rect.collidepoint(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                from uprising import audio
                audio.play("ui_click", 0.5)
                if self.on_click:
                    self.on_click()
                return True
        return False

    def draw(self, surface):
        rect = self.rect.inflate(6, 6) if (self.hovered and self.enabled) else self.rect.copy()
        if not self.enabled:
            fill, border, label_color = config.PANEL, config.TEXT_DIM, config.TEXT_DIM
        elif self.hovered:
            glow_rect = rect.inflate(16, 16)
            glow = pygame.Surface(glow_rect.size, pygame.SRCALPHA)
            pygame.draw.rect(glow, (*self.accent, int(70 * pulse())), glow.get_rect(), border_radius=12)
            surface.blit(glow, glow_rect.topleft)
            fill, border, label_color = config.ACCENT_DEEP, self.accent, config.TEXT
        else:
            fill, border, label_color = config.PANEL, config.PANEL_BORDER, config.TEXT

        panel(surface, rect, fill=fill, border=border, radius=9)
        if self.enabled:
            pygame.draw.rect(surface, border, (rect.x, rect.y + 7, 4, rect.height - 14), border_radius=2)

        label = font(25, True).render(self.label, True, label_color)
        label_rect = label.get_rect(center=rect.center)
        if self.subtitle:
            label_rect.centery -= 11
        surface.blit(label, label_rect)
        if self.subtitle:
            sub = font(14).render(self.subtitle, True, config.TEXT_DIM)
            surface.blit(sub, sub.get_rect(center=(rect.centerx, rect.centery + 15)))


class Slider:
    def __init__(self, rect, value=0.5, label=""):
        self.rect = pygame.Rect(rect)
        self.value = value
        self.label = label
        self.dragging = False

    def _set(self, x):
        self.value = max(0.0, min(1.0, (x - self.rect.x) / self.rect.width))

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.inflate(20, 24).collidepoint(event.pos):
                self.dragging = True
                self._set(event.pos[0])
        elif event.type == pygame.MOUSEBUTTONUP:
            self.dragging = False
        elif event.type == pygame.MOUSEMOTION and self.dragging:
            self._set(event.pos[0])

    def draw(self, surface):
        track = pygame.Rect(self.rect.x, self.rect.centery - 4, self.rect.width, 8)
        pygame.draw.rect(surface, config.PANEL_DEEP, track, border_radius=4)
        pygame.draw.rect(surface, config.PANEL_BORDER, track, width=1, border_radius=4)
        fill = track.copy()
        fill.width = int(track.width * self.value)
        pygame.draw.rect(surface, config.ACCENT, fill, border_radius=4)
        knob_x = int(self.rect.x + self.value * self.rect.width)
        radius = 13 if self.dragging else 10
        pygame.draw.circle(surface, config.TEXT, (knob_x, self.rect.centery), radius)
        pygame.draw.circle(surface, config.ACCENT, (knob_x, self.rect.centery), radius, width=2)
        if self.label:
            text(surface, self.label, (self.rect.x, self.rect.y - 28), 19, bold=True)
            text(surface, f"{int(self.value * 100)}%", (self.rect.right, self.rect.y - 28),
                 18, config.ACCENT, right=True)


class Toggle:
    def __init__(self, rect, value=False, label=""):
        self.rect = pygame.Rect(rect)
        self.value = value
        self.label = label

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                self.value = not self.value
                from uprising import audio
                audio.play("ui_click", 0.5)

    def draw(self, surface):
        fill = config.SUCCESS if self.value else config.PANEL
        pygame.draw.rect(surface, fill, self.rect, border_radius=13)
        pygame.draw.rect(surface, config.PANEL_BORDER, self.rect, width=2, border_radius=13)
        knob_x = self.rect.right - 14 if self.value else self.rect.left + 14
        pygame.draw.circle(surface, config.TEXT, (knob_x, self.rect.centery), 10)
        if self.label:
            text(surface, self.label, (self.rect.x, self.rect.y - 28), 19, bold=True)
