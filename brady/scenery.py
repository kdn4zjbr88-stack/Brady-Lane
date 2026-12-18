"""Paints Genitopia's town and interiors: soft gradients, textures and shadows, no outlines.

Static backgrounds are painted once and cached; only lights, rain and animated bits are live.
"""
from __future__ import annotations

import math
import random

import pygame

from .art import draw_character, lerp, shade
from .model import Character
from .world import (BENCHES, BUILDINGS, FLOWERBEDS, FOUNTAIN, LAMPS, ROADS, ROOMS, SIDEWALKS, TOWN_SIZE,
                    TREES, WELCOME_SIGN, Building, Room)

_cache: dict = {}
_font_cache: dict = {}


def font(size, bold=True):
    f = _font_cache.get((size, bold))
    if f is None:
        f = pygame.font.SysFont("arial,helvetica,dejavusans", size, bold=bold)
        _font_cache[(size, bold)] = f
    return f


# ---- primitives ------------------------------------------------------------------
def grad_surface(size, top, bottom, radius=0, horizontal=False):
    w, h = max(1, int(size[0])), max(1, int(size[1]))
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    n = w if horizontal else h
    for i in range(n):
        c = lerp(top, bottom, i / max(1, n - 1))
        if horizontal:
            pygame.draw.line(s, c, (i, 0), (i, h))
        else:
            pygame.draw.line(s, c, (0, i), (w, i))
    if radius:
        mask = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(mask, (255, 255, 255, 255), mask.get_rect(), border_radius=int(radius))
        s.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    return s


def grad(surf, rect, top, bottom, radius=0, horizontal=False):
    rect = pygame.Rect(rect)
    surf.blit(grad_surface(rect.size, top, bottom, radius, horizontal), rect.topleft)


def soft_shadow(surf, rect, offset=(8, 10), alpha=60, radius=10, blur=3):
    rect = pygame.Rect(rect).move(offset)
    for i in range(blur, 0, -1):
        tmp = pygame.Surface(rect.inflate(i * 6, i * 6).size, pygame.SRCALPHA)
        pygame.draw.rect(tmp, (0, 0, 0, alpha // (blur + 1)), tmp.get_rect(), border_radius=radius + i * 3)
        surf.blit(tmp, rect.inflate(i * 6, i * 6).topleft)


def alpha_ellipse(surf, rgba, rect):
    rect = pygame.Rect(rect)
    tmp = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.ellipse(tmp, rgba, tmp.get_rect())
    surf.blit(tmp, rect.topleft)


def alpha_rect(surf, rgba, rect, radius=0):
    rect = pygame.Rect(rect)
    tmp = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(tmp, rgba, tmp.get_rect(), border_radius=radius)
    surf.blit(tmp, rect.topleft)


def ball(surf, col, center, r, light=1.25, dark=0.7, steps=10):
    x, y = center
    for i in range(steps):
        t = i / (steps - 1)
        rr = r * (1 - 0.6 * t)
        pygame.draw.circle(surf, lerp(shade(col, dark), shade(col, light), t),
                           (x - r * 0.25 * t, y - r * 0.25 * t), rr)


def noise(surf, rect, base, amount, count, rng, size=(1, 3)):
    rect = pygame.Rect(rect)
    for _ in range(count):
        f = 1 + rng.uniform(-amount, amount)
        x, y = rng.randint(rect.left, rect.right - 1), rng.randint(rect.top, rect.bottom - 1)
        r = rng.uniform(*size)
        pygame.draw.circle(surf, shade(base, f), (x, y), r)


# ---- town ------------------------------------------------------------------------
GRASS = (92, 145, 78)
ASPHALT = (68, 68, 76)
PAVEMENT = (190, 186, 178)


def _tree(s, x, y, rng):
    alpha_ellipse(s, (0, 0, 0, 55), (x - 34, y - 6, 80, 26))
    pygame.draw.rect(s, (95, 65, 45), (x - 7, y - 30, 14, 34), border_radius=5)
    for i in range(14):
        a = rng.uniform(0, math.tau)
        d = rng.uniform(0, 26)
        ball(s, (60 + rng.randint(-8, 8), 118 + rng.randint(-12, 12), 58), (x + math.cos(a) * d, y - 58 + math.sin(a) * d * 0.8),
             rng.uniform(16, 24), light=1.3, dark=0.75, steps=7)


def _bench(s, x, y):
    alpha_rect(s, (0, 0, 0, 50), (x - 36, y + 2, 76, 10), 5)
    grad(s, (x - 38, y - 18, 76, 10), (170, 120, 80), (130, 90, 60), 3)
    grad(s, (x - 38, y - 6, 76, 10), (160, 112, 74), (120, 82, 54), 3)
    for dx in (-30, 26):
        pygame.draw.rect(s, (60, 60, 66), (x + dx, y + 2, 5, 8))


def _flowers(s, rect, rng):
    grad(s, rect, (110, 80, 55), (85, 60, 40), 8)
    for _ in range(rect.w // 5):
        cx, cy = rng.randint(rect.left + 4, rect.right - 4), rng.randint(rect.top + 3, rect.bottom - 3)
        pygame.draw.circle(s, (60, 120, 55), (cx, cy + 2), 3)
        ball(s, rng.choice([(235, 90, 130), (250, 210, 80), (170, 120, 230), (250, 250, 250)]), (cx, cy), 3, steps=3)


def _fountain(s):
    x, y, r = FOUNTAIN
    pygame.draw.circle(s, (176, 170, 160), (x, y), r + 50)
    noise(s, (x - r - 45, y - r - 45, 2 * r + 90, 2 * r + 90), (176, 170, 160), 0.06, 900, random.Random(4))
    alpha_ellipse(s, (0, 0, 0, 60), (x - r - 4, y - r * 0.6 + 8, 2 * r + 16, r * 1.3))
    pygame.draw.ellipse(s, (205, 200, 192), (x - r, y - r * 0.62, 2 * r, r * 1.24))
    grad(s, (x - r + 10, y - r * 0.5, 2 * r - 20, r), (90, 160, 210), (60, 120, 180), int(r * 0.5))
    pygame.draw.ellipse(s, (205, 200, 192), (x - 14, y - 34, 28, 40))
    t = font(16).render("GENITOPIA SQUARE", True, (90, 85, 80))
    s.blit(t, t.get_rect(center=(x, y + r + 32)))


def _sign(s):
    r = WELCOME_SIGN
    for px in (r.x + 22, r.right - 26):
        pygame.draw.rect(s, (110, 80, 55), (px, r.y + 30, 8, r.h - 22))
    soft_shadow(s, (r.x, r.y, r.w, 46), (5, 6), 70, 8)
    grad(s, (r.x, r.y, r.w, 46), (90, 160, 110), (55, 120, 80), 8)
    t1 = font(12).render("WELCOME TO", True, (235, 245, 235))
    t2 = font(20).render("GENITOPIA", True, (255, 255, 255))
    s.blit(t1, t1.get_rect(center=(r.centerx, r.y + 12)))
    s.blit(t2, t2.get_rect(center=(r.centerx, r.y + 30)))


def _layout(b: Building):
    """Split a building into (roof, facade) rects; the facade faces the road the door is on."""
    r = b.rect
    roof_h = int(r.h * 0.34)
    if b.door_side == "bottom":
        return pygame.Rect(r.x, r.y, r.w, roof_h), pygame.Rect(r.x, r.y + roof_h, r.w, r.h - roof_h)
    return pygame.Rect(r.x, r.bottom - roof_h, r.w, roof_h), pygame.Rect(r.x, r.y, r.w, r.h - roof_h)


def _door_rect(b: Building):
    roof, face = _layout(b)
    if b.door_side == "bottom":
        return pygame.Rect(face.centerx - 32, face.bottom - 72, 64, 72)
    return pygame.Rect(face.centerx - 32, face.y + 30, 64, 72)


def window_rects(b: Building):
    if b.key in ("ballpark", "base", "bowl", "fire"):
        return []
    roof, face = _layout(b)
    door = _door_rect(b).inflate(70, 30)
    out = []
    for wx in range(face.left + 26, face.right - 50, 72):
        for wy in range(face.top + 22, face.bottom - 50, 78):
            w = pygame.Rect(wx, wy, 36, 40)
            if not w.colliderect(door):
                out.append(w)
    return out


def _stadium(s, b: Building):
    r = b.rect
    soft_shadow(s, r, (14, 16), 90, 120, 3)
    pygame.draw.ellipse(s, (150, 148, 145), r)
    for i, c in enumerate([(70, 110, 170), (60, 95, 150), (80, 125, 185), (60, 95, 150)]):
        pygame.draw.ellipse(s, c, r.inflate(-30 - i * 34, -26 - i * 30))
        rng = random.Random(i)
        inner = r.inflate(-30 - i * 34, -26 - i * 30)
        for _ in range(220):                      # fans in the stands
            a = rng.uniform(0, math.tau)
            px = inner.centerx + math.cos(a) * (inner.w / 2 - 8)
            py = inner.centery + math.sin(a) * (inner.h / 2 - 8)
            pygame.draw.circle(s, rng.choice([(240, 200, 160), (120, 80, 50), (200, 60, 80), (250, 250, 250)]),
                               (px, py), 3)
    field = r.inflate(-190, -170)
    pygame.draw.ellipse(s, (70, 140, 70), field)
    for i in range(0, field.w, 26):
        alpha_rect(s, (255, 255, 255, 12) if (i // 26) % 2 else (0, 0, 0, 8), (field.x + i, field.y + 20, 13, field.h - 40))
    cx, cy = field.centerx, field.centery + 30
    diamond = [(cx, cy + 70), (cx + 70, cy), (cx, cy - 70), (cx - 70, cy)]
    pygame.draw.polygon(s, (190, 140, 90), [(x, y + 6) for x, y in diamond])
    pygame.draw.polygon(s, (70, 140, 70), [(cx, cy + 46), (cx + 44, cy + 2), (cx, cy - 42), (cx - 44, cy + 2)])
    for x, y in diamond:
        pygame.draw.rect(s, (250, 250, 250), (x - 5, y + 1, 10, 10))
    pygame.draw.circle(s, (190, 140, 90), (cx, cy + 4), 12)
    gate = pygame.Rect(r.centerx - 90, r.y - 4, 180, 56)
    soft_shadow(s, gate, (4, 6), 70, 8, 2)
    grad(s, gate, (40, 90, 160), (25, 60, 115), 10)
    t = font(18).render("BALLERS STADIUM", True, (255, 255, 255))
    s.blit(t, t.get_rect(center=(gate.centerx, gate.y + 20)))
    t2 = font(11, False).render("Home of the Genitopia Ballers", True, (220, 230, 245))
    s.blit(t2, t2.get_rect(center=(gate.centerx, gate.y + 40)))
    for fx_, fy_ in ((r.x + 60, r.y + 60), (r.right - 60, r.y + 60), (r.x + 60, r.bottom - 60), (r.right - 60, r.bottom - 60)):
        pygame.draw.rect(s, (70, 70, 78), (fx_ - 3, fy_ - 4, 6, 40))
        grad(s, (fx_ - 18, fy_ - 18, 36, 16), (240, 240, 235), (190, 190, 185), 4)


STADIUM_LIGHTS = []


def _fort(s, b: Building):
    r = b.rect
    soft_shadow(s, r, (10, 12), 70, 8, 2)
    pygame.draw.rect(s, (190, 175, 130), r, border_radius=6)
    noise(s, r, (190, 175, 130), 0.06, r.w * r.h // 40, random.Random(11), (0.6, 1.6))
    run = pygame.Rect(r.x + 40, r.bottom - 150, r.w - 80, 70)                  # runway
    pygame.draw.rect(s, (70, 72, 78), run, border_radius=6)
    for x in range(run.x + 20, run.right - 30, 60):
        pygame.draw.rect(s, (235, 235, 235), (x, run.centery - 3, 32, 6))
    jet = pygame.Rect(run.x + 70, run.y - 60, 360, 200)
    paint_furniture(s, "jet", jet.inflate(-120, -60).move(0, 40), random.Random(1))
    for i in range(3):                                                         # barracks
        bk = pygame.Rect(r.right - 420 + i * 135, r.y + 90, 120, 150)
        soft_shadow(s, bk, (6, 8), 60, 6, 1)
        grad(s, bk, (110, 120, 80), (80, 90, 60), 6)
        grad(s, (bk.x, bk.y, bk.w, 30), (90, 100, 66), (70, 78, 50), 6)
    gate = pygame.Rect(r.centerx - 80, r.y - 6, 160, 50)
    soft_shadow(s, gate, (4, 6), 70, 8, 2)
    grad(s, gate, (85, 95, 60), (60, 68, 42), 8)
    t = font(18).render("FORT GENITOPIA", True, (245, 240, 210))
    s.blit(t, t.get_rect(center=gate.center))
    paint_furniture(s, "flagpole", pygame.Rect(r.x + 60, r.y + 40, 20, 140), random.Random(2))
    for x in range(r.x, r.right, 14):                                          # fence
        pygame.draw.line(s, (120, 120, 125), (x, r.y), (x, r.y + 14), 2)
        pygame.draw.line(s, (120, 120, 125), (x, r.bottom - 14), (x, r.bottom), 2)
    pygame.draw.line(s, (140, 140, 145), (r.x, r.y + 4), (r.centerx - 80, r.y + 4), 2)
    pygame.draw.line(s, (140, 140, 145), (r.centerx + 80, r.y + 4), (r.right, r.y + 4), 2)
    pygame.draw.rect(s, (130, 130, 135), r, 3, border_radius=6)


def _building(s, b: Building, plain=False):
    if b.key == "navy" and not plain:
        return _port(s, b)
    if b.key == "ballpark":
        return _stadium(s, b)
    if b.key == "base":
        return _fort(s, b)
    if b.key == "bowl":
        return _bowl(s, b)
    r = b.rect
    soft_shadow(s, r, (12, 14), 80, 8)
    roof_r, face = _layout(b)
    light_wall = sum(b.wall) > 600
    grad(s, face, shade(b.wall, 1.04), shade(b.wall, 0.84))
    rng = random.Random(b.key)
    for y in range(face.top + 6, face.bottom, 9):            # siding texture
        alpha_rect(s, (0, 0, 0, 10 if light_wall else 14), (face.x, y, face.w, 1))
    if not light_wall:
        noise(s, face, shade(b.wall, 0.95), 0.04, face.w * face.h // 60, rng)
    roof = roof_r.inflate(12, 6)
    if b.door_side == "bottom":
        grad(s, roof, shade(b.roof, 1.18), shade(b.roof, 0.72), 6)
        alpha_rect(s, (0, 0, 0, 60), (face.x, face.y, face.w, 8))
    else:
        grad(s, roof, shade(b.roof, 0.95), shade(b.roof, 0.65), 6)
        alpha_rect(s, (255, 255, 255, 30), (face.x, face.y, face.w, 6))
        alpha_rect(s, (0, 0, 0, 70), (face.x, face.bottom - 6, face.w, 6))
    for y in range(roof.top + 8, roof.bottom - 6, 10):         # roof tiles
        alpha_rect(s, (0, 0, 0, 28), (roof.x + 4, y, roof.w - 8, 2))
    alpha_rect(s, (255, 255, 255, 40), (roof.x + 4, roof.y + 3, roof.w - 8, 4), 2)
    for w in window_rects(b):
        pygame.draw.rect(s, shade(b.wall, 1.2), w.inflate(8, 8), border_radius=3)
        grad(s, w, (170, 205, 230), (95, 130, 165), 2)
        pygame.draw.polygon(s, (205, 228, 245), [(w.x + 6, w.bottom - 4), (w.x + 18, w.y + 4),
                                                 (w.x + 24, w.y + 4), (w.x + 12, w.bottom - 4)])
        pygame.draw.rect(s, shade(b.wall, 1.2), (w.centerx - 1, w.y, 3, w.h))
        alpha_rect(s, (0, 0, 0, 50), (w.x - 4, w.bottom + 4, w.w + 8, 4), 2)
    d = _door_rect(b)
    pygame.draw.rect(s, shade(b.wall, 0.6), d.inflate(10, 6).move(0, -3), border_radius=6)
    grad(s, d, (120, 80, 55), (80, 52, 36), 4)
    pygame.draw.circle(s, (225, 195, 90), (d.right - 12, d.centery), 4)
    if b.awning:
        aw = pygame.Rect(d.x - 26, d.y - 26, d.w + 52, 22)
        for i in range(0, aw.w, 14):
            col = b.awning if (i // 14) % 2 == 0 else (245, 240, 235)
            grad(s, (aw.x + i, aw.y, 14, aw.h), shade(col, 1.1), shade(col, 0.8))
        alpha_rect(s, (0, 0, 0, 60), (aw.x, aw.bottom, aw.w, 6))
    if b.key == "university":                   # columns and a clock
        for i in range(6):
            cx_ = face.x + 50 + i * (face.w - 100) // 5
            grad(s, (cx_ - 10, face.y + 10, 20, face.h - 30), (245, 240, 230), (205, 198, 185), horizontal=True)
        pygame.draw.circle(s, (245, 240, 230), (roof_r.centerx, roof_r.centery - 20), 26)
        pygame.draw.circle(s, (60, 60, 66), (roof_r.centerx, roof_r.centery - 20), 26, 3)
        pygame.draw.line(s, (40, 40, 44), (roof_r.centerx, roof_r.centery - 20), (roof_r.centerx, roof_r.centery - 38), 3)
        pygame.draw.line(s, (40, 40, 44), (roof_r.centerx, roof_r.centery - 20), (roof_r.centerx + 12, roof_r.centery - 20), 3)
    if b.key == "barber":                       # spinning-stripe barber pole by the door (painted static)
        d = _door_rect(b)
        pole = pygame.Rect(d.right + 18, d.y + 4, 16, 60)
        grad(s, pole, (250, 250, 250), (215, 215, 220), 8)
        for y in range(pole.y, pole.bottom, 9):
            pygame.draw.line(s, (220, 50, 60), (pole.x + 2, y), (pole.right - 2, y + 7), 3)
    if b.key == "bushes":                       # a hedge arch: the gate to the fancy neighborhood
        alpha_rect(s, (0, 0, 0, 0), r)
        for x in range(r.x, r.right, 20):
            ball(s, (70, 130, 60), (x + 10, r.y + 20), 22, steps=6)
        ball(s, (70, 130, 60), (r.x + 10, r.centery), 26, steps=6)
        ball(s, (70, 130, 60), (r.right - 10, r.centery), 26, steps=6)
    if b.key == "fire":                         # big red engine-bay doors
        for i in range(2):
            bay = pygame.Rect(face.x + 16 + i * (face.w - 32) // 2, face.y + 20, (face.w - 48) // 2, face.h - 24)
            grad(s, bay, (235, 230, 225), (195, 190, 185), 4)
            for y in range(bay.y + 10, bay.bottom, 14):
                alpha_rect(s, (0, 0, 0, 30), (bay.x, y, bay.w, 2))
        pygame.draw.circle(s, (240, 200, 70), (r.centerx, roof_r.bottom - 14), 14)
    if b.key == "police":                       # blue light over the door and a badge
        d = _door_rect(b)
        pygame.draw.rect(s, (60, 110, 230), (d.centerx - 20, d.y - 22, 40, 12), border_radius=5)
        pygame.draw.circle(s, (235, 195, 80), (d.right + 40, d.y + 20), 16)
        pygame.draw.circle(s, (75, 95, 145), (d.right + 40, d.y + 20), 8)
    if b.key == "chapel":                       # little bell tower with a heart on top
        tower = pygame.Rect(r.centerx - 30, roof_r.y - 6, 60, roof_r.h)
        grad(s, tower, (250, 248, 242), (210, 205, 195), 6)
        pygame.draw.polygon(s, shade(b.roof, 1.1), [(tower.x - 8, tower.y + 4), (tower.centerx, tower.y - 50), (tower.right + 8, tower.y + 4)])
        pygame.draw.circle(s, (225, 70, 110), (tower.centerx - 6, tower.y - 56), 7)
        pygame.draw.circle(s, (225, 70, 110), (tower.centerx + 6, tower.y - 56), 7)
        pygame.draw.polygon(s, (225, 70, 110), [(tower.centerx - 13, tower.y - 53), (tower.centerx + 13, tower.y - 53), (tower.centerx, tower.y - 38)])
        pygame.draw.circle(s, (220, 190, 100), (tower.centerx, tower.centery + 6), 12)
    sign = pygame.Rect(0, 0, min(r.w - 30, 30 + len(b.name) * 13), 30)
    sign.center = roof_r.center if b.key not in ("chapel", "university") else (roof_r.centerx, roof_r.bottom - 22)
    soft_shadow(s, sign, (3, 4), 70, 8, 2)
    grad(s, sign, (45, 40, 50), (25, 22, 30), 8)
    t = font(18).render(b.name, True, (250, 245, 235))
    s.blit(t, t.get_rect(center=sign.center))


def town_surface():
    if "town" in _cache:
        return _cache["town"]
    w, h = TOWN_SIZE
    s = pygame.Surface((w, h))
    rng = random.Random(7)
    s.fill(GRASS)
    for _ in range(9000):                        # grass texture
        x, y = rng.randint(0, w), rng.randint(0, h)
        c = shade(GRASS, rng.uniform(0.82, 1.16))
        pygame.draw.line(s, c, (x, y), (x + rng.randint(-2, 2), y - rng.randint(3, 7)), 2)
    for _ in range(60):                          # soft light patches
        alpha_ellipse(s, (255, 255, 200, 14), (rng.randint(0, w), rng.randint(0, h), 240, 140))
    for sw in SIDEWALKS:
        pygame.draw.rect(s, PAVEMENT, sw)
        noise(s, sw, PAVEMENT, 0.05, sw.w * sw.h // 40, rng, (0.6, 1.6))
        step = 40
        if sw.w > sw.h:
            for x in range(sw.x, sw.right, step):
                pygame.draw.line(s, shade(PAVEMENT, 0.85), (x, sw.y), (x, sw.bottom))
        else:
            for y in range(sw.y, sw.bottom, step):
                pygame.draw.line(s, shade(PAVEMENT, 0.85), (sw.x, y), (sw.right, y))
    for r in ROADS:
        pygame.draw.rect(s, ASPHALT, r)
        noise(s, r, ASPHALT, 0.12, r.w * r.h // 30, rng, (0.5, 1.4))
    horiz = [r for r in ROADS if r.w > r.h]
    vert = [r for r in ROADS if r.h > r.w]
    for r in horiz:                              # lane markings
        for x in range(0, w, 80):
            if not any(v.left - 10 < x < v.right + 10 for v in vert):
                pygame.draw.rect(s, (230, 205, 100), (x, r.centery - 3, 42, 6), border_radius=3)
    for v in vert:
        for y in range(0, h, 80):
            if not any(r.top - 10 < y < r.bottom + 10 for r in horiz):
                pygame.draw.rect(s, (230, 205, 100), (v.centerx - 3, y, 6, 42), border_radius=3)
        for r in horiz:                          # crosswalks at each intersection
            for i in range(7):
                pygame.draw.rect(s, (235, 235, 235), (v.left - 70, r.top + 10 + i * 16, 50, 9), border_radius=2)
                pygame.draw.rect(s, (235, 235, 235), (v.right + 20, r.top + 10 + i * 16, 50, 9), border_radius=2)
                pygame.draw.rect(s, (235, 235, 235), (v.left + 10 + i * 16, r.top - 70, 9, 50), border_radius=2)
                pygame.draw.rect(s, (235, 235, 235), (v.left + 10 + i * 16, r.bottom + 10, 9, 50), border_radius=2)
    for b in BUILDINGS:                          # driveway/path to each door
        dz = b.door_zone
        pygame.draw.rect(s, PAVEMENT, dz.inflate(-30, 0), border_radius=6)
    _water(s)
    _fountain(s)
    for fb in FLOWERBEDS:
        _flowers(s, fb, rng)
    for b in BUILDINGS:
        _building(s, b)
    for x, y in BENCHES:
        _bench(s, x, y)
    _sign(s)
    _bus_stops(s)
    for x, y in LAMPS:
        alpha_ellipse(s, (0, 0, 0, 50), (x - 10, y - 3, 22, 8))
        pygame.draw.rect(s, (55, 55, 62), (x - 3, y - 70, 6, 72), border_radius=3)
        ball(s, (240, 235, 210), (x, y - 74), 8, steps=5)
    for x, y in TREES:
        _tree(s, x, y, random.Random(x * 7 + y))
    _cache["town"] = s
    return s


def town_occluders():
    """(sort_y, rect) pieces of the background that should cover characters standing behind them."""
    occ = [(b.rect.bottom, b.rect.inflate(16, 0)) for b in BUILDINGS]
    occ += [(y + 4, pygame.Rect(x - 50, y - 95, 100, 92)) for x, y in TREES]
    occ += [(y + 4, pygame.Rect(x - 12, y - 86, 24, 90)) for x, y in LAMPS]
    occ.append((WELCOME_SIGN.bottom, WELCOME_SIGN))
    return occ


def town_lights(surf, cam, slot, ticks):
    """Night overlay plus glowing windows, lamps and neon."""
    ox, oy = cam
    alpha = [0, 18, 85, 150][slot]
    if not alpha:
        return
    w, h = surf.get_size()
    dark = pygame.Surface((w, h), pygame.SRCALPHA)
    dark.fill((12, 14, 55, alpha))
    surf.blit(dark, (0, 0))
    if slot < 2:
        return
    view = pygame.Rect(ox - 100, oy - 100, w + 200, h + 200)
    glow = _glow_sprite(90, (255, 210, 120))
    for x, y in LAMPS:
        if view.collidepoint(x, y):
            surf.blit(glow, (x - ox - 90, y - oy - 74 - 90), special_flags=pygame.BLEND_RGB_ADD)
            pygame.draw.circle(surf, (255, 240, 200), (x - ox, y - oy - 74), 7)
    for b in BUILDINGS:
        if not view.colliderect(b.rect):
            continue
        for wr in window_rects(b):
            r = wr.move(-ox, -oy)
            pygame.draw.rect(surf, (250, 215, 130), r, border_radius=2)
            pygame.draw.rect(surf, (255, 235, 170), r.inflate(-12, -12), border_radius=2)
        if b.key == "casino":
            pulse = 0.55 + 0.45 * abs(math.sin(ticks / 250))
            gl = _glow_sprite(140, (int(255 * pulse), int(190 * pulse), 60))
            sc = _layout(b)[0].center
            surf.blit(gl, (sc[0] - ox - 140, sc[1] - oy - 140), special_flags=pygame.BLEND_RGB_ADD)
        if b.key == "ballpark":
            r = b.rect
            for fx_, fy_ in ((r.x + 60, r.y + 52), (r.right - 60, r.y + 52), (r.x + 60, r.bottom - 68), (r.right - 60, r.bottom - 68)):
                surf.blit(_glow_sprite(120, (230, 230, 200)), (fx_ - ox - 120, fy_ - oy - 120), special_flags=pygame.BLEND_RGB_ADD)
        if b.key == "club":
            pulse = 0.6 + 0.4 * math.sin(ticks / 300)
            neon = _glow_sprite(150, (int(255 * pulse), 60, int(190 * pulse)))
            sc = _layout(b)[0].center
            surf.blit(neon, (sc[0] - ox - 150, sc[1] - oy - 150), special_flags=pygame.BLEND_RGB_ADD)


def _glow_sprite(r, col):
    key = ("glow", r, col)
    g = _cache.get(key)
    if g is None:
        g = pygame.Surface((r * 2, r * 2))
        for i in range(r, 0, -2):
            t = (1 - i / r) ** 2
            pygame.draw.circle(g, tuple(int(c * t * 0.55) for c in col), (r, r), i)
        _cache[key] = g
    return g


RAIN_TILE = 256


def _rain_tile():
    """A cached, tileable sheet of rain streaks (colorkeyed, so blits are cheap)."""
    t = _cache.get("rain_tile")
    if t is None:
        T = RAIN_TILE
        t = pygame.Surface((T, T))
        t.fill((0, 0, 0))
        r = random.Random(3)
        for _ in range(26):
            x, y = r.randrange(T), r.randrange(T)
            for dx in (0, T, -T):                      # draw wrapped copies so the tile is seamless
                for dy in (0, T, -T):
                    pygame.draw.line(t, (190, 205, 235), (x + dx, y + dy), (x + dx - 4, y + dy + 14), 1)
        t.set_colorkey((0, 0, 0), pygame.RLEACCEL)
        _cache["rain_tile"] = t
    return t


def rain(surf, ticks, rng=None):
    w, h = surf.get_size()
    surf.fill((200, 205, 225), special_flags=pygame.BLEND_RGB_MULT)   # gloomy tint, no per-frame alloc
    t, T = _rain_tile(), RAIN_TILE
    ox = int(ticks * 0.25) % T
    oy = int(ticks * 0.9) % T
    for y in range(oy - T, h, T):
        for x in range(ox - T, w, T):
            surf.blit(t, (x, y))


# ---- interiors ---------------------------------------------------------------------
def _floor(s, room: Room, rng):
    w, h = room.size
    kind = room.floor
    if kind == "wood":
        for y in range(0, h, 22):
            off = rng.randint(0, 120)
            for x in range(-off, w, 160):
                c = shade((150, 108, 72), rng.uniform(0.88, 1.08))
                grad(s, (x, y, 158, 21), shade(c, 1.05), shade(c, 0.92))
                for _ in range(6):
                    gx = rng.randint(x, x + 150)
                    pygame.draw.line(s, shade(c, 0.85), (gx, y + 4), (gx + 30, y + 6))
    elif kind in ("tile", "lino", "diner"):
        size = 48 if kind != "diner" else 40
        s.fill((180, 182, 186))
        for y in range(0, h, size):
            for x in range(0, w, size):
                if kind == "diner":
                    c = (235, 235, 230) if (x // size + y // size) % 2 == 0 else (50, 50, 58)
                else:
                    c = shade((228, 230, 232) if kind == "tile" else (205, 210, 205), rng.uniform(0.96, 1.03))
                grad(s, (x + 1, y + 1, size - 2, size - 2), shade(c, 1.03), shade(c, 0.95))
    elif kind == "carpet":
        s.fill((150, 110, 125))
        noise(s, (0, 0, w, h), (150, 110, 125), 0.08, w * h // 12, rng, (0.6, 1.5))
    elif kind == "club":
        s.fill((28, 20, 34))
        noise(s, (0, 0, w, h), (40, 28, 48), 0.25, w * h // 30, rng, (0.5, 1.2))
    elif kind == "field":
        s.fill((80, 150, 75))
        for x in range(0, w, 60):
            alpha_rect(s, (255, 255, 255, 14) if (x // 60) % 2 else (0, 0, 0, 10), (x, 0, 60, h))
        noise(s, (0, 0, w, h), (80, 150, 75), 0.08, w * h // 40, rng, (0.5, 1.4))
    elif kind == "turf":
        s.fill((70, 140, 70))
        for x in range(0, w, 50):
            alpha_rect(s, (255, 255, 255, 12) if (x // 50) % 2 else (0, 0, 0, 8), (x, 0, 50, h))
    elif kind == "concrete":
        s.fill((150, 150, 140))
        noise(s, (0, 0, w, h), (150, 150, 140), 0.06, w * h // 25, rng, (0.5, 1.6))
        for x in range(0, w, 160):
            pygame.draw.line(s, (130, 130, 120), (x, 0), (x, h), 2)
        for y in range(0, h, 160):
            pygame.draw.line(s, (130, 130, 120), (0, y), (w, y), 2)
    elif kind == "casino":
        s.fill((95, 20, 40))
        for y in range(0, h, 40):
            for x in range(0, w, 40):
                pygame.draw.circle(s, (125, 35, 55), (x + 20, y + 20), 9, 2)
                pygame.draw.circle(s, (180, 140, 60), (x + 20, y + 20), 3)
                pygame.draw.line(s, (80, 15, 32), (x, y), (x + 40, y + 40), 1)
    elif kind == "carpet_aisle":
        s.fill((225, 215, 200))
        noise(s, (0, 0, w, h), (225, 215, 200), 0.04, w * h // 30, rng, (0.6, 1.4))
    elif kind == "rubber":
        s.fill((55, 58, 64))
        noise(s, (0, 0, w, h), (60, 63, 70), 0.15, w * h // 20, rng, (0.5, 1.2))
    elif kind == "deck":
        _deck_floor(s, w, h, rng)
    elif kind == "neighborhood":
        _neighborhood(s, room, rng)
    elif kind == "barber":
        size = 40
        for y in range(0, h, size):
            for x in range(0, w, size):
                c = (245, 240, 242) if (x // size + y // size) % 2 == 0 else (60, 56, 66)
                grad(s, (x + 1, y + 1, size - 2, size - 2), shade(c, 1.03), shade(c, 0.95))
    elif kind == "dark":
        s.fill((48, 46, 52))
        noise(s, (0, 0, w, h), (55, 52, 60), 0.12, w * h // 25, rng, (0.5, 1.3))


def _walls(s, room: Room):
    w, h = room.size
    grad(s, (0, 0, w, 52), shade(room.wall, 1.05), shade(room.wall, 0.85))
    grad(s, (0, 52, w, 8), (60, 45, 35), (40, 30, 25))
    alpha_rect(s, (0, 0, 0, 60), (0, 60, w, 10))
    for x0, x1 in ((0, 18), (w - 18, w)):
        grad(s, (x0, 0, x1 - x0, h), shade(room.wall, 0.75), shade(room.wall, 0.6), horizontal=True)
    grad(s, (0, h - 18, w, 18), shade(room.wall, 0.7), shade(room.wall, 0.55))
    door = pygame.Rect(w // 2 - 60, h - 18, 120, 18)
    pygame.draw.rect(s, (160, 60, 60), door)
    alpha_rect(s, (255, 255, 255, 40), door.inflate(-20, -10), 4)


def _pillow(s, r):
    grad(s, r, (250, 250, 248), (215, 215, 212), 10)


def paint_furniture(s, kind, r, rng):
    r = pygame.Rect(r)
    if paint_extra(s, kind, r, rng):
        return
    if kind == "gridiron":
        paint_gridiron(s, r)
        return
    if kind == "aisle":
        grad(s, r, (180, 30, 50), (140, 20, 40))
        for y in range(r.y, r.bottom, 14):
            alpha_rect(s, (255, 255, 255, 10), (r.x, y, r.w, 2))
        return
    if kind == "stainedglass":
        pygame.draw.rect(s, (90, 80, 70), r.inflate(8, 8), border_radius=30)
        for i, c in enumerate([(220, 60, 80), (60, 120, 220), (250, 200, 60), (90, 180, 110)]):
            grad(s, (r.x, r.y + i * r.h // 4, r.w, r.h // 4), shade(c, 1.2), shade(c, 0.8))
        return
    if kind == "mirrorwall":
        grad(s, r, (215, 235, 245), (160, 190, 210), 4)
        pygame.draw.line(s, (245, 252, 255), (r.x + 20, r.bottom - 4), (r.x + 40, r.y + 4), 3)
        return
    if kind in ("tilefloor", "rug", "dancefloor", "menuboard", "whiteboard", "shelf_back"):
        if kind == "tilefloor":
            pygame.draw.rect(s, (190, 198, 204), r)
            for y in range(r.top, r.bottom, 40):
                for x in range(r.left, r.right, 40):
                    grad(s, (x + 1, y + 1, 38, 38), (232, 240, 245), (205, 215, 222))
        elif kind == "rug":
            grad(s, r, (170, 70, 80), (130, 45, 60), 14)
            pygame.draw.rect(s, (225, 190, 120), r.inflate(-24, -24), 3, border_radius=10)
        elif kind == "menuboard":
            grad(s, r, (40, 40, 44), (25, 25, 28), 6)
            t = font(16).render("BURGERS · FRIES · SHAKES · PICKLES & ICE CREAM", True, (250, 230, 160))
            s.blit(t, t.get_rect(center=r.center))
        elif kind == "whiteboard":
            grad(s, r, (250, 250, 250), (225, 228, 232), 4)
            t = font(13, False).render("Q3 SYNERGY >>> profit", True, (60, 90, 200))
            s.blit(t, t.get_rect(center=r.center))
        elif kind == "shelf_back":
            grad(s, r, (220, 225, 222), (190, 195, 190), 4)
            for i in range(30):
                bx = r.x + 8 + i * 15
                pygame.draw.rect(s, rng.choice([(220, 80, 90), (80, 150, 220), (240, 200, 80), (120, 200, 140)]),
                                 (bx, r.y + 8 + (i % 2) * 24, 11, 18), border_radius=2)
        return
    if kind == "wall":
        grad(s, r, (200, 185, 165), (150, 135, 120), horizontal=True)
        return
    if kind not in ("diamond", "scoreboard"):
        soft_shadow(s, r, (6, 9), 70, 10, 2)
    if kind in ("bed", "bed_red"):
        sheet = (90, 130, 205) if kind == "bed" else (205, 60, 85)
        grad(s, r, (120, 85, 60), (85, 58, 40), 12)
        grad(s, r.inflate(-12, -12), (248, 248, 245), (225, 225, 222), 10)
        _pillow(s, (r.x + 16, r.y + 14, r.w // 2 - 22, 34))
        _pillow(s, (r.centerx + 6, r.y + 14, r.w // 2 - 22, 34))
        blanket = pygame.Rect(r.x + 8, r.y + 58, r.w - 16, r.h - 66)
        grad(s, blanket, shade(sheet, 1.15), shade(sheet, 0.8), 10)
        grad(s, (blanket.x, blanket.y, blanket.w, 12), (250, 250, 248), (220, 220, 218), 6)
    elif kind == "crib":
        grad(s, r, (245, 240, 230), (215, 205, 190), 10)
        grad(s, r.inflate(-14, -14), (190, 220, 245), (160, 195, 230), 8)
        for x in range(r.x + 6, r.right - 4, 10):
            pygame.draw.line(s, (235, 228, 215), (x, r.y + 2), (x, r.y + 8), 3)
            pygame.draw.line(s, (235, 228, 215), (x, r.bottom - 8), (x, r.bottom - 2), 3)
        ball(s, (250, 210, 90), (r.right - 18, r.y + 18), 6, steps=4)
    elif kind == "mirror":
        grad(s, r, (215, 180, 110), (170, 135, 70), 8)
        grad(s, r.inflate(-10, -10), (215, 235, 245), (160, 190, 210), 6)
        pygame.draw.line(s, (240, 250, 255), (r.x + 14, r.bottom - 10), (r.x + 30, r.y + 8), 3)
    elif kind == "fridge":
        grad(s, r, (250, 250, 252), (205, 208, 214), 10, horizontal=True)
        pygame.draw.line(s, (185, 188, 195), (r.x + 4, r.y + 48), (r.right - 4, r.y + 48), 2)
        pygame.draw.rect(s, (170, 172, 180), (r.right - 16, r.y + 14, 5, 26), border_radius=2)
        pygame.draw.rect(s, (170, 172, 180), (r.right - 16, r.y + 60, 5, 40), border_radius=2)
        for i, c in enumerate([(230, 80, 90), (80, 170, 220), (250, 200, 80)]):
            ball(s, c, (r.x + 18 + i * 16, r.y + 76 + (i % 2) * 10), 5, steps=3)
    elif kind == "kitchen":
        grad(s, r, (210, 205, 198), (170, 165, 158), 6)
        grad(s, (r.x, r.y, r.w, 18), (235, 232, 228), (205, 200, 195), 6)
        for i in range(2):
            pygame.draw.circle(s, (50, 50, 55), (r.x + 40 + i * 60, r.y + 46), 16)
            pygame.draw.circle(s, (80, 80, 88), (r.x + 40 + i * 60, r.y + 46), 10)
    elif kind == "couch":
        grad(s, r, (120, 85, 150), (80, 55, 105), 16)
        grad(s, (r.x, r.y, r.w, 26), (140, 105, 170), (105, 75, 135), 12)
        for i in range(2):
            grad(s, (r.x + 18 + i * (r.w - 36) // 2, r.y + 28, (r.w - 44) // 2, r.h - 40),
                 (150, 115, 180), (110, 80, 140), 10)
        grad(s, (r.x, r.y + 10, 18, r.h - 14), (110, 78, 140), (80, 55, 105), 8)
        grad(s, (r.right - 18, r.y + 10, 18, r.h - 14), (110, 78, 140), (80, 55, 105), 8)
    elif kind == "shower":
        grad(s, r, (215, 228, 236), (180, 196, 206), 8)
        alpha_rect(s, (170, 215, 240, 110), r.inflate(-14, -14), 6)
        pygame.draw.circle(s, (180, 185, 195), (r.x + 30, r.y + 24), 12)
        for i in range(8):
            pygame.draw.circle(s, (120, 125, 135), (r.x + 24 + (i % 4) * 4, r.y + 20 + (i // 4) * 6), 1)
        pygame.draw.circle(s, (120, 130, 140), r.center, 6)
    elif kind == "toilet":
        grad(s, (r.x + 8, r.y, r.w - 16, 22), (250, 250, 252), (215, 218, 224), 6)
        pygame.draw.ellipse(s, (240, 242, 246), (r.x, r.y + 16, r.w, r.h - 16))
        pygame.draw.ellipse(s, (205, 225, 235), (r.x + 12, r.y + 26, r.w - 24, r.h - 36))
    elif kind == "sink":
        grad(s, r, (245, 245, 248), (210, 212, 218), 10)
        pygame.draw.ellipse(s, (200, 215, 225), r.inflate(-18, -16))
        pygame.draw.rect(s, (180, 185, 195), (r.centerx - 3, r.y + 2, 6, 12), border_radius=2)
    elif kind == "plant":
        grad(s, (r.x + 8, r.y + r.h // 2, r.w - 16, r.h // 2), (190, 110, 70), (140, 75, 45), 6)
        for i in range(9):
            a = i / 9 * math.tau
            ball(s, (70, 140, 70), (r.centerx + math.cos(a) * 12, r.y + 14 + math.sin(a) * 9), 10, steps=4)
    elif kind in ("counter_red", "counter_green", "bar"):
        top = {"counter_red": (200, 55, 60), "counter_green": (60, 165, 105), "bar": (120, 75, 45)}[kind]
        grad(s, r, shade(top, 0.95), shade(top, 0.62), 8)
        grad(s, (r.x, r.y, r.w, 18), (240, 238, 232) if kind != "bar" else (160, 110, 70),
             (205, 200, 192) if kind != "bar" else (110, 72, 45), 8)
        if kind == "bar":
            for i in range(10):
                bx = r.x + 20 + i * 25
                c = rng.choice([(90, 160, 90), (170, 80, 60), (200, 190, 120), (120, 120, 200)])
                pygame.draw.rect(s, c, (bx, r.y - 28, 9, 26), border_radius=3)
                pygame.draw.rect(s, shade(c, 1.3), (bx + 2, r.y - 24, 2, 16))
    elif kind in ("desk", "desk_white"):
        top = (150, 110, 75) if kind == "desk" else (240, 242, 246)
        grad(s, r, shade(top, 1.05), shade(top, 0.75), 6)
        grad(s, (r.centerx - 26, r.y - 26, 52, 34), (50, 55, 65), (30, 32, 40), 4)
        grad(s, (r.centerx - 22, r.y - 22, 44, 26), (110, 170, 230), (60, 110, 170), 3)
        pygame.draw.rect(s, (60, 62, 70), (r.centerx - 30, r.y + 18, 60, 10), border_radius=3)
    elif kind == "dj":
        grad(s, r, (40, 40, 48), (20, 20, 26), 10)
        for i in range(2):
            c = (r.x + 50 + i * 120, r.centery)
            pygame.draw.circle(s, (15, 15, 18), c, 26)
            pygame.draw.circle(s, (60, 60, 70), c, 8)
        for i in range(8):
            pygame.draw.circle(s, [(255, 60, 160), (60, 200, 255), (255, 220, 60)][i % 3], (r.x + 90 + i * 6, r.y + 14), 2)
    elif kind == "vip":
        grad(s, r, (130, 30, 70), (80, 15, 40), 18)
        grad(s, r.inflate(-30, -30), (60, 50, 55), (35, 28, 32), 30)
        pygame.draw.circle(s, (220, 200, 120), r.center, 6)
    elif kind == "loungetable":
        pygame.draw.ellipse(s, (50, 40, 60), r)
        pygame.draw.ellipse(s, (90, 75, 110), r.inflate(-12, -12))
        ball(s, (240, 90, 160), (r.centerx - 14, r.centery), 6, steps=4)
        ball(s, (120, 220, 240), (r.centerx + 14, r.centery + 4), 6, steps=4)
    elif kind == "stool":
        ball(s, (200, 55, 60), r.center, r.w // 2, steps=5)
    elif kind == "table":
        grad(s, r, (240, 235, 225), (205, 198, 186), 14)
        for dx in (-30, 30):
            pygame.draw.ellipse(s, (250, 250, 250), (r.centerx + dx - 14, r.centery - 10, 28, 20))
            ball(s, (200, 140, 70), (r.centerx + dx, r.centery - 1), 6, steps=3)
    elif kind == "cooler":
        grad(s, r, (220, 225, 235), (180, 185, 195), 8)
        ball(s, (120, 190, 240), (r.centerx, r.y + 14), 14, steps=5)
    elif kind == "shelf":
        grad(s, r, (160, 120, 85), (115, 82, 56), 4)
        for y in range(r.y + 8, r.bottom - 8, 26):
            for x in range(r.x + 5, r.right - 6, 12):
                pygame.draw.rect(s, rng.choice([(220, 80, 90), (80, 150, 220), (240, 200, 80), (240, 240, 240)]),
                                 (x, y, 9, 18), border_radius=2)
    elif kind == "exambed":
        grad(s, r, (200, 205, 215), (160, 165, 175), 10)
        grad(s, r.inflate(-12, -12), (120, 190, 200), (90, 160, 170), 8)
        alpha_rect(s, (255, 255, 255, 120), (r.x + 30, r.y + 10, r.w - 60, r.h - 20), 4)
    elif kind == "bench":
        grad(s, r, (100, 150, 200), (70, 110, 160), 10)
    elif kind == "piercechair":
        grad(s, r, (40, 40, 45), (20, 20, 24), 18)
        grad(s, r.inflate(-16, -16), (160, 30, 45), (110, 20, 30), 14)
        pygame.draw.circle(s, (230, 230, 240), (r.right + 16, r.y + 20), 10)
    elif kind == "display":
        grad(s, r, (30, 30, 34), (15, 15, 18), 6)
        alpha_rect(s, (200, 220, 240, 60), r.inflate(-8, -8), 4)
        for i in range(12):
            ball(s, (215, 220, 230), (r.x + 14 + i * 17, r.centery + (i % 2) * 6), 4, steps=3)
    elif kind == "bed_luxe":
        grad(s, r, (70, 50, 40), (40, 28, 22), 14)
        grad(s, (r.x, r.y - 14, r.w, 24), (90, 65, 50), (55, 40, 30), 10)
        grad(s, r.inflate(-12, -12), (250, 248, 242), (228, 222, 214), 12)
        for i in range(3):
            _pillow(s, (r.x + 14 + i * (r.w - 28) // 3, r.y + 12, (r.w - 40) // 3, 30))
        blanket = pygame.Rect(r.x + 8, r.y + 54, r.w - 16, r.h - 62)
        grad(s, blanket, (220, 190, 120), (170, 135, 70), 10)
        grad(s, (blanket.x, blanket.y, blanket.w, 12), (250, 248, 242), (225, 220, 212), 6)
        for i in range(6):
            pygame.draw.circle(s, (240, 215, 150), (blanket.x + 20 + i * (blanket.w - 40) // 5, blanket.centery + 6), 2)
    elif kind == "crib_nursery":
        alpha_ellipse(s, (250, 200, 230, 90), r.inflate(70, 60))
        grad(s, r, (250, 245, 235), (225, 215, 200), 12)
        grad(s, r.inflate(-14, -14), (250, 210, 230), (230, 180, 210), 10)
        for x in range(r.x + 6, r.right - 4, 10):
            pygame.draw.line(s, (240, 232, 220), (x, r.y + 2), (x, r.y + 8), 3)
        for i, c in enumerate([(250, 210, 90), (140, 200, 240), (240, 140, 180), (150, 220, 160)]):
            pygame.draw.line(s, (200, 200, 205), (r.centerx, r.y - 10), (r.x + 20 + i * 24, r.y + 14), 1)
            ball(s, c, (r.x + 20 + i * 24, r.y + 16), 6, steps=4)
    elif kind == "kitchen_pro":
        grad(s, r, (70, 70, 78), (40, 40, 46), 6)
        grad(s, (r.x, r.y, r.w, 18), (235, 235, 238), (200, 200, 205), 6)
        for i in range(4):
            cx, cy = r.x + 28 + (i % 2) * 44, r.y + 34 + (i // 2) * 26
            pygame.draw.circle(s, (30, 30, 34), (cx, cy), 11)
            pygame.draw.circle(s, (200, 70, 50) if i == 0 else (70, 70, 78), (cx, cy), 6)
        grad(s, (r.right - 70, r.y + 24, 56, 46), (180, 185, 195), (130, 135, 145), 6)
        pygame.draw.rect(s, (60, 60, 66), (r.right - 62, r.y + 30, 40, 22), border_radius=3)
    elif kind == "tv":
        grad(s, (r.x + 30, r.bottom - 6, r.w - 60, 10), (120, 90, 60), (80, 60, 40), 4)
        grad(s, r, (30, 30, 36), (15, 15, 18), 6)
        grad(s, r.inflate(-8, -8), (60, 110, 170), (30, 60, 110), 4)
        pygame.draw.polygon(s, (110, 160, 210), [(r.x + 20, r.bottom - 5), (r.x + 60, r.y + 5), (r.x + 80, r.y + 5), (r.x + 40, r.bottom - 5)])
    elif kind == "gym":
        grad(s, r, (60, 60, 70), (40, 40, 48), 10)
        grad(s, (r.x + 10, r.y + 10, 70, r.h - 20), (50, 50, 56), (30, 30, 34), 8)
        pygame.draw.rect(s, (90, 90, 100), (r.x + 18, r.y + 18, 54, 8), border_radius=3)
        for i in range(3):
            y = r.y + 30 + i * 30
            pygame.draw.line(s, (180, 185, 195), (r.x + 100, y), (r.right - 14, y), 4)
            for x in (r.x + 100, r.right - 14):
                pygame.draw.circle(s, (40, 40, 46), (x, y), 9)
    elif kind == "shower_rain":
        grad(s, r, (220, 225, 230), (175, 185, 195), 8)
        grad(s, r.inflate(-10, -10), (60, 64, 70), (40, 44, 50), 6)
        alpha_rect(s, (170, 215, 240, 90), r.inflate(-14, -14), 6)
        pygame.draw.rect(s, (200, 205, 215), (r.centerx - 30, r.y + 18, 60, 60), border_radius=8)
        for i in range(36):
            pygame.draw.circle(s, (120, 125, 135), (r.centerx - 24 + (i % 6) * 10, r.y + 24 + (i // 6) * 10), 1)
        for i in range(10):
            pygame.draw.line(s, (200, 230, 250), (r.x + 30 + i * 10, r.y + 90), (r.x + 26 + i * 10, r.y + 130), 1)
    elif kind == "hottub":
        grad(s, r, (150, 110, 80), (105, 75, 55), 26)
        inner = r.inflate(-28, -28)
        grad(s, inner, (90, 200, 220), (40, 140, 180), 22)
        for i in range(18):
            rr = random.Random(i)
            pygame.draw.circle(s, (220, 245, 250), (rr.randint(inner.x + 10, inner.right - 10),
                                                    rr.randint(inner.y + 10, inner.bottom - 10)), rr.randint(2, 5), 1)
        alpha_rect(s, (255, 255, 255, 50), (inner.x + 10, inner.y + 8, inner.w - 20, 10), 6)
    elif kind == "diamond":
        cx, cy = r.centerx, r.centery
        pts = [(cx, r.bottom), (r.right, cy), (cx, r.top), (r.x, cy)]
        pygame.draw.polygon(s, (190, 140, 90), pts)
        noise(s, r.inflate(-160, -140), (190, 140, 90), 0.08, 1500, rng, (0.5, 1.5))
        inner = [(cx, r.bottom - 90), (r.right - 110, cy), (cx, r.top + 90), (r.x + 110, cy)]
        pygame.draw.polygon(s, (85, 155, 80), inner)
        for x, y in pts:
            soft_shadow(s, (x - 12, y - 12, 24, 24), (2, 3), 40, 4, 1)
            pygame.draw.rect(s, (250, 250, 250), (x - 12, y - 12, 24, 24), border_radius=3)
        pygame.draw.circle(s, (180, 130, 85), (cx, cy + 10), 30)
        pygame.draw.rect(s, (250, 250, 250), (cx - 10, cy + 6, 20, 6))
        for x0 in (r.x, r.right):
            pygame.draw.line(s, (250, 250, 250), (cx, r.bottom), (x0 + (cx - x0) * -0.3, cy - (r.bottom - cy) * 1.3), 3)
    elif kind == "bleachers":
        for i in range(5):
            grad(s, (r.x, r.y + i * 28, r.w, 26), (200, 205, 212), (150, 155, 165), 4)
        crowd(s, pygame.Rect(r.x, r.y - 30, r.w, r.h + 10), r.x + r.y, 0.17, (60, 110, 200))
    elif kind == "scoreboard":
        grad(s, r, (30, 34, 40), (15, 18, 22), 8)
    elif kind == "dugout":
        grad(s, r, (40, 90, 160), (25, 60, 115), 10)
        grad(s, r.inflate(-12, -16), (30, 30, 36), (15, 15, 18), 6)
        for i in range(5):
            pygame.draw.rect(s, (200, 170, 120), (r.x + 16 + i * 34, r.bottom - 14, 6, 26), border_radius=2)
    elif kind == "cage":
        grad(s, r, (90, 150, 85), (70, 130, 70), 6)
        pygame.draw.rect(s, (190, 140, 90), r.inflate(-60, -60), border_radius=10)
        for x in range(r.x, r.right + 1, 14):
            pygame.draw.line(s, (60, 60, 66), (x, r.y), (x, r.bottom), 1)
        for y in range(r.y, r.bottom + 1, 14):
            pygame.draw.line(s, (60, 60, 66), (r.x, y), (r.right, y), 1)
        grad(s, (r.centerx - 22, r.y + 10, 44, 50), (80, 80, 90), (50, 50, 58), 6)
    elif kind == "concession":
        grad(s, r, (220, 60, 50), (160, 35, 30), 8)
        for i in range(0, r.w, 20):
            col = (250, 250, 245) if (i // 20) % 2 else (220, 60, 50)
            grad(s, (r.x + i, r.y - 26, 20, 24), shade(col, 1.05), shade(col, 0.85))
        t = font(14).render("HOT DOGS · NACHOS · BEER", True, (255, 240, 200))
        s.blit(t, t.get_rect(center=(r.centerx, r.centery + 6)))
    elif kind == "counter_orange":
        grad(s, r, (230, 130, 50), (170, 85, 25), 8)
        grad(s, (r.x, r.y, r.w, 18), (240, 236, 228), (205, 198, 190), 8)
    elif kind == "toolwall":
        grad(s, r, (170, 140, 100), (130, 100, 70), 4)
        for i in range(14):
            x = r.x + 14 + i * 32
            c = rng.choice([(200, 60, 50), (240, 190, 50), (60, 120, 200), (90, 90, 100)])
            pygame.draw.rect(s, c, (x, r.y + 10, 8, 30), border_radius=2)
            pygame.draw.rect(s, (180, 185, 195), (x - 4, r.y + 38, 16, 8), border_radius=2)
    elif kind in ("counter_glass", "counter_pink"):
        base = (60, 60, 80) if kind == "counter_glass" else (230, 90, 150)
        grad(s, r, shade(base, 1.0), shade(base, 0.65), 8)
        alpha_rect(s, (200, 230, 250, 110) if kind == "counter_glass" else (255, 255, 255, 60), (r.x + 6, r.y + 4, r.w - 12, 20), 6)
        if kind == "counter_glass":
            for i in range(8):
                ball(s, (240, 210, 90) if i % 2 else (210, 230, 250), (r.x + 40 + i * 58, r.y + 14), 5, steps=4)
    elif kind == "jewelcase":
        grad(s, r, (50, 48, 62), (30, 28, 40), 8)
        alpha_rect(s, (200, 230, 250, 90), r.inflate(-10, -10), 6)
        for i in range(6):
            x = r.x + 18 + i * (r.w - 36) // 5
            pygame.draw.circle(s, (235, 200, 80), (x, r.centery + 4), 8, 3)
            ball(s, (220, 240, 255), (x, r.centery - 5), 4, steps=3)
    elif kind == "flowers":
        grad(s, (r.x + 10, r.centery, r.w - 20, r.h // 2), (150, 110, 80), (110, 78, 55), 8)
        fr = random.Random(r.x)
        for _ in range(26):
            x, y = fr.randint(r.x + 12, r.right - 12), fr.randint(r.y + 6, r.centery + 8)
            pygame.draw.circle(s, (70, 130, 60), (x, y + 6), 5)
            ball(s, fr.choice([(230, 60, 90), (250, 210, 80), (250, 250, 250), (200, 120, 230), (250, 140, 60)]), (x, y), 7, steps=4)
    elif kind == "petcage":
        grad(s, r, (200, 205, 215), (160, 165, 175), 8)
        grad(s, r.inflate(-12, -12), (240, 235, 210), (215, 205, 175), 6)
        for x in range(r.x + 4, r.right, 12):
            pygame.draw.line(s, (150, 155, 165), (x, r.y + 2), (x, r.bottom - 2), 2)
    elif kind == "rack":
        pygame.draw.rect(s, (180, 180, 190), (r.centerx - 3, r.y, 6, r.h), border_radius=3)
        for i in range(7):
            c = [(230, 80, 140), (80, 200, 220), (250, 220, 80), (40, 40, 46), (250, 250, 250)][i % 5]
            grad(s, (r.x + 4, r.y + 8 + i * 26, r.w - 8, 22), shade(c, 1.1), shade(c, 0.8), 6)
    elif kind == "pew":
        grad(s, r, (140, 95, 60), (100, 68, 42), 8)
        grad(s, (r.x, r.y, r.w, 12), (160, 112, 74), (120, 82, 54), 6)
    elif kind == "altar":
        grad(s, r, (250, 248, 240), (215, 210, 200), 8)
        grad(s, (r.x, r.y, r.w, 12), (220, 190, 110), (190, 155, 80), 6)
        for x in (r.x + 24, r.right - 24):
            pygame.draw.rect(s, (250, 245, 225), (x - 4, r.y - 22, 8, 22), border_radius=2)
            pygame.draw.circle(s, (255, 200, 80), (x, r.y - 26), 5)
    elif kind == "treadmill":
        grad(s, r, (60, 62, 70), (35, 36, 42), 12)
        grad(s, r.inflate(-24, -40).move(0, 10), (30, 30, 34), (20, 20, 24), 6)
        grad(s, (r.x + 10, r.y + 6, r.w - 20, 20), (90, 95, 105), (60, 62, 70), 6)
        pygame.draw.rect(s, (90, 200, 120), (r.centerx - 14, r.y + 11, 28, 8), border_radius=2)
    elif kind == "tickerboard":
        grad(s, r, (20, 24, 30), (8, 10, 14), 8)
        pygame.draw.rect(s, (60, 70, 80), r, 3, border_radius=8)
    elif kind == "tradedesk":
        grad(s, r, (60, 60, 70), (35, 35, 42), 8)
        for i in range(2):
            m = pygame.Rect(r.x + 16 + i * (r.w // 2), r.y - 22, r.w // 2 - 26, 30)
            grad(s, m, (30, 32, 40), (15, 16, 20), 4)
            pts = [(m.x + 4 + j * (m.w - 8) / 6, m.bottom - 6 - ((j * 37 + i * 11) % 17)) for j in range(7)]
            pygame.draw.lines(s, (90, 220, 120) if i else (230, 80, 80), False, pts, 2)
    elif kind == "armydesk":
        grad(s, r, (95, 105, 70), (65, 72, 48), 6)
        grad(s, (r.x, r.y, r.w, 16), (120, 130, 90), (90, 100, 66), 6)
        t = font(12).render("RECRUITING · UNCLE GENITOPIA WANTS YOU", True, (240, 230, 190))
        s.blit(t, t.get_rect(center=(r.centerx, r.centery + 8)))
    elif kind == "range":
        grad(s, r, (190, 170, 120), (160, 140, 95), 6)
        for i in range(6):
            lane = pygame.Rect(r.x + 10 + i * (r.w - 20) // 6, r.y + 10, (r.w - 20) // 6 - 8, r.h - 30)
            grad(s, lane, (210, 195, 150), (180, 165, 120), 4)
            c = (lane.centerx, lane.y + 34)
            for rad, col in ((22, (250, 250, 250)), (16, (220, 40, 50)), (10, (250, 250, 250)), (5, (220, 40, 50))):
                pygame.draw.circle(s, col, c, rad)
        grad(s, (r.x, r.bottom - 20, r.w, 20), (120, 110, 80), (90, 82, 60), 4)
    elif kind == "jet":
        jet_top(s, r, "airforce")
        t = font(14).render("GENITOPIA AIR FORCE", True, (60, 70, 90))
        s.blit(t, t.get_rect(center=(r.centerx - 10, r.bottom + 4)))
    elif kind == "crates":
        for i in range(3):
            cr = pygame.Rect(r.x + (i % 2) * r.w // 2, r.y + (i // 2) * r.h // 2, r.w // 2 - 4, r.h // 2 - 4)
            grad(s, cr, (150, 120, 75), (110, 85, 50), 4)
            pygame.draw.line(s, (90, 70, 40), cr.topleft, cr.bottomright, 3)
            pygame.draw.line(s, (90, 70, 40), cr.topright, cr.bottomleft, 3)
    elif kind == "flagpole":
        pygame.draw.rect(s, (180, 180, 190), (r.centerx - 2, r.y, 4, r.h))
        grad(s, (r.centerx + 2, r.y + 4, 60, 36), (60, 110, 200), (40, 80, 160))
        pygame.draw.rect(s, (220, 60, 80), (r.centerx + 2, r.y + 26, 60, 6))
    elif kind == "chalkboard":
        grad(s, r, (40, 70, 55), (30, 55, 42), 4)
        pygame.draw.rect(s, (150, 110, 70), r, 4, border_radius=4)
        t = font(15, False).render("Lift > Drag   ·   Profit = Revenue - Costs   ·   Wrap it up!", True, (235, 235, 220))
        s.blit(t, t.get_rect(center=r.center))
    elif kind == "podium":
        grad(s, r, (130, 90, 55), (90, 60, 36), 8)
        grad(s, (r.x, r.y, r.w, 12), (160, 115, 75), (120, 82, 50), 6)
        pygame.draw.circle(s, (220, 190, 100), (r.centerx, r.centery + 6), 9)
    elif kind == "desk_small":
        grad(s, r, (170, 130, 90), (130, 95, 62), 6)
        pygame.draw.rect(s, (240, 240, 235), (r.x + 20, r.y + 12, 34, 24), border_radius=2)
        pygame.draw.line(s, (60, 60, 200), (r.x + 70, r.y + 14), (r.x + 100, r.y + 34), 3)
    elif kind == "slotmachine":
        grad(s, r, (200, 40, 70), (130, 20, 45), 10)
        grad(s, (r.x + 6, r.y + 6, r.w - 12, 20), (250, 210, 90), (200, 150, 40), 6)
        grad(s, (r.x + 8, r.y + 32, r.w - 16, 30), (250, 250, 245), (210, 210, 205), 4)
        for i in range(3):
            pygame.draw.circle(s, [(220, 40, 60), (240, 200, 60), (120, 60, 160)][i], (r.x + 16 + i * 14, r.y + 47), 4)
        pygame.draw.line(s, (180, 180, 190), (r.right - 2, r.y + 30), (r.right + 6, r.y + 18), 3)
        pygame.draw.circle(s, (220, 40, 60), (r.right + 6, r.y + 16), 5)
    elif kind == "bjtable":
        pygame.draw.ellipse(s, (90, 55, 35), r.inflate(0, 40).move(0, 20))
        pygame.draw.ellipse(s, (30, 120, 70), r.inflate(-16, 24).move(0, 20))
        pygame.draw.rect(s, (90, 55, 35), (r.x, r.y - 20, r.w, 30))
        t = font(12).render("BLACKJACK PAYS 3 TO 2", True, (240, 220, 140))
        s.blit(t, t.get_rect(center=(r.centerx, r.centery + 30)))
        for i in range(5):
            pygame.draw.circle(s, (60, 150, 90), (r.x + 50 + i * 40, r.bottom + 16), 12, 2)
    elif kind == "roulette":
        grad(s, r, (90, 55, 35), (60, 36, 22), 16)
        grad(s, r.inflate(-14, -14), (30, 120, 70), (20, 95, 55), 12)
        c = (r.x + 70, r.centery)
        for i, n in enumerate(range(37)):
            a0 = i / 37 * math.tau
            col = (30, 140, 70) if i == 0 else (200, 30, 40) if i % 2 else (20, 20, 24)
            pygame.draw.polygon(s, col, [c, (c[0] + math.cos(a0) * 52, c[1] + math.sin(a0) * 52),
                                         (c[0] + math.cos(a0 + 0.17) * 52, c[1] + math.sin(a0 + 0.17) * 52)])
        pygame.draw.circle(s, (120, 80, 45), c, 22)
        pygame.draw.circle(s, (220, 190, 100), c, 6)
        for i in range(12):
            col = (200, 30, 40) if i % 2 else (20, 20, 24)
            pygame.draw.rect(s, col, (r.x + 140 + (i % 6) * 26, r.y + 28 + (i // 6) * 40, 22, 34), border_radius=3)
    elif kind == "sportsbook":
        grad(s, r, (40, 40, 60), (20, 20, 34), 8)
        grad(s, (r.x, r.y, r.w, 16), (220, 220, 230), (180, 180, 190), 6)
        t = font(13).render("SPORTSBOOK", True, (120, 220, 255))
        s.blit(t, t.get_rect(center=(r.centerx, r.centery + 6)))
    elif kind == "screens":
        for i in range(3):
            sr = pygame.Rect(r.x + i * 68, r.y, 62, r.h)
            grad(s, sr, (30, 34, 44), (15, 16, 22), 4)
            grad(s, sr.inflate(-6, -6), (60, 140, 70), (30, 90, 40), 3)
            pygame.draw.circle(s, (250, 250, 250), (sr.centerx, sr.centery), 4)
    elif kind == "dresser":
        grad(s, r, (150, 105, 70), (105, 72, 48), 6)
        for i in range(2):
            pygame.draw.line(s, (90, 60, 40), (r.x + 4, r.y + 20 + i * 20), (r.right - 4, r.y + 20 + i * 20), 2)
            pygame.draw.circle(s, (220, 190, 110), (r.centerx, r.y + 12 + i * 20), 3)


def paint_gridiron(s, r, home=(60, 110, 200), away=(200, 40, 60)):
    r = pygame.Rect(r)
    pygame.draw.rect(s, (80, 150, 75), r)
    ez = r.w // 12
    grad(s, (r.x, r.y, ez, r.h), shade(away, 1.1), shade(away, 0.8))
    grad(s, (r.right - ez, r.y, ez, r.h), shade(home, 1.1), shade(home, 0.8))
    for i in range(11):
        x = r.x + ez + i * (r.w - 2 * ez) / 10
        pygame.draw.line(s, (245, 245, 245), (x, r.y), (x, r.bottom), 3 if i % 5 == 0 else 2)
        if 0 < i < 10:
            t = font(14).render(str(min(i, 10 - i) * 10), True, (240, 240, 240))
            s.blit(t, t.get_rect(center=(x, r.bottom - 20)))
    pygame.draw.rect(s, (245, 245, 245), r, 3)
    for gx in (r.x - 6, r.right + 6):
        pygame.draw.line(s, (250, 220, 60), (gx, r.centery - 50), (gx, r.centery + 50), 6)
    t = font(28).render("GENITOPIA", True, (240, 240, 240))
    s.blit(t, t.get_rect(center=r.center))


def _bowl(s, b: Building):
    r = b.rect
    soft_shadow(s, r, (14, 16), 90, 40, 3)
    pygame.draw.rect(s, (150, 148, 145), r, border_radius=60)
    for i, c in enumerate([(230, 80, 140), (200, 60, 120), (235, 95, 150)]):
        inner = r.inflate(-24 - i * 30, -24 - i * 30)
        pygame.draw.rect(s, c, inner, border_radius=50)
        rng = random.Random(i + 40)
        for _ in range(160):
            side = rng.random()
            if side < 0.5:
                px, py = rng.randint(inner.x + 10, inner.right - 10), rng.choice((inner.y + 8, inner.bottom - 8))
            else:
                px, py = rng.choice((inner.x + 8, inner.right - 8)), rng.randint(inner.y + 10, inner.bottom - 10)
            pygame.draw.circle(s, rng.choice([(240, 200, 160), (120, 80, 50), (250, 250, 250), (60, 110, 200)]), (px, py), 3)
    paint_gridiron(s, r.inflate(-150, -150))
    gate = pygame.Rect(r.centerx - 90, r.y - 4, 180, 50)
    soft_shadow(s, gate, (4, 6), 70, 8, 2)
    grad(s, gate, (230, 80, 140), (170, 50, 100), 10)
    t = font(18).render("GENITOPIA BOWL", True, (255, 255, 255))
    s.blit(t, t.get_rect(center=gate.center))


def room_surface(room: Room, upgrades=()):
    key = ("room", room.key, tuple(sorted(upgrades)) if room.key == "home" else ())
    s = _cache.get(key)
    if s is None:
        s = pygame.Surface(room.size)
        rng = random.Random(room.key)
        _floor(s, room, rng)
        if room.floor != "neighborhood":
            _walls(s, room)
        for f in sorted(room.furniture, key=lambda f: (f.solid, f.rect.bottom)):
            if f.present(upgrades):
                paint_furniture(s, f.kind_for(upgrades), f.rect, rng)
        _cache[key] = s
    return s


def room_occluders(room: Room):
    out = []
    for f in room.furniture:
        if f.occlude:
            r = f.rect
            out.append((r.bottom, pygame.Rect(r.x - 10, r.y - 4, r.w + 20, r.h + 16)))
            if f.kind in ("desk", "desk_white"):       # the monitor sticks up above the desk
                out.append((r.bottom, pygame.Rect(r.centerx - 28, r.y - 28, 56, 40)))
    return out


def dance_floor(surf, rect, ticks):
    rect = pygame.Rect(rect)
    size = 35
    for y in range(rect.top, rect.bottom, size):
        for x in range(rect.left, rect.right, size):
            i = (x // size * 3 + y // size * 5 + ticks // 400) % 7
            c = [(255, 60, 160), (60, 200, 255), (255, 220, 60), (140, 80, 255), (40, 30, 60),
                 (255, 120, 60), (60, 255, 160)][i]
            grad(surf, (x + 2, y + 2, size - 4, size - 4), shade(c, 1.1), shade(c, 0.7), 4)


def club_lights(surf, cam, ticks):
    for i in range(6):
        a = ticks / 600 + i
        x = 630 + math.cos(a * 1.3) * 200 - cam[0]
        y = 370 + math.sin(a) * 150 - cam[1]
        col = [(255, 60, 160), (60, 200, 255), (255, 230, 60)][i % 3]
        surf.blit(_glow_sprite(80, col), (x - 80, y - 80), special_flags=pygame.BLEND_RGB_ADD)


# ---- event props -----------------------------------------------------------------
EVENT_LOOKS = {
    "busker": Character("penis", "Sax", "Brown", "Black", "tophat"),
    "giveaway": Character("vagina", "Nurse Ova", "Ebony", "Black", "glasses"),
    "preacher": Character("penis", "Preacher", "Pink", "Gray", ""),
}


def draw_event(surf, ev, pos, ticks, scale):
    x, y = pos
    k = ev.key
    if k in EVENT_LOOKS:
        if k == "giveaway":
            soft_shadow(surf, (x - 70, y - 30, 70, 30), (4, 6), 60, 6, 1)
            grad(surf, (x - 70, y - 30, 70, 30), (240, 240, 245), (200, 205, 215), 6)
            for i in range(4):
                ball(surf, [(240, 90, 150), (90, 160, 240)][i % 2], (x - 60 + i * 15, y - 24), 4, steps=3)
        draw_character(surf, EVENT_LOOKS[k], (x + (10 if k == "giveaway" else 0), y), scale, ticks=ticks)
        if k == "busker":
            pygame.draw.line(surf, (220, 180, 70), (x + 20 * scale * 2.5, y - 60 * scale * 2.5),
                             (x + 34, y - 20), 5)
            for i in range(3):
                nx = x + 30 + i * 12 + math.sin(ticks / 200 + i) * 6
                ny = y - 80 - i * 14 - (ticks / 20 + i * 20) % 30
                pygame.draw.circle(surf, (40, 30, 30), (nx, ny), 4)
                pygame.draw.line(surf, (40, 30, 30), (nx + 3, ny), (nx + 3, ny - 12), 2)
        if k == "preacher":
            grad(surf, (x + 18, y - 110, 56, 40), (250, 250, 240), (215, 215, 205), 4)
            t = font(11).render("REPENT", True, (180, 30, 30))
            surf.blit(t, t.get_rect(center=(x + 46, y - 90)))
    elif k == "tacotruck":
        r = pygame.Rect(x - 90, y - 70, 180, 80)
        soft_shadow(surf, r, (6, 10), 80, 10)
        grad(surf, r, (245, 200, 70), (210, 150, 40), 14)
        grad(surf, (r.x + 30, r.y + 12, 90, 30), (60, 50, 50), (35, 30, 30), 4)
        t = font(13).render("TACOS!", True, (190, 40, 40))
        surf.blit(t, t.get_rect(center=(r.centerx, r.bottom - 16)))
        for wx in (r.x + 30, r.right - 30):
            pygame.draw.circle(surf, (30, 30, 30), (wx, r.bottom), 14)
            pygame.draw.circle(surf, (150, 150, 155), (wx, r.bottom), 6)
    elif k == "wallet":
        r = pygame.Rect(x - 14, y - 8, 28, 18)
        alpha_ellipse(surf, (0, 0, 0, 60), (x - 16, y + 4, 34, 8))
        grad(surf, r, (130, 80, 50), (95, 55, 35), 4)
        pygame.draw.rect(surf, (90, 160, 90), (x - 6, y - 12, 14, 6), border_radius=1)
        sparkle = 3 + 2 * math.sin(ticks / 150)
        pygame.draw.circle(surf, (255, 255, 220), (x + 14, y - 14), sparkle)
    elif k == "blockparty":
        for i in range(9):
            lx = x - 120 + i * 30
            ly = y - 110 + math.sin(i * 0.8) * 10
            col = [(255, 90, 160), (90, 200, 255), (255, 220, 90)][i % 3]
            surf.blit(_glow_sprite(14, col), (lx - 14, ly - 14), special_flags=pygame.BLEND_RGB_ADD)
            pygame.draw.circle(surf, col, (lx, ly), 4)
        for side in (-1, 1):
            r = pygame.Rect(x + side * 110 - 18, y - 60, 36, 60)
            grad(surf, r, (50, 50, 58), (25, 25, 30), 6)
            pygame.draw.circle(surf, (90, 90, 100), (r.centerx, r.y + 38), 12)
        for i, (dx, look) in enumerate(((-50, Character("vagina", "D1", "Tan", "Red")),
                                         (40, Character("penis", "D2", "Ebony", "Black")))):
            draw_character(surf, look, (x + dx, y + 6), scale * 0.9, ticks=ticks * 2 + i * 500)
    elif k == "puppy":
        bx, by = x, y - 14 + abs(math.sin(ticks / 150)) * -4
        alpha_ellipse(surf, (0, 0, 0, 60), (x - 22, y - 4, 44, 10))
        ball(surf, (200, 150, 100), (bx, by), 14, steps=6)
        ball(surf, (210, 160, 110), (bx + 16, by - 12), 11, steps=6)
        pygame.draw.ellipse(surf, (140, 95, 60), (bx + 18, by - 26, 9, 14))
        pygame.draw.circle(surf, (20, 20, 20), (bx + 20, by - 13), 2)
        pygame.draw.circle(surf, (30, 20, 20), (bx + 27, by - 9), 2.5)
        tail = math.sin(ticks / 80) * 6
        pygame.draw.line(surf, (190, 140, 95), (bx - 12, by - 4), (bx - 22, by - 14 + tail), 4)
    elif k == "flashsale":
        r = pygame.Rect(x - 50, y - 70, 100, 50)
        pygame.draw.rect(surf, (90, 70, 50), (x - 3, y - 22, 6, 24))
        soft_shadow(surf, r, (4, 6), 70, 6, 2)
        grad(surf, r, (250, 80, 120), (200, 40, 80), 8)
        t1 = font(14).render("50% OFF", True, (255, 255, 255))
        t2 = font(10).render("PIERCINGS", True, (255, 230, 240))
        surf.blit(t1, t1.get_rect(center=(x, r.y + 18)))
        surf.blit(t2, t2.get_rect(center=(x, r.y + 36)))


# ---- waterfront, vehicles and the navy ------------------------------------------------
def _water(s):
    from .world import BAIT_SHACK, BEACH, CAR_LOT, PIER, WATER
    grad(s, BEACH.inflate(0, 30).move(0, -10), (230, 214, 170), (214, 196, 150))
    noise(s, BEACH, (225, 208, 162), 0.06, BEACH.w * BEACH.h // 30, random.Random(21), (0.6, 1.4))
    grad(s, WATER, (70, 150, 200), (30, 90, 150))
    rng = random.Random(22)
    for _ in range(260):                                   # little wave glints
        x, y = rng.randint(0, WATER.w), rng.randint(WATER.y + 8, WATER.bottom - 4)
        alpha_rect(s, (255, 255, 255, rng.randint(25, 60)), (x, y, rng.randint(10, 26), 2), 1)
    alpha_rect(s, (255, 255, 255, 90), (0, WATER.y, WATER.w, 4))
    # the fishing pier
    alpha_rect(s, (0, 0, 0, 60), PIER.move(8, 10), 4)
    for y in range(PIER.y, PIER.bottom, 14):
        grad(s, (PIER.x, y, PIER.w, 13), (170, 125, 85), (140, 100, 65))
    for y in range(PIER.y + 40, PIER.bottom, 70):
        for px in (PIER.x - 4, PIER.right - 4):
            ball(s, (110, 80, 55), (px + 4, y), 7, steps=4)
    t = font(13).render("BAYSIDE PIER", True, (255, 250, 235))
    s.blit(t, t.get_rect(center=(PIER.centerx, PIER.y + 14)))
    # bait shack
    b = BAIT_SHACK
    soft_shadow(s, b, (6, 8), 70, 6, 2)
    grad(s, b, (120, 170, 190), (85, 130, 150), 6)
    grad(s, (b.x - 6, b.y - 8, b.w + 12, 26), (230, 230, 225), (200, 200, 195), 6)
    for i in range(0, b.w + 12, 16):
        pygame.draw.rect(s, (220, 70, 70), (b.x - 6 + i, b.y - 8, 8, 26))
    grad(s, (b.x + 14, b.y + 34, b.w - 28, 30), (60, 50, 45), (40, 32, 30), 4)
    t = font(12).render("BAIT & TACKLE", True, (255, 255, 255))
    tr = t.get_rect(center=(b.centerx, b.y + 22))
    alpha_rect(s, (30, 30, 40, 200), tr.inflate(10, 4), 6)
    s.blit(t, tr)
    # car lot next to the dealership
    lot = CAR_LOT
    pygame.draw.rect(s, ASPHALT, lot, border_radius=6)
    for y in range(lot.y + 10, lot.bottom, 80):
        pygame.draw.line(s, (235, 235, 235), (lot.x + 8, y), (lot.right - 8, y), 3)
    for i, key in enumerate(("sedan", "pickup", "sports")):
        car_top(s, key, (lot.centerx, lot.y + 50 + i * 80), 0)
    for i in range(0, lot.w, 20):                          # bunting
        pygame.draw.polygon(s, [(230, 60, 60), (250, 210, 70), (70, 130, 220)][(i // 20) % 3],
                            [(lot.x + i, lot.y - 6), (lot.x + i + 16, lot.y - 6), (lot.x + i + 8, lot.y + 8)])


def _bus_stops(s):
    from .world import BUS_STOPS
    for x, y, name in BUS_STOPS:
        sh = pygame.Rect(x - 34, y - 30, 68, 18)
        alpha_rect(s, (0, 0, 0, 60), sh.move(4, 6), 4)
        grad(s, sh, (60, 150, 200), (40, 110, 160), 4)
        for dx in (-30, 26):
            pygame.draw.rect(s, (70, 70, 76), (x + dx, y - 14, 4, 14))
        pygame.draw.rect(s, (90, 90, 96), (x + 40, y - 46, 4, 46))
        ball(s, (240, 200, 60), (x + 42, y - 50), 9, steps=4)
        t = font(9).render("BUS", True, (40, 40, 40))
        s.blit(t, t.get_rect(center=(x + 42, y - 50)))


def _port(s, b):
    """Port Genitopia: the naval station, its docks and the fleet moored in the bay."""
    _building(s, Building(b.key, b.name, b.rect, b.wall, b.roof, b.door_side), plain=True)
    from .world import WATER
    r = b.rect
    for dx in (120, 440, 760):                             # concrete docks out into the bay
        dock = pygame.Rect(r.x + dx, r.bottom - 6, 60, WATER.h - 20)
        alpha_rect(s, (0, 0, 0, 60), dock.move(6, 8), 4)
        grad(s, dock, (175, 175, 170), (140, 140, 136), 4)
    ship_top(s, "carrier", (r.x + 300, WATER.y + 95))
    ship_top(s, "destroyer", (r.x + 620, WATER.y + 70))
    ship_top(s, "sub", (r.x + 900, WATER.y + 110))
    # anchor emblem over the door
    ax, ay = r.centerx + 150, r.y + 60
    pygame.draw.circle(s, (230, 195, 80), (ax, ay), 26)
    pygame.draw.circle(s, (40, 60, 110), (ax, ay), 22)
    pygame.draw.line(s, (240, 210, 100), (ax, ay - 14), (ax, ay + 14), 4)
    pygame.draw.arc(s, (240, 210, 100), (ax - 14, ay - 6, 28, 24), math.pi, math.tau, 4)
    pygame.draw.line(s, (240, 210, 100), (ax - 8, ay - 8), (ax + 8, ay - 8), 3)


def ship_top(s, kind, center):
    x, y = center
    if kind == "carrier":
        hull = [(x - 260, y - 40), (x + 220, y - 46), (x + 270, y), (x + 220, y + 46), (x - 260, y + 40)]
        alpha_ellipse(s, (0, 0, 0, 50), (x - 270, y - 30, 560, 100))
        pygame.draw.polygon(s, (120, 125, 132), hull)
        pygame.draw.polygon(s, (90, 94, 100), [(x - 240, y - 30), (x + 210, y - 34), (x + 240, y), (x + 210, y + 34),
                                                (x - 240, y + 30)])
        for i in range(-200, 200, 50):
            pygame.draw.rect(s, (235, 235, 230), (x + i, y - 2, 24, 4))
        pygame.draw.line(s, (240, 200, 70), (x - 220, y + 20), (x + 120, y - 26), 2)
        grad(s, (x + 40, y + 26, 70, 20), (150, 155, 160), (110, 115, 120), 4)   # island
        t = font(14).render("USS BIG JOHNSON", True, (240, 240, 235))
        s.blit(t, t.get_rect(center=(x - 60, y + 22)))
    elif kind == "destroyer":
        hull = [(x - 150, y - 20), (x + 120, y - 22), (x + 170, y), (x + 120, y + 22), (x - 150, y + 20)]
        alpha_ellipse(s, (0, 0, 0, 50), (x - 160, y - 14, 340, 50))
        pygame.draw.polygon(s, (130, 136, 145), hull)
        grad(s, (x - 40, y - 12, 80, 24), (165, 170, 178), (120, 126, 134), 4)
        for gx in (x + 80, x - 100):
            pygame.draw.circle(s, (100, 104, 112), (gx, y), 11)
            pygame.draw.line(s, (90, 94, 100), (gx, y), (gx + (30 if gx > x else -30), y), 4)
    else:  # submarine
        alpha_ellipse(s, (0, 0, 0, 50), (x - 140, y - 12, 290, 44))
        pygame.draw.ellipse(s, (40, 44, 52), (x - 140, y - 18, 280, 36))
        grad(s, (x - 10, y - 10, 46, 20), (60, 64, 74), (35, 38, 46), 8)
        alpha_ellipse(s, (255, 255, 255, 30), (x - 110, y - 14, 160, 8))


def car_top(s, key, center, angle=0):
    """A parked/driving car from above. angle 0 = pointing right, 90 = up."""
    from .transport import CARS
    if key in ("cruiser", "engine"):
        return _service_top(s, key, center, angle)
    col = CARS[key].color if key in CARS else key
    cache_key = ("cartop", key)
    spr = _cache.get(cache_key)
    if spr is None:
        long_ = {"sports": 96, "pickup": 104, "sedan": 92, "beater": 78}.get(key, 90)
        spr = pygame.Surface((long_ + 12, 56), pygame.SRCALPHA)
        body = pygame.Rect(6, 8, long_, 40)
        alpha_rect(spr, (0, 0, 0, 60), body.move(3, 5), 14)
        grad(spr, body, shade(col, 1.15), shade(col, 0.8), 14)
        if key == "pickup":
            grad(spr, (body.x + 6, body.y + 6, long_ * 0.38, 28), shade(col, 0.6), shade(col, 0.5), 4)
        roof = pygame.Rect(body.x + long_ * (0.42 if key == "pickup" else 0.3), body.y + 5, long_ * 0.38, 30)
        if key == "sports":
            grad(spr, (roof.x, roof.y, roof.w * 0.7, roof.h), (60, 40, 40), (40, 26, 26), 8)    # open top
        else:
            grad(spr, roof, (120, 170, 210), (70, 110, 150), 8)
            grad(spr, roof.inflate(-8, -6), shade(col, 1.05), shade(col, 0.9), 6)
        for wy in (body.y - 2, body.bottom - 5):
            for wx in (body.x + 12, body.right - 26):
                pygame.draw.rect(spr, (25, 25, 28), (wx, wy, 16, 7), border_radius=3)
        pygame.draw.circle(spr, (255, 245, 200), (body.right - 4, body.y + 8), 4)
        pygame.draw.circle(spr, (255, 245, 200), (body.right - 4, body.bottom - 8), 4)
        _cache[cache_key] = spr
    img = pygame.transform.rotate(spr, angle) if angle else spr
    s.blit(img, img.get_rect(center=center))


def _service_top(s, key, center, angle):
    """Police cruiser (black & white with a light bar) or fire engine (long, red, ladder on top), from above."""
    spr = _cache.get(("svc", key))
    if spr is None:
        long_, wide = (100, 42) if key == "cruiser" else (170, 54)
        spr = pygame.Surface((long_ + 12, wide + 16), pygame.SRCALPHA)
        body = pygame.Rect(6, 8, long_, wide)
        alpha_rect(spr, (0, 0, 0, 60), body.move(3, 5), 12)
        if key == "cruiser":
            grad(spr, body, (45, 45, 52), (20, 20, 24), 14)
            grad(spr, (body.x + 24, body.y, 46, wide), (245, 245, 245), (205, 205, 210))
            grad(spr, (body.x + 34, body.y + 7, 32, wide - 14), (120, 170, 210), (70, 110, 150), 6)
            pygame.draw.rect(spr, (240, 60, 60), (body.x + 46, body.y + 6, 8, wide // 2 - 6), border_radius=2)
            pygame.draw.rect(spr, (70, 120, 255), (body.x + 46, body.centery, 8, wide // 2 - 6), border_radius=2)
        else:
            grad(spr, body, (225, 55, 45), (160, 30, 25), 10)
            grad(spr, (body.right - 40, body.y + 4, 34, wide - 8), (240, 70, 60), (190, 40, 32), 8)
            pygame.draw.rect(spr, (150, 200, 230), (body.right - 18, body.y + 8, 10, wide - 16), border_radius=3)
            for y in (body.y + 14, body.bottom - 18):
                pygame.draw.line(spr, (215, 215, 220), (body.x + 10, y), (body.right - 50, y), 4)
            for x in range(body.x + 16, body.right - 50, 14):
                pygame.draw.line(spr, (215, 215, 220), (x, body.y + 14), (x, body.bottom - 18), 2)
        for wy in (body.y - 2, body.bottom - 5):
            for wx in (body.x + 12, body.right - 28):
                pygame.draw.rect(spr, (25, 25, 28), (wx, wy, 16, 7), border_radius=3)
        _cache[("svc", key)] = spr
    img = pygame.transform.rotate(spr, angle) if angle else spr
    s.blit(img, img.get_rect(center=center))


def bus_top(s, center, angle=0):
    spr = _cache.get("bustop")
    if spr is None:
        spr = pygame.Surface((190, 64), pygame.SRCALPHA)
        body = pygame.Rect(6, 8, 176, 48)
        alpha_rect(spr, (0, 0, 0, 60), body.move(3, 6), 10)
        grad(spr, body, (250, 210, 70), (220, 165, 40), 10)
        grad(spr, body.inflate(-16, -16), (240, 240, 235), (210, 210, 205), 6)
        for i in range(5):
            pygame.draw.rect(spr, (120, 120, 125), (body.x + 20 + i * 30, body.y + 14, 18, 20), border_radius=4)
        t = font(11).render("GENITOPIA TRANSIT", True, (60, 60, 60))
        spr.blit(t, t.get_rect(center=body.center))
        _cache["bustop"] = spr
    img = pygame.transform.rotate(spr, angle) if angle else spr
    s.blit(img, img.get_rect(center=center))


def car_side(s, key, center, scale=1.0, wheel_spin=0):
    """Side view of your car (or the bus, key="bus") for the ride cutscene."""
    from .transport import CARS
    x, y = center
    k = scale
    if key == "bus":
        body = pygame.Rect(x - 200 * k, y - 120 * k, 400 * k, 110 * k)
        alpha_ellipse(s, (0, 0, 0, 70), (x - 210 * k, y - 10 * k, 420 * k, 26 * k))
        grad(s, body, (252, 214, 80), (222, 165, 40), int(16 * k))
        for i in range(6):
            grad(s, (body.x + 30 * k + i * 58 * k, body.y + 16 * k, 44 * k, 40 * k), (170, 210, 235), (100, 140, 170),
                 int(6 * k))
        alpha_rect(s, (255, 255, 255, 50), (body.x + 10 * k, body.y + 6 * k, body.w - 20 * k, 6 * k), 3)
        pygame.draw.rect(s, (60, 60, 64), (body.x, body.bottom - 22 * k, body.w, 8 * k))
        t = font(int(18 * k)).render("GENITOPIA TRANSIT", True, (80, 60, 30))
        s.blit(t, t.get_rect(center=(x, body.bottom - 36 * k)))
        wheels = (x - 130 * k, x + 130 * k)
        wr = 26 * k
    else:
        col = CARS[key].color
        long_ = {"sports": 290, "pickup": 320, "sedan": 290, "beater": 240}[key]
        low = {"sports": 46, "pickup": 74, "sedan": 60, "beater": 62}[key]
        body = pygame.Rect(x - long_ / 2 * k, y - (low + 26) * k, long_ * k, low * k)
        alpha_ellipse(s, (0, 0, 0, 70), (body.x - 10 * k, y - 10 * k, body.w + 20 * k, 24 * k))
        cab_w = long_ * (0.36 if key != "pickup" else 0.3)
        cab_x = x - (cab_w * 0.6 if key != "pickup" else -10) * k
        cab_h = {"sports": 30, "pickup": 52, "sedan": 46, "beater": 50}[key]
        if key == "sports":
            pygame.draw.polygon(s, (150, 200, 230), [(cab_x, body.y), (cab_x + 26 * k, body.y - cab_h * k),
                                                     (cab_x + 34 * k, body.y)])
        else:
            pygame.draw.polygon(s, shade(col, 0.9), [(cab_x, body.y + 4), (cab_x + 18 * k, body.y - cab_h * k),
                                                     (cab_x + cab_w * k - 10 * k, body.y - cab_h * k),
                                                     (cab_x + cab_w * k + 16 * k, body.y + 4)])
            pygame.draw.polygon(s, (150, 200, 230), [(cab_x + 10 * k, body.y), (cab_x + 22 * k, body.y - (cab_h - 8) * k),
                                                     (cab_x + cab_w * k - 14 * k, body.y - (cab_h - 8) * k),
                                                     (cab_x + cab_w * k + 4 * k, body.y)])
        grad(s, body, shade(col, 1.15), shade(col, 0.75), int(20 * k))
        alpha_rect(s, (255, 255, 255, 60), (body.x + 16 * k, body.y + 6 * k, body.w - 32 * k, 5 * k), 3)
        pygame.draw.circle(s, (255, 245, 200), (body.right - 8 * k, body.y + 18 * k), 6 * k)
        if key == "beater":
            pygame.draw.circle(s, shade(col, 0.6), (body.x + 70 * k, body.y + 30 * k), 8 * k)   # rust spot
        wheels = (body.x + 50 * k, body.right - 50 * k)
        wr = 22 * k
    for wx in wheels:
        pygame.draw.circle(s, (28, 28, 30), (wx, y - wr * 0.6), wr)
        pygame.draw.circle(s, (170, 170, 176), (wx, y - wr * 0.6), wr * 0.5)
        a = wheel_spin
        pygame.draw.line(s, (110, 110, 116), (wx + math.cos(a) * wr * 0.45, y - wr * 0.6 + math.sin(a) * wr * 0.45),
                         (wx - math.cos(a) * wr * 0.45, y - wr * 0.6 - math.sin(a) * wr * 0.45), max(1, int(3 * k)))


def boat_side(s, kind, center, scale=1.0, enemy=False, facing=1):
    """Side-view boats for the naval battles: warship, gunboat, sub."""
    x, y = center
    k = scale
    hull = (150, 60, 60) if enemy else (120, 128, 140)
    deck = shade(hull, 1.2)
    d = facing
    if kind == "sub":
        body = pygame.Rect(x - 110 * k, y - 22 * k, 220 * k, 44 * k)
        pygame.draw.ellipse(s, (50, 40, 40) if enemy else (45, 52, 62), body)
        pygame.draw.rect(s, (60, 50, 50) if enemy else (55, 62, 74), (x - 18 * k, y - 46 * k, 40 * k, 30 * k),
                         border_radius=int(6 * k))
        pygame.draw.polygon(s, (40, 40, 44), [(x - d * 110 * k, y), (x - d * 132 * k, y - 18 * k),
                                              (x - d * 132 * k, y + 18 * k)])
        alpha_ellipse(s, (255, 255, 255, 40), (body.x + 20 * k, body.y + 6 * k, body.w * 0.6, 8 * k))
        return
    if kind == "gunboat":
        pts = [(x - 70 * k, y - 14 * k), (x + 70 * k, y - 14 * k), (x + d * 92 * k, y - 22 * k), (x + 50 * k, y + 10 * k),
               (x - 60 * k, y + 10 * k)]
        pygame.draw.polygon(s, hull, pts)
        grad(s, (x - 30 * k, y - 40 * k, 50 * k, 28 * k), deck, shade(hull, 0.9), int(5 * k))
        pygame.draw.line(s, (60, 60, 64), (x + d * 30 * k, y - 22 * k), (x + d * 62 * k, y - 30 * k), max(2, int(5 * k)))
        return
    # warship (destroyer)
    pts = [(x - 190 * k, y - 26 * k), (x + 190 * k, y - 26 * k), (x + d * 230 * k, y - 40 * k), (x + 150 * k, y + 18 * k),
           (x - 170 * k, y + 18 * k)]
    pts = [(x + (px - x) * d, py) for px, py in pts] if d < 0 else pts
    pygame.draw.polygon(s, hull, pts)
    alpha_rect(s, (0, 0, 0, 50), (x - 170 * k, y + 2 * k, 330 * k, 14 * k))
    grad(s, (x - 70 * k, y - 76 * k, 120 * k, 50 * k), deck, shade(hull, 0.9), int(6 * k))
    grad(s, (x - 30 * k, y - 110 * k, 50 * k, 36 * k), deck, shade(hull, 0.9), int(5 * k))
    pygame.draw.line(s, (80, 80, 86), (x, y - 110 * k), (x, y - 150 * k), max(2, int(4 * k)))
    for gx in (x + d * 120 * k, x - d * 120 * k):
        pygame.draw.circle(s, shade(hull, 0.85), (gx, y - 30 * k), 16 * k)


def _deck_floor(s, w, h, rng):
    s.fill((150, 112, 75))
    for y in range(0, h, 18):
        off = rng.randint(0, 200)
        for x in range(-off, w, 240):
            c = shade((165, 122, 82), rng.uniform(0.9, 1.08))
            grad(s, (x, y, 238, 17), shade(c, 1.05), shade(c, 0.92))
            pygame.draw.circle(s, (100, 80, 60), (x + 6, y + 9), 2)


def _neighborhood(s, room, rng):
    """The Bushes: lush lawns, a tree-lined street, driveways up to every house."""
    from .bushes import LOTS, ROAD_Y, door_pos
    w, h = room.size
    s.fill((100, 160, 85))
    for _ in range(4000):
        x, y = rng.randint(0, w), rng.randint(0, h)
        pygame.draw.line(s, shade((100, 160, 85), rng.uniform(0.85, 1.15)), (x, y), (x, y - rng.randint(3, 6)), 2)
    y0, y1 = ROAD_Y
    pygame.draw.rect(s, (190, 186, 178), (0, y0 - 26, w, 26))
    pygame.draw.rect(s, (190, 186, 178), (0, y1, w, 26))
    pygame.draw.rect(s, (72, 72, 80), (0, y0, w, y1 - y0))
    for x in range(0, w, 90):
        pygame.draw.rect(s, (235, 235, 235), (x, (y0 + y1) // 2 - 3, 46, 6), border_radius=3)
    for lot in LOTS:
        x, y = door_pos(lot)
        top, bottom = (lot.rect[1] + lot.rect[3], y0 - 26) if lot.door == "bottom" else (y1 + 26, lot.rect[1])
        pygame.draw.rect(s, (200, 196, 188), (x - 40, min(top, bottom), 80, abs(bottom - top)))
    for x in range(60, w, 240):                                  # street trees
        for ty in (y0 - 60, y1 + 70):
            if not any(pygame.Rect(l.rect).inflate(40, 40).collidepoint(x, ty) for l in LOTS):
                _tree(s, x, ty, random.Random(x + ty))
    for hx in range(0, w, 34):                                   # the namesake hedges along the edges
        for hy in (18, h - 18):
            ball(s, (60 + rng.randint(-8, 8), 120 + rng.randint(-10, 10), 58), (hx, hy), 22, steps=6)
    sign = pygame.Rect(20, y0 - 120, 200, 64)
    soft_shadow(s, sign, (4, 6), 70, 8, 2)
    grad(s, sign, (70, 120, 65), (45, 85, 45), 10)
    t = font(24).render("THE BUSHES", True, (250, 245, 220))
    s.blit(t, t.get_rect(center=sign.center))
    for x, text in ((10, "<  TO GENITOPIA"), (w - 200, "TO GENITOPIA  >")):      # exit signs at both ends
        r = pygame.Rect(x, y1 + 30, 190, 40)
        soft_shadow(s, r, (4, 6), 70, 8, 2)
        grad(s, r, (60, 110, 190), (40, 80, 150), 8)
        tt = font(17).render(text, True, (255, 255, 255))
        s.blit(tt, tt.get_rect(center=r.center))
    from .bushes import BUS_STOP
    bx, by = BUS_STOP                                           # bus shelter
    sh = pygame.Rect(bx - 40, by - 30, 80, 20)
    alpha_rect(s, (0, 0, 0, 60), sh.move(4, 6), 4)
    grad(s, sh, (60, 150, 200), (40, 110, 160), 4)
    pygame.draw.rect(s, (90, 90, 96), (bx + 46, by - 48, 4, 48))
    ball(s, (240, 200, 60), (bx + 48, by - 52), 10, steps=4)
    tb = font(9).render("BUS", True, (40, 40, 40))
    s.blit(tb, tb.get_rect(center=(bx + 48, by - 52)))


def paint_extra(s, kind, r, rng) -> bool:
    """Furniture for the grocery, car dealership and naval station. True if handled."""
    if kind.startswith("house:"):
        from .bushes import LOT_BY_KEY
        lot = LOT_BY_KEY[kind[6:]]
        _building(s, Building(lot.key, lot.name, r, lot.wall, lot.roof, lot.door))
        return True
    if kind == "toybox":
        grad(s, r, (220, 120, 80), (170, 85, 55), 10)
        for i, c in enumerate(((240, 80, 80), (80, 150, 240), (250, 210, 70), (120, 200, 110))):
            ball(s, c, (r.x + 25 + i * 36, r.y + 10), 14, steps=5)
        return True
    if kind == "checkout":
        grad(s, r, (90, 150, 80), (60, 110, 55), 6)
        grad(s, (r.x + 10, r.y + 6, r.w * 0.55, 18), (60, 60, 64), (40, 40, 44), 4)          # conveyor
        grad(s, (r.right - 70, r.y - 20, 50, 34), (60, 64, 70), (35, 38, 44), 4)            # register
        grad(s, (r.right - 64, r.y - 16, 38, 14), (110, 200, 140), (70, 150, 100), 2)
    elif kind in ("produce", "grocery_shelf"):
        grad(s, r, (175, 140, 100), (130, 100, 70), 4)
        cols = ([(230, 70, 60), (250, 200, 60), (100, 180, 80), (240, 140, 50), (150, 90, 170)] if kind == "produce"
                else [(220, 60, 60), (60, 120, 210), (240, 220, 90), (250, 250, 245), (90, 170, 110)])
        for y in range(r.y + 8, r.bottom - 8, 22):
            for x in range(r.x + 6, r.right - 6, 14):
                c = rng.choice(cols)
                if kind == "produce":
                    ball(s, c, (x + 6, y + 8), 6, steps=3)
                else:
                    grad(s, (x, y, 11, 18), shade(c, 1.1), shade(c, 0.8), 2)
    elif kind == "freezer":
        grad(s, r, (210, 230, 245), (160, 190, 215), 6)
        for x in range(r.x + 8, r.right - 8, 40):
            grad(s, (x, r.y + 8, 34, r.h - 16), (170, 210, 240), (120, 170, 210), 3)
        t = font(12).render("FROZEN", True, (40, 80, 120))
        s.blit(t, t.get_rect(center=r.center))
    elif kind == "fishcounter":
        grad(s, r, (220, 235, 240), (180, 200, 210), 6)
        grad(s, (r.x + 8, r.y + 8, r.w - 16, r.h - 16), (240, 248, 250), (210, 225, 232), 4)
        from .food import FISH
        for i, f in enumerate(list(FISH.values())[:5]):
            fx_, fy_ = r.x + 30 + i * 45, r.centery
            pygame.draw.ellipse(s, f.color, (fx_ - 16, fy_ - 7, 32, 14))
            pygame.draw.polygon(s, shade(f.color, 0.8), [(fx_ + 14, fy_), (fx_ + 24, fy_ - 8), (fx_ + 24, fy_ + 8)])
        t = font(11).render("FRESH FISH · WE BUY YOUR CATCH", True, (40, 70, 90))
        s.blit(t, t.get_rect(center=(r.centerx, r.bottom + 10)))
    elif kind.startswith("showcar_"):
        key = kind[8:]
        alpha_ellipse(s, (255, 255, 255, 60), r.inflate(20, 10))
        car_side(s, key, (r.centerx, r.bottom - 6), 0.85)
        from .transport import CARS
        t = font(13).render(f"${CARS[key].price:,}", True, (40, 40, 50))
        tr = t.get_rect(center=(r.centerx, r.y + 6))
        alpha_rect(s, (255, 255, 255, 200), tr.inflate(14, 6), 6)
        s.blit(t, tr)
    elif kind == "carbanner":
        grad(s, r, (210, 40, 50), (160, 25, 35), 8)
        t = font(16).render("10% DOWN! DRIVE TODAY!", True, (255, 255, 255))
        s.blit(t, t.get_rect(center=r.center))
    elif kind == "navydesk":
        grad(s, r, (50, 64, 110), (32, 42, 80), 6)
        grad(s, (r.x, r.y, r.w, 16), (70, 86, 135), (50, 64, 110), 6)
        t = font(12).render("JOIN THE GENITOPIA NAVY", True, (240, 225, 160))
        s.blit(t, t.get_rect(center=(r.centerx, r.centery + 8)))
    elif kind == "helm":
        cx, cy = r.centerx, r.centery
        grad(s, (r.x + 30, cy + 10, r.w - 60, r.h // 2), (140, 100, 65), (100, 70, 45), 6)
        pygame.draw.circle(s, (150, 105, 65), (cx, cy - 6), 40, 9)
        for a in range(8):
            ang = a * math.pi / 4
            pygame.draw.line(s, (130, 90, 55), (cx, cy - 6), (cx + math.cos(ang) * 54, cy - 6 + math.sin(ang) * 54), 6)
            ball(s, (170, 120, 75), (cx + math.cos(ang) * 56, cy - 6 + math.sin(ang) * 56), 6, steps=3)
        ball(s, (200, 160, 80), (cx, cy - 6), 10, steps=4)
    elif kind == "periscope":
        grad(s, (r.centerx - 14, r.y + 20, 28, r.h - 20), (90, 96, 104), (60, 64, 72), 6)
        grad(s, (r.x + 10, r.y, r.w - 20, 34), (110, 116, 126), (70, 74, 82), 8)
        pygame.draw.circle(s, (70, 150, 200), (r.right - 22, r.y + 17), 9)
        for side in (-1, 1):
            grad(s, (r.centerx + side * 30 - 12, r.y + 60, 24, 12), (60, 60, 66), (40, 40, 44), 4)
    elif kind == "navyjet":
        grad(s, r, (95, 100, 108), (70, 74, 80), 8)                 # a slice of carrier deck
        pygame.draw.line(s, (240, 210, 80), (r.x + 10, r.bottom - 20), (r.right - 10, r.y + 20), 3)
        jet_top(s, r.inflate(-40, -40), "navy")
        t = font(13).render("GENITOPIA NAVY", True, (240, 240, 240))
        s.blit(t, t.get_rect(center=(r.centerx, r.bottom - 14)))
    elif kind == "anchor":
        cx, cy = r.centerx, r.centery
        alpha_ellipse(s, (0, 0, 0, 50), (r.x, r.bottom - 14, r.w, 16))
        pygame.draw.line(s, (70, 74, 82), (cx, r.y + 10), (cx, r.bottom - 14), 9)
        pygame.draw.arc(s, (70, 74, 82), (r.x + 6, r.centery - 10, r.w - 12, r.h // 2 + 6), math.pi, math.tau, 9)
        pygame.draw.line(s, (70, 74, 82), (cx - 24, r.y + 24), (cx + 24, r.y + 24), 7)
        pygame.draw.circle(s, (70, 74, 82), (cx, r.y + 8), 9, 4)
    elif kind in ("policedesk", "firedesk"):
        base = (50, 70, 120) if kind == "policedesk" else (170, 50, 45)
        grad(s, r, shade(base, 1.1), shade(base, 0.75), 6)
        grad(s, (r.x, r.y, r.w, 16), shade(base, 1.3), shade(base, 1.0), 6)
        label = "GENITOPIA PD · FRONT DESK" if kind == "policedesk" else "STATION 1 · GENITOPIA FIRE"
        t = font(12).render(label, True, (245, 235, 200))
        s.blit(t, t.get_rect(center=(r.centerx, r.centery + 8)))
        badge = (r.right - 30, r.y + 36)
        pygame.draw.circle(s, (235, 195, 80), badge, 12)
        pygame.draw.circle(s, base, badge, 6)
    elif kind == "cell":
        grad(s, r, (120, 120, 126), (90, 90, 96), 4)
        grad(s, r.inflate(-16, -16), (70, 70, 76), (50, 50, 56), 4)
        grad(s, (r.x + 30, r.bottom - 70, 90, 40), (150, 140, 120), (120, 110, 92), 4)          # bunk
        for x in range(r.x + 8, r.right - 4, 18):
            pygame.draw.rect(s, (170, 172, 180), (x, r.y, 6, r.h), border_radius=3)
    elif kind == "trainingmat":
        fire = r.w > 270                                     # the fire station's mat is the wider one
        grad(s, r, (170, 60, 50) if fire else (60, 110, 170), (130, 40, 35) if fire else (40, 80, 130), 10)
        pygame.draw.rect(s, (240, 240, 240), r.inflate(-20, -20), 3, border_radius=8)
        t = font(14).render("ACADEMY", True, (255, 255, 255))
        s.blit(t, t.get_rect(center=r.center))
    elif kind == "wantedboard":
        grad(s, r, (200, 170, 120), (170, 140, 95), 4)
        for i in range(4):
            card = pygame.Rect(r.x + 8 + i * 48, r.y + 8, 40, r.h - 16)
            grad(s, card, (250, 245, 230), (225, 218, 200), 2)
            pygame.draw.circle(s, (120, 90, 70), (card.centerx, card.y + 16), 9)
            t = font(8).render("WANTED", True, (180, 40, 40))
            s.blit(t, t.get_rect(center=(card.centerx, card.bottom - 9)))
    elif kind == "firetruck":
        alpha_ellipse(s, (0, 0, 0, 60), (r.x, r.bottom - 26, r.w, 36))
        body = pygame.Rect(r.x, r.y + 60, r.w - 120, r.h - 100)
        grad(s, body, (225, 55, 45), (160, 30, 25), 10)
        grad(s, (r.right - 130, r.y + 80, 130, r.h - 120), (230, 60, 50), (165, 32, 28), 14)      # cab
        grad(s, (r.right - 110, r.y + 92, 80, 40), (170, 210, 235), (100, 140, 170), 6)
        for x in range(body.x + 20, body.right - 20, 60):                                       # compartments
            grad(s, (x, body.y + 40, 48, body.h - 70), (200, 205, 212), (150, 155, 165), 4)
        pygame.draw.rect(s, (235, 235, 235), (body.x, body.y + 20, body.w + 120, 8))
        for i in range(10):                                                                     # ladder on top
            pygame.draw.line(s, (200, 200, 205), (r.x + 20 + i * 44, r.y + 40), (r.x + 20 + i * 44, r.y + 58), 4)
        pygame.draw.line(s, (200, 200, 205), (r.x + 20, r.y + 40), (r.right - 160, r.y + 40), 4)
        pygame.draw.line(s, (200, 200, 205), (r.x + 20, r.y + 58), (r.right - 160, r.y + 58), 4)
        for wx in (r.x + 90, r.x + 260, r.right - 80):
            pygame.draw.circle(s, (30, 30, 32), (wx, r.bottom - 18), 26)
            pygame.draw.circle(s, (170, 170, 176), (wx, r.bottom - 18), 11)
        for i, c in enumerate(((255, 60, 60), (70, 120, 255))):
            pygame.draw.rect(s, c, (r.right - 110 + i * 40, r.y + 66, 30, 12), border_radius=4)
        t = font(16).render("GENITOPIA FIRE DEPT", True, (255, 230, 120))
        s.blit(t, t.get_rect(center=(body.centerx, body.y + 30)))
    elif kind == "firepole":
        pygame.draw.circle(s, (60, 60, 66), r.center, r.w // 2)
        pygame.draw.circle(s, (220, 200, 120), r.center, 8)
    elif kind == "lockers":
        for i in range(r.w // 30):
            lk = pygame.Rect(r.x + i * 30, r.y, 28, r.h)
            grad(s, lk, (150, 160, 175), (110, 118, 130), 3)
            for y in (lk.y + 10, lk.y + 18):
                pygame.draw.line(s, (90, 96, 106), (lk.x + 6, y), (lk.right - 6, y), 2)
    elif kind == "hydrant":
        alpha_ellipse(s, (0, 0, 0, 60), (r.x, r.bottom - 10, r.w, 14))
        grad(s, (r.centerx - 14, r.y + 14, 28, r.h - 20), (240, 70, 50), (180, 40, 30), 8)
        ball(s, (230, 60, 45), (r.centerx, r.y + 14), 14, steps=5)
        for side in (-1, 1):
            grad(s, (r.centerx + side * 18 - 6, r.y + 30, 12, 12), (220, 55, 40), (170, 35, 25), 4)
    elif kind == "tattoochair":
        paint_furniture(s, "piercechair", r, rng)
        grad(s, (r.right - 6, r.y + 10, 30, 22), (60, 60, 66), (35, 35, 40), 4)               # ink machine tray
        for i, c in enumerate(((220, 40, 60), (40, 46, 70), (60, 120, 200))):
            pygame.draw.circle(s, c, (r.right + 2 + i * 8, r.y + 21), 3)
    elif kind == "flashsheet":
        grad(s, r, (245, 240, 225), (220, 212, 195), 4)
        from .art import Pen, _tattoo                                                          # sample designs
        designs = ("Heart", "Rose", "Anchor", "Skull", "Butterfly", "Star")
        for i, d in enumerate(designs):
            pen = Pen(s, 1)
            pen.ox, pen.oy = r.x + 20 + i * (r.w - 30) / len(designs), r.centery
            _tattoo(pen, d, 0, 0, (245, 240, 225))
    elif kind == "barberchair":
        alpha_ellipse(s, (0, 0, 0, 60), (r.x, r.bottom - 16, r.w, 20))
        pygame.draw.rect(s, (190, 190, 196), (r.centerx - 8, r.y + 60, 16, r.h - 60))
        grad(s, (r.x + 10, r.y + 30, r.w - 20, 50), (200, 50, 60), (150, 30, 40), 12)
        grad(s, (r.x + 16, r.y, r.w - 32, 40), (210, 60, 70), (160, 36, 46), 12)
        grad(s, (r.x, r.y + 40, 14, 34), (220, 220, 226), (170, 170, 176), 5)
        grad(s, (r.right - 14, r.y + 40, 14, 34), (220, 220, 226), (170, 170, 176), 5)
    elif kind == "stylechart":
        grad(s, r, (250, 245, 248), (225, 215, 222), 6)
        t = font(11).render("TODAY'S STYLES", True, (180, 40, 70))
        s.blit(t, t.get_rect(center=(r.centerx, r.y + 10)))
        for i, (shape, col) in enumerate((("tri", (90, 60, 40)), ("strip", (90, 60, 40)), ("heart", (220, 80, 140)),
                                         ("bolt", (240, 190, 50)))):
            cx, cy = r.x + 22 + i * 38, r.y + 42
            if shape == "tri":
                pygame.draw.polygon(s, col, [(cx - 12, cy - 10), (cx + 12, cy - 10), (cx, cy + 12)])
            elif shape == "strip":
                pygame.draw.rect(s, col, (cx - 4, cy - 12, 8, 24), border_radius=3)
            elif shape == "heart":
                pygame.draw.circle(s, col, (cx - 5, cy - 4), 7)
                pygame.draw.circle(s, col, (cx + 5, cy - 4), 7)
                pygame.draw.polygon(s, col, [(cx - 12, cy - 1), (cx + 12, cy - 1), (cx, cy + 12)])
            else:
                pygame.draw.polygon(s, col, [(cx + 3, cy - 13), (cx - 7, cy + 1), (cx, cy + 1), (cx - 3, cy + 13),
                                             (cx + 7, cy - 2), (cx, cy - 2)])
    elif kind == "barberpole":
        grad(s, r, (250, 250, 250), (215, 215, 220), 10)
        for y in range(r.y, r.bottom, 10):
            pygame.draw.line(s, (220, 50, 60), (r.x + 4, y), (r.right - 4, y + 8), 4)
            pygame.draw.line(s, (50, 80, 180), (r.x + 4, y + 5), (r.right - 4, y + 13), 2)
    elif kind == "lifering":
        pygame.draw.circle(s, (240, 240, 240), r.center, r.w // 2)
        for a in range(4):
            pygame.draw.arc(s, (220, 60, 60), r, a * math.pi / 2, a * math.pi / 2 + math.pi / 4, 14)
        pygame.draw.circle(s, (90, 100, 120), r.center, r.w // 2 - 15)
    else:
        return False
    return True


# ---- realistic jets ---------------------------------------------------------------------
JET_LIVERY = {  # body, dark, tail flash
    "airforce": ((150, 158, 170), (110, 118, 130), (60, 110, 200)),
    "navy": ((128, 140, 158), (92, 104, 122), (230, 190, 70)),
    "enemy": ((150, 82, 80), (100, 52, 52), (30, 30, 34)),
}


def _shaded_poly(surf, pts, top, bottom, light=None):
    """Fill a polygon with a vertical gradient (no outline)."""
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    box = pygame.Rect(int(min(xs)), int(min(ys)), int(max(xs) - min(xs)) + 2, int(max(ys) - min(ys)) + 2)
    if box.w < 2 or box.h < 2:
        return
    mask = pygame.Surface(box.size, pygame.SRCALPHA)
    pygame.draw.polygon(mask, (255, 255, 255, 255), [(x - box.x, y - box.y) for x, y in pts])
    g = grad_surface(box.size, top, bottom)            # already SRCALPHA and opaque
    g.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    surf.blit(g, box.topleft)


def _jet_sprite(livery):
    """A modern twin-tail fighter seen from the side, nose pointing right, painted at 2x then cached."""
    key = ("jetsprite", livery)
    if key in _cache:
        return _cache[key]
    body, dark, flash = JET_LIVERY[livery]
    k = 2
    W_, H_ = 260 * k, 110 * k
    s = pygame.Surface((W_, H_), pygame.SRCALPHA)
    P = lambda pts: [(x * k, y * k) for x, y in pts]  # noqa: E731
    # far wing and far tail (in shadow, behind the fuselage)
    _shaded_poly(s, P([(84, 50), (150, 47), (168, 50), (110, 34), (96, 34)]), shade(dark, 0.9), shade(dark, 0.75))
    _shaded_poly(s, P([(30, 46), (46, 12), (62, 12), (76, 44)]), shade(dark, 0.95), shade(dark, 0.8))
    # horizontal stabilizer (far)
    _shaded_poly(s, P([(16, 54), (44, 52), (56, 56), (22, 58)]), shade(dark, 0.9), dark)
    # fuselage
    fus = [(14, 48), (40, 44), (90, 41), (150, 39), (182, 36), (204, 40), (226, 47), (250, 53), (226, 58),
           (196, 61), (150, 64), (90, 66), (40, 64), (14, 60)]
    _shaded_poly(s, P(fus), shade(body, 1.18), shade(body, 0.72))
    # nose radome, slightly darker
    _shaded_poly(s, P([(226, 47), (250, 53), (226, 58), (220, 53)]), shade(dark, 1.1), shade(dark, 0.8))
    # intake under the cockpit
    _shaded_poly(s, P([(132, 58), (168, 56), (172, 64), (136, 66)]), (60, 64, 72), (30, 32, 38))
    # near wing: swept delta below the fuselage (3/4 view)
    _shaded_poly(s, P([(72, 60), (150, 58), (164, 61), (108, 88), (86, 88)]), shade(body, 1.05), shade(body, 0.7))
    alpha_rect(s, (255, 255, 255, 40), (90 * k, 61 * k, 60 * k, 2 * k))
    # missile under the wing
    grad(s, (96 * k, 80 * k, 44 * k, 5 * k), (245, 245, 245), (190, 190, 195), 3 * k)
    pygame.draw.polygon(s, (220, 60, 60), P([(140, 80), (148, 82.5), (140, 85)]))
    # near tail fin with a colour flash and a roundel
    _shaded_poly(s, P([(18, 48), (34, 6), (52, 6), (66, 44)]), shade(body, 1.1), shade(body, 0.8))
    _shaded_poly(s, P([(30, 16), (34, 6), (52, 6), (48, 16)]), shade(flash, 1.15), shade(flash, 0.85))
    if livery == "enemy":
        pygame.draw.circle(s, (30, 30, 34), (44 * k, 30 * k), 6 * k)
        pygame.draw.circle(s, (210, 60, 60), (44 * k, 30 * k), 3 * k)
    else:
        pygame.draw.circle(s, (40, 70, 150), (44 * k, 30 * k), 6 * k)
        pygame.draw.circle(s, (245, 245, 245), (44 * k, 30 * k), 3.5 * k)
        pygame.draw.circle(s, (210, 50, 60), (44 * k, 30 * k), 1.6 * k)
    # near horizontal stabilizer
    _shaded_poly(s, P([(8, 58), (40, 55), (54, 60), (14, 64)]), shade(body, 1.0), shade(body, 0.72))
    # engine nozzle
    _shaded_poly(s, P([(4, 49), (16, 47), (16, 61), (4, 59)]), (90, 86, 82), (45, 42, 40))
    # bubble canopy with a glint
    _shaded_poly(s, P([(176, 38), (186, 28), (204, 28), (216, 40), (196, 41)]), (120, 175, 215), (40, 70, 110))
    pygame.draw.polygon(s, (230, 245, 255), P([(188, 31), (198, 30), (192, 36)]))
    # panel lines and highlight (soft, no outlines)
    for x in (70, 120, 170):
        alpha_rect(s, (0, 0, 0, 28), (x * k, 43 * k, 1 * k, 20 * k))
    alpha_rect(s, (255, 255, 255, 55), (40 * k, 43 * k, 160 * k, 2 * k), k)
    if livery == "navy":
        t = font(9 * k).render("NAVY", True, (40, 50, 80))
        s.blit(t, (96 * k, 47 * k))
    s = pygame.transform.smoothscale(s, (260, 110))
    _cache[key] = s
    return s


def jet_side(surf, center, scale=1.0, livery="airforce", facing=1, pitch=0.0, ticks=0, burner=True):
    """Draw a jet centred at `center`. pitch in degrees (+ = nose up)."""
    key = ("jet", livery, round(scale, 2), facing)
    spr = _cache.get(key)
    if spr is None:
        base = _jet_sprite(livery)
        spr = pygame.transform.smoothscale(base, (int(260 * scale), int(110 * scale)))
        if facing < 0:
            spr = pygame.transform.flip(spr, True, False)
        _cache[key] = spr
    img = spr
    if abs(pitch) > 1:
        img = pygame.transform.rotate(spr, pitch * facing)
    r = img.get_rect(center=center)
    if burner:                                            # afterburner flicker behind the nozzle
        fl = 0.8 + 0.2 * math.sin(ticks / 30)
        ang = math.radians(pitch * facing)
        nx = center[0] - facing * math.cos(ang) * 126 * scale
        ny = center[1] + math.sin(ang) * 126 * scale * facing + 0 * scale
        L = 46 * scale * fl
        for i, col in enumerate(((255, 150, 50), (255, 210, 90), (255, 250, 210))):
            w = (10 - i * 3) * scale
            alpha_ellipse(surf, (*col, 150 + i * 40), (nx - (L if facing > 0 else 0) * (1 - i * 0.25),
                                                      ny - w / 2, L * (1 - i * 0.25), w))
    surf.blit(img, r)


def bomber_side(surf, center, scale=1.0, ticks=0):
    """The Raiders' big four-engine jet bomber, flying left."""
    key = ("bomber", round(scale, 2))
    spr = _cache.get(key)
    if spr is None:
        k = 2
        s = pygame.Surface((300 * k, 120 * k), pygame.SRCALPHA)
        P = lambda pts: [((300 - x) * k, y * k) for x, y in pts]  # noqa: E731  (mirrored: nose left)
        body, dark = (140, 120, 115), (95, 78, 74)
        _shaded_poly(s, P([(120, 52), (190, 50), (214, 40), (224, 42), (200, 56)]), shade(dark, 0.95), dark)
        _shaded_poly(s, P([(10, 52), (40, 46), (240, 44), (284, 54), (240, 66), (40, 68), (10, 62)]),
                     shade(body, 1.15), shade(body, 0.72))
        _shaded_poly(s, P([(270, 50), (284, 54), (270, 60)]), (60, 70, 90), (30, 36, 50))
        _shaded_poly(s, P([(100, 62), (200, 60), (150, 104), (126, 104)]), shade(body, 1.0), shade(body, 0.68))
        for ex, ey in ((128, 68), (146, 82)):
            grad(s, ((300 - ex - 34) * k, ey * k, 34 * k, 10 * k), (90, 86, 82), (50, 48, 46), 4 * k)
        _shaded_poly(s, P([(12, 50), (24, 12), (44, 12), (60, 46)]), shade(body, 1.05), shade(body, 0.75))
        pygame.draw.circle(s, (30, 30, 34), ((300 - 34) * k, 30 * k), 7 * k)
        pygame.draw.circle(s, (210, 60, 60), ((300 - 34) * k, 30 * k), 3.5 * k)
        alpha_rect(s, (255, 255, 255, 50), (60 * k, 47 * k, 200 * k, 2 * k), k)
        spr = pygame.transform.smoothscale(s, (int(300 * scale), int(120 * scale)))
        _cache[key] = spr
    surf.blit(spr, spr.get_rect(center=center))


def jet_top(s, r, livery="airforce"):
    """A parked fighter seen from above (Fort Genitopia, the carrier deck)."""
    body, dark, flash = JET_LIVERY[livery]
    cx, cy = r.centerx, r.centery
    L = min(r.w / 2, 210)
    sc = L / 200
    P = lambda pts: [(cx + x * sc, cy + y * sc) for x, y in pts]  # noqa: E731
    alpha_ellipse(s, (0, 0, 0, 60), (cx - 180 * sc, cy - 20 * sc + 30, 380 * sc, 90 * sc))
    for side in (-1, 1):
        _shaded_poly(s, P([(-30, 14 * side), (40, 18 * side), (-10, 120 * side), (-50, 120 * side), (-70, 18 * side)]) if
                     side > 0 else P([(-70, -18), (-50, -120), (-10, -120), (40, -18), (-30, -14)]),
                     shade(body, 1.05), shade(body, 0.78))
        _shaded_poly(s, P([(-190, 10 * side), (-150, 10 * side), (-130, 60 * side), (-170, 62 * side)]) if side > 0 else
                     P([(-170, -62), (-130, -60), (-150, -10), (-190, -10)]), shade(body, 1.0), shade(body, 0.75))
        _shaded_poly(s, P([(-160, 16 * side), (-110, 16 * side), (-120, 24 * side), (-165, 24 * side)]) if side > 0 else
                     P([(-165, -24), (-120, -24), (-110, -16), (-160, -16)]), shade(flash, 1.1), shade(flash, 0.8))
    _shaded_poly(s, P([(-200, -14), (60, -20), (150, -12), (205, 0), (150, 12), (60, 20), (-200, 14)]),
                 shade(body, 1.2), shade(body, 0.8))
    _shaded_poly(s, P([(170, -6), (205, 0), (170, 6)]), shade(dark, 1.1), dark)
    pygame.draw.ellipse(s, (60, 110, 160), (cx + 90 * sc, cy - 9 * sc, 60 * sc, 18 * sc))
    pygame.draw.ellipse(s, (200, 230, 250), (cx + 110 * sc, cy - 6 * sc, 18 * sc, 6 * sc))
    for side in (-1, 1):
        pygame.draw.circle(s, (40, 70, 150), (cx - 20 * sc, cy + 70 * side * sc), 9 * sc)
        pygame.draw.circle(s, (245, 245, 245), (cx - 20 * sc, cy + 70 * side * sc), 5 * sc)
    for side in (-1, 1):
        pygame.draw.circle(s, (70, 66, 62), (cx - 202 * sc, cy + 7 * side * sc), 7 * sc)


# ---- your house's exterior upgrades ------------------------------------------------------
EXT_REGION = pygame.Rect(0, 60, 720, 680)


def home_exterior(owned: tuple):
    """(ground layer, house layer) surfaces covering EXT_REGION for the exterior upgrades you own."""
    key = ("homeext", owned)
    if key in _cache:
        return _cache[key]
    from .upgrades import FENCE, GARAGE, POOL, SWING
    from .world import BUILDING_BY_KEY
    ox, oy = EXT_REGION.topleft
    ground = pygame.Surface(EXT_REGION.size, pygame.SRCALPHA)
    house = pygame.Surface(EXT_REGION.size, pygame.SRCALPHA)
    R = lambda r: pygame.Rect(r).move(-ox, -oy)  # noqa: E731
    home = BUILDING_BY_KEY["home"]
    if "pool" in owned:
        p = R(POOL)
        alpha_rect(ground, (0, 0, 0, 50), p.inflate(22, 22).move(4, 6), 26)
        grad(ground, p.inflate(20, 20), (235, 232, 222), (205, 200, 190), 26)
        grad(ground, p, (110, 200, 235), (40, 130, 200), 20)
        for i in range(1, 4):
            alpha_rect(ground, (255, 255, 255, 60), (p.x + 14, p.y + i * p.h // 4, p.w - 28, 3), 2)
        rng = random.Random(5)
        for _ in range(16):
            alpha_rect(ground, (255, 255, 255, 70), (rng.randint(p.x + 8, p.right - 30), rng.randint(p.y + 8, p.bottom - 10),
                                                     rng.randint(10, 24), 2), 1)
        for dx in (0, 14):
            pygame.draw.rect(ground, (200, 200, 205), (p.right - 30 + dx, p.y - 8, 4, 24), border_radius=2)
        pygame.draw.circle(ground, (240, 90, 90), (p.x + 50, p.y + 70), 14, 7)                 # float ring
    if "patio" in owned:
        sw = R(SWING)
        deck = sw.inflate(50, 50)
        alpha_rect(ground, (0, 0, 0, 50), deck.move(4, 6), 6)
        for y in range(deck.y, deck.bottom, 10):
            grad(ground, (deck.x, y, deck.w, 9), (185, 140, 95), (150, 110, 72))
        grad(ground, (sw.x + 6, sw.y + 14, sw.w - 12, 18), (240, 235, 225), (205, 198, 185), 6)    # swing seat
        grad(ground, (sw.x + 6, sw.y + 4, sw.w - 12, 10), (225, 120, 130), (190, 90, 100), 4)     # cushion
        for x in (sw.x, sw.right - 6):
            pygame.draw.rect(ground, (120, 90, 60), (x, sw.y - 12, 6, sw.h + 10), border_radius=2)
        pygame.draw.rect(ground, (120, 90, 60), (sw.x, sw.y - 14, sw.w, 6), border_radius=2)
        for i, col in enumerate(((250, 220, 120), (250, 180, 200), (180, 220, 250), (250, 220, 120))):
            ball(ground, col, (deck.x + 10 + i * (deck.w - 20) // 3, deck.y + 6), 4, steps=3)       # string lights
    if "garden" in owned:
        rng = random.Random(11)
        for y in range(330, 610, 20):                                                           # hedge row
            ball(ground, (60 + rng.randint(-8, 8), 120 + rng.randint(-10, 10), 58), (176 - ox, y - oy), 13, steps=6)
        for x, y in ((300, 668), (460, 668)):                                                   # topiary
            pygame.draw.rect(ground, (110, 80, 55), (x - ox - 3, y - oy - 2, 6, 14))
            ball(ground, (70, 135, 65), (x - ox, y - oy - 14), 14, steps=6)
        bed = R((230, 248, 200, 30))
        grad(ground, bed, (110, 80, 55), (85, 60, 40), 8)
        for _ in range(40):
            cx, cy = rng.randint(bed.x + 4, bed.right - 4), rng.randint(bed.y + 4, bed.bottom - 4)
            ball(ground, rng.choice([(235, 90, 130), (250, 210, 80), (170, 120, 230), (250, 250, 250)]), (cx, cy), 4,
                 steps=3)
    if "fence" in owned:
        for f in FENCE:
            r = R(f)
            if r.w > r.h:
                pygame.draw.rect(ground, (235, 235, 230), (r.x, r.y + 2, r.w, 4), border_radius=2)
                for x in range(r.x, r.right, 12):
                    grad(ground, (x, r.y - 14, 8, 22), (252, 252, 250), (215, 215, 210), 3)
            else:
                for y in range(r.y, r.bottom, 12):
                    grad(ground, (r.x, y, 8, 10), (252, 252, 250), (215, 215, 210), 3)
    # the house layer: drawn in depth order so it hides people standing behind it
    if "paint" in owned:
        b = Building("home", "Home", home.rect.move(-ox, -oy), (178, 208, 228), (70, 80, 110), "bottom")
        _building(house, b)
        for w in window_rects(b):
            for side in (-1, 1):
                sx = w.x - 14 if side < 0 else w.right + 4
                grad(house, (sx, w.y - 2, 10, w.h + 4), (50, 70, 120), (35, 50, 90), 2)
        d = _door_rect(b)
        grad(house, d, (200, 60, 70), (150, 40, 50), 4)
        pygame.draw.circle(house, (240, 210, 110), (d.right - 12, d.centery), 4)
    if "solar" in owned:
        roof = _layout(home)[0].move(-ox, -oy)
        for row in range(2):
            for col in (0, 1, 4, 5):               # leave the middle clear for the "Home" sign
                pr = pygame.Rect(roof.x + 26 + col * 52, roof.y + 12 + row * 44, 48, 38)
                grad(house, pr, (40, 60, 110), (20, 30, 60), 3)
                for i in range(1, 3):
                    pygame.draw.line(house, (80, 100, 150), (pr.x + i * pr.w // 3, pr.y), (pr.x + i * pr.w // 3, pr.bottom))
                alpha_rect(house, (255, 255, 255, 40), (pr.x + 3, pr.y + 3, pr.w - 6, 5), 2)
    if "garage" in owned:
        g = R(GARAGE)
        pygame.draw.rect(ground, PAVEMENT, (g.x + 6, g.bottom, g.w - 12, 732 - (GARAGE[1] + GARAGE[3])))
        soft_shadow(house, g, (8, 10), 70, 6, 2)
        wall = (178, 208, 228) if "paint" in owned else home.wall
        roof_c = (70, 80, 110) if "paint" in owned else home.roof
        grad(house, (g.x - 4, g.y, g.w + 8, 50), shade(roof_c, 1.15), shade(roof_c, 0.75), 6)
        grad(house, (g.x, g.y + 50, g.w, g.h - 50), shade(wall, 1.04), shade(wall, 0.84))
        door = pygame.Rect(g.x + 12, g.y + 66, g.w - 24, g.h - 66)
        grad(house, door, (235, 235, 232), (200, 200, 196), 3)
        for y in range(door.y + 10, door.bottom, 14):
            alpha_rect(house, (0, 0, 0, 30), (door.x, y, door.w, 2))
    out = (ground, house)
    _cache[key] = out
    return out


# ---- stadium crowds made of actual Genitopians ---------------------------------------------
def crowd(surf, rect, seed, scale=0.15, team=None, rows=None):
    """Fill `rect` with rows of little cheering citizens (back rows first, so front rows overlap them)."""
    from .model import BODY_COLORS, HAIR_COLORS
    rng = random.Random(seed)
    accs = ["", "", "", "cap", "redcap", "sunglasses", "headband", "cowboyhat", "bow", "glasses"]
    looks = [Character(rng.choice(("penis", "vagina")), f"fan{i}", rng.choice(list(BODY_COLORS)),
                       rng.choice(list(HAIR_COLORS)), rng.choice(accs)) for i in range(30)]
    h = 280 * scale
    step_y = h * 0.42
    step_x = 74 * scale
    rows = rows or max(1, int((rect.h - h * 0.5) // step_y) + 1)
    for r in range(rows):
        y = rect.y + h * 0.75 + r * step_y
        off = (r % 2) * step_x / 2
        x = rect.x + off
        while x < rect.right:
            if rng.random() < 0.9:                  # a few empty seats
                look = rng.choice(looks)
                draw_character(surf, look, (x + rng.uniform(-3, 3), y), scale, mood=rng.choice((75, 95)),
                               shadow=False, bob=False)
                if team and rng.random() < 0.25:    # waving a team flag
                    fx, fy = x + 8 * scale * 10, y - h * 0.9
                    pygame.draw.line(surf, (70, 70, 70), (fx, fy), (fx, fy + h * 0.5), 2)
                    pygame.draw.rect(surf, team, (fx, fy, h * 0.3, h * 0.2))
            x += step_x


def crowd_surface(key, size, seed, scale, bg_top, bg_bottom, team=None):
    """A cached strip of bleachers full of fans (used by the live game screens)."""
    ck = ("crowdsurf", key)
    if ck not in _cache:
        s = pygame.Surface(size)
        grad(s, (0, 0, *size), bg_top, bg_bottom)
        for i in range(0, size[1], int(280 * scale * 0.42)):
            alpha_rect(s, (255, 255, 255, 18), (0, i, size[0], 4))
        crowd(s, pygame.Rect(0, -int(280 * scale * 0.35), size[0], size[1] + 20), seed, scale, team)
        _cache[ck] = s
    return _cache[ck]
