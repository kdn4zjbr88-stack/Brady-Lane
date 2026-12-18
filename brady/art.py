"""Character art for Genitopia: soft-shaded cartoon mascots with no outlines.

Sprites are painted at 3x size and smooth-scaled down (cheap anti-aliasing), then cached,
so the detailed painting only happens once per look/pose.
"""
from __future__ import annotations

import math
import random

import pygame

from .model import BODY_COLORS, HAIR_COLORS, ONESIE_COLORS, Baby, Character

SS = 3                      # supersampling factor
CANVAS = (330, 350)         # sprite canvas in art units; feet sit near the bottom centre
FEET_Y = 338
_cache: dict = {}


# ---- colour helpers -----------------------------------------------------------
def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def shade(c, f):
    if f >= 1:
        return lerp(c, (255, 255, 255), min(1, f - 1))
    return tuple(int(v * f) for v in c)


def mix(a, b, t=0.5):
    return lerp(a, b, t)


class Pen:
    """Draws in art units (origin = feet) onto a supersampled surface."""

    def __init__(self, surf, k):
        self.s, self.k = surf, k
        self.ox, self.oy = surf.get_width() / 2, FEET_Y * k

    def p(self, x, y):
        return self.ox + x * self.k, self.oy + y * self.k

    def rect(self, cx, cy, w, h):
        x, y = self.p(cx - w / 2, cy - h / 2)
        return pygame.Rect(round(x), round(y), max(1, round(w * self.k)), max(1, round(h * self.k)))

    def ellipse(self, col, cx, cy, w, h):
        pygame.draw.ellipse(self.s, col, self.rect(cx, cy, w, h))

    def circle(self, col, cx, cy, r):
        self.ellipse(col, cx, cy, 2 * r, 2 * r)

    def rrect(self, col, cx, cy, w, h, r):
        pygame.draw.rect(self.s, col, self.rect(cx, cy, w, h), border_radius=round(r * self.k))

    def poly(self, col, pts):
        pygame.draw.polygon(self.s, col, [self.p(x, y) for x, y in pts])

    def alpha_ellipse(self, rgba, cx, cy, w, h):
        r = self.rect(cx, cy, w, h)
        tmp = pygame.Surface(r.size, pygame.SRCALPHA)
        pygame.draw.ellipse(tmp, rgba, tmp.get_rect())
        self.s.blit(tmp, r)

    def stroke(self, col, pts, width):
        pts = [self.p(x, y) for x, y in pts]
        w = max(1, round(width * self.k))
        pygame.draw.lines(self.s, col, False, pts, w)
        for x, y in (pts[0], pts[-1]):
            pygame.draw.circle(self.s, col, (x, y), w / 2)

    # soft 3D shapes: layered from a dark rim to a lit centre (light from the top-left)
    def blob(self, col, cx, cy, w, h, steps=18, dark=0.7, light=1.12, shift=0.22):
        for i in range(steps):
            t = i / (steps - 1)
            c = lerp(shade(col, dark), shade(col, light), t ** 0.75)
            f = 1 - 0.62 * t
            self.ellipse(c, cx - w * shift * t, cy - h * shift * t, w * f, h * f)
        self.alpha_ellipse((255, 255, 255, 55), cx - w * 0.22, cy - h * 0.26, w * 0.28, h * 0.18)

    def capsule(self, col, cx, cy, w, h, steps=16, dark=0.68, light=1.12):
        for i in range(steps):
            t = i / (steps - 1)
            c = lerp(shade(col, dark), shade(col, light), t ** 0.8)
            ww = w * (1 - 0.66 * t)
            hh = h * (1 - 0.1 * t)
            self.rrect(c, cx - w * 0.17 * t, cy - h * 0.02 * t, ww, hh, ww / 2)
        self.alpha_ellipse((255, 255, 255, 45), cx - w * 0.22, cy - h * 0.15, w * 0.16, h * 0.45)


# ---- body parts ---------------------------------------------------------------------
def _hair(pen, col, cx, cy, width, height, seed, density=1.0):
    rng = random.Random(seed)
    pen.ellipse(shade(col, 0.75), cx, cy + 2, width * 0.92, height * 0.8)
    n = int(width * height / 9 * density)
    for layer, f in ((0, 0.7), (1, 0.9), (2, 1.12)):
        for _ in range(n // 3):
            x = cx + rng.uniform(-width / 2, width / 2)
            edge = max(0.15, 1 - (2 * (x - cx) / width) ** 2)
            y = cy + rng.uniform(-height / 2, height / 2) * edge - layer * 2
            c = shade(col, f * rng.uniform(0.88, 1.12))
            r = rng.uniform(1.8, 3.4)
            pen.circle(c, x, y, r)
            if rng.random() < 0.35:  # little curl strands
                a = rng.uniform(0, math.tau)
                pen.stroke(c, [(x, y), (x + math.cos(a) * 5, y + math.sin(a) * 5)], 1.2)


def _heart_pts(rng, n, w, h):
    out = []
    while len(out) < n:
        x, y = rng.uniform(-1.2, 1.2), rng.uniform(-1.1, 1.3)
        if (x * x + y * y - 1) ** 3 - x * x * y ** 3 < 0:
            out.append((x * w / 2.4, -y * h / 2.4))
    return out


def _pubes(pen, style, col, cx, cy, width, height, seed):
    """The mascot's curly hair, styled at Short & Curlies. style = (shape, dye rgb or None, gems)."""
    shape, dye, gems = style or ("natural", None, False)
    col = dye or col
    if shape == "smooth":
        pen.alpha_ellipse((255, 255, 255, 45), cx, cy, width * 0.6, height * 0.5)
    elif shape in ("heart", "bolt"):
        rng = random.Random(seed)
        if shape == "heart":
            pts = _heart_pts(rng, 140, width * 0.9, height * 2.2)
        else:
            zig = [(-0.3, -1.0), (0.25, -0.15), (-0.15, 0.0), (0.3, 1.0)]
            pts = []
            for (x0, y0), (x1, y1) in zip(zig, zig[1:]):
                for _ in range(45):
                    t = rng.random()
                    pts.append(((x0 + (x1 - x0) * t) * width * 0.5 + rng.uniform(-4, 4),
                                (y0 + (y1 - y0) * t) * height * 0.9 + rng.uniform(-3, 3)))
        for x, y in pts:
            pen.circle(shade(col, rng.uniform(0.75, 1.15)), cx + x, cy + y, rng.uniform(1.8, 3.0))
    else:
        w, h, d = {"bush": (1.3, 1.9, 1.5), "trim": (0.85, 0.6, 0.8), "strip": (0.22, 1.4, 1.6)}.get(shape, (1, 1, 1))
        _hair(pen, col, cx, cy, width * w, height * h, seed, d)
    if gems:
        rng = random.Random(seed + 1)
        for _ in range(9):
            x, y = cx + rng.uniform(-width * 0.35, width * 0.35), cy + rng.uniform(-height * 0.4, height * 0.4)
            c = rng.choice([(255, 255, 255), (180, 230, 255), (255, 180, 230), (255, 240, 150)])
            pen.poly(c, [(x, y - 4), (x + 3, y), (x, y + 4), (x - 3, y)])


INK = (40, 46, 70)


def _tattoo(pen, design, x, y, skin):
    """A small tattoo painted on the skin (slightly translucent so it sits in the skin)."""
    ink = mix(INK, skin, 0.15)
    red = mix((200, 40, 60), skin, 0.15)
    if design == "Heart" or design.startswith("Name:"):
        for side in (-1, 1):
            pen.circle(red, x + side * 5, y - 3, 6)
        pen.poly(red, [(x - 10.5, y - 1), (x + 10.5, y - 1), (x, y + 11)])
        if design.startswith("Name:"):
            pen.rrect(ink, x, y + 13, 30, 7, 2)
            t = pygame.font.Font(None, max(8, int(9 * pen.k))).render(design[5:9].upper(), True, (240, 235, 225))
            pen.s.blit(t, t.get_rect(center=pen.p(x, y + 13)))
    elif design == "Rose":
        pen.stroke(mix((50, 120, 60), skin, 0.2), [(x, y + 2), (x - 2, y + 16)], 2)
        pen.blob(red, x, y - 3, 16, 14, steps=5, light=1.2)
        pen.circle(shade(red, 0.7), x, y - 4, 3)
    elif design == "Anchor":
        pen.stroke(ink, [(x, y - 10), (x, y + 10)], 2.4)
        pen.stroke(ink, [(x - 8, y + 4), (x - 5, y + 10), (x, y + 12), (x + 5, y + 10), (x + 8, y + 4)], 2.2)
        pen.stroke(ink, [(x - 5, y - 4), (x + 5, y - 4)], 2.2)
        pen.circle(ink, x, y - 12, 2.5)
    elif design == "Star":
        pts = [(x + math.cos(math.pi / 2 + k * math.pi / 5) * (10 if k % 2 == 0 else 4.2),
                y - math.sin(math.pi / 2 + k * math.pi / 5) * (10 if k % 2 == 0 else 4.2)) for k in range(10)]
        pen.poly(mix((60, 90, 170), skin, 0.15), pts)
    elif design == "Butterfly":
        for side in (-1, 1):
            pen.blob(mix((90, 150, 220), skin, 0.15), x + side * 7, y - 4, 13, 12, steps=5)
            pen.blob(mix((220, 120, 190), skin, 0.15), x + side * 6, y + 6, 9, 8, steps=4)
        pen.rrect(ink, x, y, 3, 16, 1)
    elif design == "Skull":
        pen.blob(mix((235, 232, 225), skin, 0.25), x, y - 2, 18, 16, steps=6)
        pen.rrect(mix((235, 232, 225), skin, 0.25), x, y + 7, 10, 6, 2)
        for side in (-1, 1):
            pen.circle(ink, x + side * 4, y - 2, 2.8)
    elif design == "Lightning":
        pen.poly(mix((245, 200, 60), skin, 0.15), [(x + 2, y - 12), (x - 6, y + 1), (x - 1, y + 1), (x - 3, y + 12),
                                                   (x + 6, y - 2), (x + 1, y - 2)])
    else:  # tribal band and anything else
        for i in range(3):
            pen.stroke(ink, [(x - 14 + i * 9, y + 6), (x - 9 + i * 9, y - 6), (x - 4 + i * 9, y + 6)], 2.6)


def _leg_pose(frame, side):
    if frame < 0:
        return 0.0, 0.0
    ph = frame * math.pi / 2 + (0 if side < 0 else math.pi)
    return max(0.0, math.sin(ph)) * 9, math.cos(ph) * 4


def _legs(pen, skin, hip_x, hip_y, frame, shoe=(60, 60, 70), thick=17):
    for side in (-1, 1):
        lift, dx = _leg_pose(frame, side)
        x = side * hip_x + dx
        top, bottom = hip_y, -12 - lift
        pen.capsule(shade(skin, 0.9), x, (top + bottom) / 2, thick, bottom - top + 8, steps=8)
        pen.blob(shoe, x + side * 5, -10 - lift, 34, 16, steps=8, dark=0.6, light=1.4)
        pen.ellipse(shade(shoe, 1.6), x + side * 5, -4 - lift, 30, 4)


def _face(pen, skin, hair, fx, fy, mood, tired):
    for side in (-1, 1):
        ex = fx + side * 16
        pen.blob((250, 248, 245), ex, fy, 18, 21, steps=8, dark=0.82, light=1.0, shift=0.05)
        pen.circle((95, 62, 38), ex + 1.5, fy + 2, 6.5)
        pen.circle((60, 38, 24), ex + 1.5, fy + 2, 4.5)
        pen.circle((12, 10, 10), ex + 1.5, fy + 2, 3)
        pen.circle((255, 255, 255), ex - 1, fy - 1, 2)
        pen.circle((255, 255, 255), ex + 3.5, fy + 4.5, 0.9)
        if tired:
            pen.ellipse(shade(skin, 0.96), ex, fy - 8, 22, 18)
            pen.stroke(shade(skin, 0.5), [(ex - 9, fy + 1), (ex, fy + 2.5), (ex + 9, fy + 1)], 1.6)
        # eyebrows
        if mood >= 2:
            brow = [(ex - 8, fy - 14), (ex, fy - 17), (ex + 8, fy - 15)]
        elif mood == 1:
            brow = [(ex - 8, fy - 15), (ex + 8, fy - 15)]
        else:
            brow = [(ex - 8 * side, fy - 18), (ex + 8 * side, fy - 13)]
        pen.stroke(shade(hair, 1.05), brow, 2.6)
    for side in (-1, 1):
        pen.alpha_ellipse((240, 90, 110, 55), fx + side * 27, fy + 13, 14, 8)
    mx, my = fx, fy + 22
    lip = mix(shade(skin, 0.55), (120, 30, 40), 0.5)
    if mood >= 2:
        pen.ellipse(lip, mx, my, 26, 15)
        pen.ellipse((215, 110, 120), mx + 2, my + 4, 12, 6)
        pen.ellipse(shade(skin, 0.97), mx, my - 6, 30, 12)
    elif mood == 1:
        pen.rrect(lip, mx, my, 16, 3.5, 2)
    else:
        pen.ellipse(lip, mx, my + 2, 22, 12)
        pen.ellipse(shade(skin, 0.97), mx, my + 7, 26, 11)


def _ring(pen, x, y, skin):
    pen.circle((200, 205, 215), x, y, 5.5)
    pen.circle(shade(skin, 0.95), x, y - 1.2, 3.3)
    pen.circle((250, 250, 255), x - 2.5, y - 2.5, 1.1)


def _stud(pen, x, y):
    pen.circle((205, 210, 220), x, y, 3.2)
    pen.circle((255, 255, 255), x - 1, y - 1, 1.1)


def _accessory(pen, kind, top, hair, fx=0, fy=0, neck=0):
    if kind == "sunglasses":
        for side in (-1, 1):
            pen.blob((25, 25, 32), fx + side * 16, fy + 1, 26, 18, steps=6, light=1.6)
            pen.alpha_ellipse((255, 255, 255, 70), fx + side * 16 - 5, fy - 3, 8, 4)
        pen.rrect((25, 25, 32), fx, fy - 2, 10, 4, 2)
    elif kind == "cowboyhat":
        pen.blob((150, 100, 55), 0, top + 4, 150, 26, steps=8)
        pen.capsule((165, 112, 62), 0, top - 20, 72, 50, steps=8)
        pen.rrect((90, 55, 30), 0, top - 4, 72, 8, 3)
    elif kind == "flowercrown":
        for i in range(9):
            x = -56 + i * 14
            col = [(240, 110, 150), (250, 210, 90), (180, 140, 240)][i % 3]
            pen.blob((90, 160, 80), x + 5, top + 14, 10, 6, steps=3)
            pen.blob(col, x, top + 8 - abs(x) * 0.08, 14, 14, steps=5, light=1.3)
            pen.circle((255, 240, 160), x, top + 8 - abs(x) * 0.08, 2.5)
    elif kind == "bowtie":
        for side in (-1, 1):
            pen.poly((200, 40, 60), [(fx, neck), (fx + side * 24, neck - 12), (fx + side * 24, neck + 12)])
        pen.blob((170, 30, 50), fx, neck, 12, 12, steps=4)
    elif kind == "goldchain":
        for i in range(15):
            a = math.pi * (0.15 + 0.7 * i / 14)
            pen.blob((235, 195, 70), fx + math.cos(a) * 34, neck - 14 + math.sin(a) * 22, 9, 7, steps=3, light=1.4)
        pen.blob((240, 205, 80), fx, neck + 12, 16, 18, steps=5, light=1.5)
    elif kind == "collar":
        pen.rrect((25, 25, 30), fx, neck, 70, 14, 6)
        pen.rrect((250, 250, 250), fx, neck, 16, 10, 3)
    elif kind == "tophat":
        pen.ellipse((25, 25, 30), 0, top + 2, 96, 16)
        pen.capsule((35, 35, 42), 0, top - 30, 58, 64, steps=6, dark=0.7, light=1.4)
        pen.rrect((150, 30, 40), 0, top - 8, 58, 9, 2)
    elif kind == "cap":
        pen.blob((40, 60, 120), 0, top - 6, 92, 50, steps=10)
        pen.ellipse((25, 35, 70), 14, top + 14, 70, 14)
        pen.blob((230, 190, 60), 0, top - 10, 14, 16, steps=5)
    elif kind == "chefhat":
        for x, y, r in ((-22, -24, 20), (0, -32, 24), (22, -24, 20)):
            pen.blob((250, 250, 250), x, top + y, r * 2, r * 2, steps=8, dark=0.85, light=1.0)
        pen.rrect((240, 240, 240), 0, top - 2, 70, 16, 4)
    elif kind == "pilothelmet":
        pen.blob((235, 235, 240), 0, top - 2, 104, 60, steps=10, light=1.15)
        pen.rrect((40, 60, 80), 0, top + 8, 86, 14, 6)
        pen.alpha_ellipse((255, 255, 255, 80), -16, top + 5, 26, 5)
        pen.rrect((200, 40, 50), 0, top - 22, 10, 24, 3)
    elif kind == "navyhelmet":
        pen.blob((210, 200, 90), 0, top - 2, 104, 60, steps=10, light=1.15)
        pen.rrect((40, 60, 80), 0, top + 8, 86, 14, 6)
        pen.alpha_ellipse((255, 255, 255, 80), -16, top + 5, 26, 5)
        pen.rrect((40, 50, 110), 0, top - 22, 10, 24, 3)
    elif kind in ("opshelmet", "sealhelmet"):    # high-cut helmet with night vision goggles flipped up
        col = (85, 88, 72) if kind == "opshelmet" else (45, 50, 58)
        pen.blob(col, 0, top - 2, 104, 58, steps=10, light=1.2)
        pen.ellipse(shade(col, 0.8), 0, top + 18, 112, 12)
        pen.rrect((30, 32, 36), 0, top - 26, 30, 14, 4)
        for side in (-1, 1):
            pen.capsule((25, 27, 30), side * 9, top - 38, 12, 20, steps=6)
            pen.circle((60, 200, 110), side * 9, top - 46, 3)
        pen.rrect(shade(col, 1.2), 34, top + 2, 16, 8, 3)
    elif kind == "policecap":
        pen.blob((35, 48, 90), 0, top - 8, 100, 40, steps=8)
        pen.ellipse((20, 26, 50), 10, top + 12, 90, 14)
        pen.blob((235, 195, 80), 0, top - 10, 14, 14, steps=5, light=1.4)
    elif kind == "firehelmet":
        pen.blob((210, 40, 35), 0, top - 6, 104, 56, steps=10, light=1.25)
        pen.ellipse((180, 30, 28), 0, top + 18, 130, 18)
        pen.rrect((240, 210, 90), 0, top - 14, 22, 20, 4)
    elif kind == "sailorcap":
        pen.blob((250, 250, 252), 0, top - 6, 90, 34, steps=8, dark=0.85, light=1.05)
        pen.ellipse((235, 236, 240), 0, top + 6, 100, 14)
    elif kind == "officercap":
        pen.ellipse((250, 250, 252), 0, top - 10, 116, 34)
        pen.rrect((25, 30, 50), 0, top + 4, 82, 14, 4)
        pen.ellipse((20, 22, 30), 6, top + 14, 74, 12)
        pen.blob((235, 195, 80), 0, top - 2, 18, 14, steps=4, light=1.4)
    elif kind == "raider":
        pen.blob((170, 40, 45), 0, top - 2, 104, 58, steps=10, light=1.2)
        pen.ellipse((120, 25, 30), 0, top + 20, 116, 14)
        pen.blob((30, 30, 30), 0, top - 10, 16, 16, steps=4)
    elif kind == "army":
        pen.blob((85, 100, 60), 0, top - 2, 104, 58, steps=10, light=1.2)
        pen.ellipse((70, 82, 48), 0, top + 20, 116, 14)
        for i in range(6):
            pen.circle((100, 115, 70) if i % 2 else (70, 82, 48), -30 + i * 12, top - 6 + (i % 3) * 5, 5)
    elif kind == "aviators":
        for side in (-1, 1):
            pen.poly((200, 160, 60), [(fx + side * 6, fy - 9), (fx + side * 28, fy - 9), (fx + side * 26, fy + 6),
                                      (fx + side * 16, fy + 12), (fx + side * 7, fy + 4)])
            pen.poly((40, 60, 80), [(fx + side * 8, fy - 7), (fx + side * 26, fy - 7), (fx + side * 24, fy + 5),
                                    (fx + side * 16, fy + 10), (fx + side * 9, fy + 3)])
            pen.alpha_ellipse((255, 255, 255, 70), fx + side * 14, fy - 3, 7, 3)
        pen.rrect((200, 160, 60), fx, fy - 8, 12, 3, 1)
    elif kind == "hardhat":
        pen.blob((245, 200, 50), 0, top - 8, 96, 54, steps=10, light=1.25)
        pen.ellipse((215, 170, 35), 0, top + 12, 112, 14)
        pen.rrect((255, 225, 90), 0, top - 20, 10, 30, 4)
    elif kind == "headband":
        pen.rrect((240, 80, 130), 0, top + 18, 120, 14, 7)
        pen.rrect((255, 255, 255), 0, top + 18, 120, 3, 2)
    elif kind == "redcap":
        pen.blob((200, 45, 55), 0, top - 6, 92, 50, steps=10)
        pen.ellipse((160, 30, 40), 18, top + 14, 76, 14)
        pen.blob((250, 250, 250), 0, top - 10, 18, 16, steps=4)
    elif kind == "bow":
        for side in (-1, 1):
            pen.blob((240, 110, 160), side * 14, top, 26, 20, steps=6)
        pen.circle((220, 80, 130), 0, top, 6)


def _arms(pen, skin, sx, sy, muscle, reach=1.0):
    """Flexing arms (only drawn once you've built some muscle)."""
    big = 1 + 0.25 * (muscle - 2)
    r = reach
    for side in (-1, 1):
        x0 = side * sx
        pen.capsule(shade(skin, 0.92), x0 + side * 22 * r, sy + 4, 44 * r, 20 * big, steps=6)    # upper arm
        pen.blob(skin, x0 + side * 26 * r, sy - 4, 34 * big, 26 * big, steps=8, light=1.2)       # bicep
        pen.capsule(shade(skin, 0.9), x0 + side * 44 * r, sy - 22, 17 * big, 44, steps=6)        # forearm
        pen.blob(shade(skin, 0.95), x0 + side * 44 * r, sy - 46, 22 * big, 20 * big, steps=6)     # fist
        if muscle >= 3:
            pen.stroke(mix(skin, (110, 80, 170), 0.45), [(x0 + side * 14 * r, sy + 2), (x0 + side * 28 * r, sy - 2),
                                                         (x0 + side * 42 * r, sy - 14)], 2)


def _veins(pen, skin, x0, y_top, y_bot, half_w, muscle):
    col = mix(skin, (110, 80, 170), 0.42)
    n = 2 if muscle == 2 else 4
    for i in range(n):
        side = -1 if i % 2 else 1
        x = x0 + side * half_w * (0.35 + 0.12 * (i // 2))
        pts = []
        steps = 7
        for j in range(steps + 1):
            t = j / steps
            pts.append((x + math.sin(t * 5 + i) * 4, y_top + (y_bot - y_top) * t))
        pen.stroke(col, pts, 2.6 if muscle >= 3 else 2)
        mid = pts[steps // 2]
        pen.stroke(col, [mid, (mid[0] + side * 9, mid[1] - 12)], 1.8)


CAMO = [(95, 110, 65), (70, 82, 48), (130, 120, 80), (50, 60, 38)]
FLIGHT = (95, 110, 80)
NAVY_BLUE = (30, 40, 80)
NAVY_FLIGHT = (60, 80, 120)


def _insignia(pen, ins, x, y):
    kind, n = ins
    gold, silver = (230, 190, 70), (215, 220, 230)
    if kind == "chevron":
        for i in range(min(n, 3)):
            pen.stroke(gold, [(x - 7, y + i * 5), (x, y - 5 + i * 5), (x + 7, y + i * 5)], 2.2)
        if n > 3:
            pen.stroke(gold, [(x - 7, y + 14), (x, y + 18), (x + 7, y + 14)], 2.2)
    elif kind in ("goldbar", "silverbar"):
        for i in range(n):
            pen.rrect(gold if kind == "goldbar" else silver, x - 4 + i * 8, y + 4, 5, 14, 1)
    elif kind == "leaf":
        for i in range(n):
            pen.blob(gold if i == 0 else silver, x - 3 + i * 9, y + 4, 9, 12, steps=3)
    elif kind == "anchor":
        pen.stroke(gold, [(x, y - 2), (x, y + 12)], 2.2)
        pen.stroke(gold, [(x - 6, y + 8), (x - 4, y + 12), (x, y + 13), (x + 4, y + 12), (x + 6, y + 8)], 2.0)
        pen.stroke(gold, [(x - 4, y + 2), (x + 4, y + 2)], 2.0)
        for i in range(n - 1):                     # stars above for the senior rates
            pen.circle(silver, x - (n - 2) * 3 + i * 6, y - 6, 2.2)
    elif kind == "eagle":
        pen.poly(silver, [(x - 9, y), (x, y + 8), (x + 9, y), (x + 4, y + 12), (x - 4, y + 12)])
    else:  # stars
        for i in range(n):
            cx, cy, r = x - (n - 1) * 4.5 + i * 9, y + 6, 4.5
            pts = [(cx + math.cos(math.pi / 2 + k * math.pi / 5) * (r if k % 2 == 0 else r * 0.45),
                    cy - math.sin(math.pi / 2 + k * math.pi / 5) * (r if k % 2 == 0 else r * 0.45)) for k in range(10)]
            pen.poly(silver, pts)


def _uniform(pen, kind, x, y_top, y_bot, half_w, medals, seed, rank=None):
    """A uniform band wrapped around the body between y_top and y_bot, with medal ribbons."""
    band = pen.rect(x, (y_top + y_bot) / 2, half_w * 2, y_bot - y_top)
    pen.s.set_clip(band)
    if kind == "soldier":
        pen.rrect(CAMO[0], x, (y_top + y_bot) / 2, half_w * 2, y_bot - y_top, 6)
        rng = random.Random(seed)
        for _ in range(26):
            pen.ellipse(rng.choice(CAMO[1:]), x + rng.uniform(-half_w, half_w), rng.uniform(y_top, y_bot),
                        rng.uniform(10, 22), rng.uniform(6, 12))
    elif kind == "sailor":                      # dress whites with the blue square collar
        mid = (y_top + y_bot) / 2
        pen.rrect((245, 246, 250), x, mid, half_w * 2, y_bot - y_top, 6)
        pen.poly(NAVY_BLUE, [(x - half_w, y_top), (x + half_w, y_top), (x + half_w * 0.5, y_top + 14),
                             (x, y_top + 24), (x - half_w * 0.5, y_top + 14)])
        pen.stroke((245, 246, 250), [(x - half_w * 0.8, y_top + 3), (x, y_top + 19), (x + half_w * 0.8, y_top + 3)], 1.6)
        pen.blob((30, 30, 40), x, y_top + 24, 12, 10, steps=4)                                 # neckerchief knot
    elif kind == "navy":                        # officer's dress blues, gold buttons
        mid = (y_top + y_bot) / 2
        pen.rrect(NAVY_BLUE, x, mid, half_w * 2, y_bot - y_top, 6)
        pen.poly((245, 246, 250), [(x - 10, y_top), (x + 10, y_top), (x, y_top + 16)])
        for i in range(3):
            for side in (-1, 1):
                pen.circle((235, 195, 80), x + side * 8, y_top + 12 + i * 9, 2.2)
        for side in (-1, 1):                    # gold stripes at the hem
            pen.rrect((230, 190, 70), x + side * half_w * 0.6, y_bot - 9, half_w * 0.5, 2.5, 1)
    elif kind == "police":                      # navy shirt, badge, duty belt
        mid = (y_top + y_bot) / 2
        pen.rrect((40, 55, 100), x, mid, half_w * 2, y_bot - y_top, 6)
        pen.rrect((30, 42, 80), x, mid, 3, y_bot - y_top, 1)
        pen.blob((235, 195, 80), x - half_w * 0.45, y_top + 14, 12, 14, steps=5, light=1.4)        # badge
        for side in (-1, 1):
            pen.rrect((30, 42, 80), x + side * half_w * 0.45, y_top + 6, 14, 5, 2)                # pocket flaps
    elif kind == "fire":                        # tan turnout coat with reflective stripes
        mid = (y_top + y_bot) / 2
        pen.rrect((190, 165, 110), x, mid, half_w * 2, y_bot - y_top, 6)
        for yy in (y_top + 12, y_bot - 10):
            pen.rrect((235, 230, 120), x, yy, half_w * 2, 5, 1)
            pen.rrect((210, 210, 215), x, yy, half_w * 2, 2, 1)
        pen.rrect((60, 55, 45), x, mid, 4, y_bot - y_top, 1)
    elif kind in ("delta", "seal"):              # dark combat gear with a plate carrier and pouches
        mid = (y_top + y_bot) / 2
        base_c = (70, 74, 62) if kind == "delta" else (40, 48, 58)
        pen.rrect(base_c, x, mid, half_w * 2, y_bot - y_top, 6)
        rng = random.Random(seed + 7)
        for _ in range(14):
            pen.ellipse(shade(base_c, rng.uniform(0.75, 1.2)), x + rng.uniform(-half_w, half_w),
                        rng.uniform(y_top, y_bot), rng.uniform(8, 16), rng.uniform(5, 9))
        plate = (55, 58, 50) if kind == "delta" else (32, 36, 42)
        pen.rrect(plate, x, mid + 2, half_w * 1.3, y_bot - y_top - 6, 5)
        for i in range(3):
            pen.rrect(shade(plate, 1.25), x - half_w * 0.42 + i * half_w * 0.42, y_bot - 12, half_w * 0.34, 12, 2)
    else:
        suit = NAVY_FLIGHT if kind == "navypilot" else FLIGHT
        pen.rrect(suit, x, (y_top + y_bot) / 2, half_w * 2, y_bot - y_top, 6)
        pen.rrect(shade(suit, 0.75), x + 4, (y_top + y_bot) / 2, 3, y_bot - y_top, 1)          # zipper
        pen.rrect((230, 120, 40) if kind != "navypilot" else (230, 190, 70), x - half_w * 0.55, y_top + 10, 14, 10, 3)
    pen.alpha_ellipse((0, 0, 0, 40), x, y_bot - 2, half_w * 2, 8)
    pen.alpha_ellipse((255, 255, 255, 30), x - half_w * 0.4, y_top + 6, half_w * 0.6, 6)
    pen.s.set_clip(None)
    pen.rrect((40, 36, 30), x, y_bot - 3, half_w * 2, 6, 2)                                      # belt
    from .military import MEDALS
    counts = dict(medals)
    shown = [m for m in MEDALS if m in counts][:9]
    for i, m in enumerate(shown):
        cols = MEDALS[m][0]
        rx = x + half_w * 0.25 + (i % 3) * 11
        ry = y_top + 9 + (i // 3) * 7
        for j, c in enumerate(cols):
            pen.rrect(c, rx - 4 + j * 8 / len(cols), ry, 8 / len(cols) + 0.5, 5, 0)
        for k in range(min(counts[m] - 1, 3)):            # a little gold star for every repeat award
            pen.circle((250, 215, 80), rx - 2.6 + k * 2.6, ry, 1.2)
    if shown:
        pen.blob((230, 190, 70), x + half_w * 0.35, y_top + 26, 9, 9, steps=4, light=1.4)
    if rank:
        _insignia(pen, rank, x - half_w * 0.55, y_top + 6)


UNIFORM_HATS = {"soldier": "army", "pilot": "pilothelmet", "navypilot": "navyhelmet", "sailor": "sailorcap",
                "navy": "officercap", "delta": "opshelmet", "seal": "sealhelmet", "police": "policecap",
                "fire": "firehelmet"}


def _paint_character(look: Character, k, mood, tired, belly, frame, piercings, fat=0, muscle=0,
                     uniform="", medals=(), rank=None, tattoos=(), pubes=None):
    w, h = CANVAS
    surf = pygame.Surface((round(w * k), round(h * k)), pygame.SRCALPHA)
    pen = Pen(surf, k)
    skin = BODY_COLORS[look.body_color]
    hair = HAIR_COLORS[look.hair_color]
    seed = hash((look.kind, look.body_color, look.hair_color, look.name))
    pierce = set(piercings) | ({"Ear", "Eyebrow", "Lip", "Intimate"} if look.accessory == "studs" else set())

    wide = 1 + 0.13 * fat
    thick = 17 + fat * 2 + muscle * 3
    if look.kind == "penis":
        sw = 76 * wide + muscle * 4
        if muscle >= 2:
            _arms(pen, skin, sw / 2 - 6, -172, muscle)
        _legs(pen, skin, 22 + fat * 2, -64, frame, thick=thick)
        for side in (-1, 1):
            pen.blob(shade(skin, 0.92), side * 34 * wide, -84, 82 * wide, 76 * wide)
        shaped = pubes is not None and pubes[0] in ("strip", "heart", "bolt")
        _pubes(pen, ("trim", pubes[1], False) if shaped else pubes, hair, 0, -110, 120 * wide, 26, seed)
        pen.capsule(skin, 0, -150, sw, 168)
        if shaped:                                         # the fancy shapes sit in front, at the base
            _pubes(pen, pubes, hair, 0, -84, 56, 13, seed)
        if fat >= 2:                                       # a little pot belly
            pen.blob(shade(skin, 1.02), 0, -106, sw + 8 * (fat - 1), 44 + 8 * fat, steps=12, light=1.12)
        if muscle >= 2:
            _veins(pen, skin, 0, -196, -96, sw / 2, muscle)
        tip = mix(skin, (205, 110, 125), 0.28)
        pen.alpha_ellipse((0, 0, 0, 40), 0, -199, 80 * wide, 18)
        pen.blob(tip, 0, -228, 96 * (1 + 0.07 * fat), 78)
        pen.alpha_ellipse((255, 255, 255, 40), -6, -250, 40, 14)
        fx, fy = 0, -150
        for design, (tx, ty) in zip(tattoos, ((-24, -100), (24, -100), (-36 * wide, -78), (36 * wide, -78))):
            _tattoo(pen, design, tx, ty, skin)
        if uniform:
            _uniform(pen, uniform, 0, -116, -76, sw / 2 + 2, medals, seed, rank)
        _face(pen, skin, hair, fx, fy, mood, tired)
        spots = {"Ear": (-36, fy - 4), "Eyebrow": (28, fy - 17), "Lip": (12, fy + 30),
                 "Tongue": (0, fy + 26), "Intimate": (0, -264)}
        top = -266
    else:
        bw = (168 + belly * 14) * wide + muscle * 4
        if muscle >= 2:
            _arms(pen, skin, bw / 2 - 12, -150, muscle, reach=1.3)
        _legs(pen, skin, 30 + fat * 3, -70, frame, thick=thick)
        if fat >= 2:                                       # love handles
            for side in (-1, 1):
                pen.blob(shade(skin, 0.97), side * (bw / 2 - 8), -112, 46 + 10 * fat, 84, steps=10)
        pen.blob(skin, 0, -162, bw, 222)
        if muscle >= 2:
            _veins(pen, skin, 0, -150, -80, bw / 2 + 10, muscle)
        _pubes(pen, pubes, hair, 0, -262, 118, 30, seed)
        if belly:
            bump_w, bump_h = 118 + belly * 22, 92 + belly * 18
            pen.blob(shade(skin, 1.03), 0, -118, bump_w, bump_h, steps=16, light=1.22)
            pen.circle(shade(skin, 0.75), 0, -112, 2.6)
            lab_cy, lab_w, lab_h = -58 - belly * 2, 26, 34
        else:
            lab_cy, lab_w, lab_h = -112, 46, 112
        pink = mix(skin, (205, 90, 120), 0.62)
        pen.blob(pink, 0, lab_cy, lab_w, lab_h, steps=12, dark=0.8, light=1.15, shift=0.1)
        pen.ellipse(shade(pink, 0.62), 0, lab_cy + lab_h * 0.05, lab_w * 0.22, lab_h * 0.78)
        pen.alpha_ellipse((255, 255, 255, 50), -lab_w * 0.18, lab_cy - lab_h * 0.25, lab_w * 0.2, lab_h * 0.3)
        fx, fy = 0, -210
        for design, (tx, ty) in zip(tattoos, ((-bw / 2 + 34, -150), (bw / 2 - 34, -150), (-bw / 2 + 40, -104),
                                              (bw / 2 - 40, -104))):
            _tattoo(pen, design, tx, ty, skin)
        if uniform:
            _uniform(pen, uniform, 0, -178, -142, bw / 2 - 16, medals, seed, rank)
        _face(pen, skin, hair, fx, fy, mood, tired)
        if fat >= 2:                                       # double chin
            pen.alpha_ellipse((0, 0, 0, 22), fx, fy + 40, 54, 14)
        spots = {"Ear": (-bw / 2 + 12, fy + 4), "Eyebrow": (28, fy - 17), "Lip": (12, fy + 30),
                 "Tongue": (0, fy + 26), "Intimate": (0, lab_cy - lab_h / 2 + 2)}
        top = -272

    for name in pierce:
        x, y = spots[name]
        if name in ("Ear", "Tongue"):
            _stud(pen, x, y)
        else:
            _ring(pen, x, y, skin)
    acc = UNIFORM_HATS.get(uniform, look.accessory)
    if acc == "glasses":
        for side in (-1, 1):
            c = pen.p(fx + side * 16, fy + 1)
            pygame.draw.circle(surf, (40, 40, 45), c, 14 * k, max(1, round(2 * k)))
        pen.stroke((40, 40, 45), [(fx - 3, fy), (fx + 3, fy)], 2)
    elif acc:
        _accessory(pen, acc, top, hair, fx, fy, fy + 44)
    return surf


def _scaled(key, painter, scale):
    surf = _cache.get(key)
    if surf is None:
        big = painter(scale * SS)
        size = (max(1, round(big.get_width() / SS)), max(1, round(big.get_height() / SS)))
        surf = pygame.transform.smoothscale(big, size)
        if len(_cache) > 400:
            _cache.clear()
        _cache[key] = surf
    return surf


def _mood_bucket(mood):
    return 2 if mood >= 60 else 1 if mood >= 30 else 0


def draw_shadow(surf, feet, w):
    x, y = feet
    tmp = pygame.Surface((int(w), int(w * 0.3)), pygame.SRCALPHA)
    pygame.draw.ellipse(tmp, (0, 0, 0, 70), tmp.get_rect())
    surf.blit(tmp, (x - w / 2, y - w * 0.15))


def draw_character(surf, look: Character, feet, scale=1.0, mood=70, energy=80, hygiene=80,
                   infected=False, ticks=0, piercings=(), belly=0, frame=-1, shadow=True, bob=True, fat=0, muscle=0,
                   uniform="", medals=(), rank=None, tattoos=(), pubes=None):
    """Draw a mascot standing with its feet at `feet`. frame: -1 idle, 0-3 walk cycle."""
    tattoos, pubes = tuple(tattoos), tuple(pubes) if pubes else None
    medal_key = tuple(sorted((m, list(medals).count(m)) for m in set(medals))) if uniform else ()
    scale = round(scale, 2)
    mb, tired = _mood_bucket(mood), energy < 25
    key = ("c", look.kind, look.body_color, look.hair_color, look.accessory, look.name,
           scale, mb, tired, belly, frame, tuple(sorted(piercings)), fat, muscle, uniform, medal_key,
           rank, tattoos, pubes)
    sprite = _scaled(key, lambda k: _paint_character(look, k, mb, tired, belly, frame, piercings, fat, muscle,
                                                     uniform, medal_key, rank, tattoos, pubes), scale)
    x, y = feet
    if shadow:
        draw_shadow(surf, feet, 120 * scale)
    lift = math.sin(ticks / 380) * 2.5 * scale if bob and frame < 0 else 0
    surf.blit(sprite, (x - sprite.get_width() / 2, y - FEET_Y * scale + lift))
    top = y - 280 * scale
    if hygiene < 30:
        for i, dx in enumerate((-40, 0, 40)):
            pts = [(x + dx * scale + math.sin(j * 1.2 + ticks / 200 + i) * 6 * scale,
                    top - 8 * scale - j * 6 * scale) for j in range(8)]
            pygame.draw.lines(surf, (130, 175, 70), False, pts, max(2, int(3 * scale)))
    if infected:
        for ang in (0.6, 2.2, 3.9, 5.1):
            pygame.draw.circle(surf, (215, 50, 50),
                               (x + math.cos(ang) * 30 * scale, y - 150 * scale + math.sin(ang) * 30 * scale),
                               max(2, 5 * scale))


# ---- baby -----------------------------------------------------------------------------
def _paint_baby(b: Baby, k, crying, frame):
    w, h = CANVAS
    surf = pygame.Surface((round(w * k), round(h * k)), pygame.SRCALPHA)
    pen = Pen(surf, k)
    skin = BODY_COLORS[b.skin]
    hair = HAIR_COLORS[b.hair]
    cloth = ONESIE_COLORS[b.onesie]
    for side in (-1, 1):
        lift, dx = _leg_pose(frame, side)
        pen.capsule(cloth, side * 12 + dx, -16 - lift / 2, 16, 26, steps=6)
        pen.blob(shade(skin, 1.0), side * 13 + dx, -6 - lift, 16, 11, steps=5)
    pen.blob(cloth, 0, -40, 50, 46)
    pen.circle(shade(cloth, 1.25), -4, -44, 3)          # little snap buttons
    pen.circle(shade(cloth, 1.25), -4, -34, 3)
    for side in (-1, 1):
        pen.blob(skin, side * 26, -44, 14, 14, steps=5)
    pen.blob(skin, 0, -84, 60, 56)
    rng = random.Random(hash((b.hair, b.name)))
    for _ in range(9):
        pen.circle(shade(hair, rng.uniform(0.85, 1.2)), rng.uniform(-8, 8), -110 + rng.uniform(-3, 3),
                   rng.uniform(2.5, 4.5))
    for side in (-1, 1):
        ex = side * 11
        pen.ellipse((25, 20, 20), ex, -86, 9, 11)
        pen.circle((255, 255, 255), ex - 1.5, -89, 1.8)
        pen.alpha_ellipse((245, 110, 130, 70), side * 19, -76, 11, 7)
        if crying:
            pen.blob((120, 190, 245), ex + side * 4, -74, 5, 8, steps=3)
    if crying:
        pen.ellipse((120, 40, 50), 0, -68, 12, 9)
    else:
        pen.ellipse((120, 40, 50), 0, -71, 12, 7)
        pen.ellipse(shade(skin, 1.0), 0, -74, 14, 6)
    if b.accessory == "Bow":
        for side in (-1, 1):
            pen.blob((240, 110, 160), side * 9 + 14, -110, 14, 11, steps=5)
        pen.circle((215, 80, 130), 14, -110, 3.5)
    elif b.accessory == "Beanie":
        pen.blob(cloth, 0, -102, 62, 34, steps=8)
        pen.rrect(shade(cloth, 0.85), 0, -92, 62, 9, 4)
        pen.blob((250, 250, 250), 0, -122, 14, 14, steps=5)
    elif b.accessory == "Pacifier" and not crying:
        pen.blob((120, 200, 230), 0, -70, 18, 12, steps=5)
        pen.circle((240, 240, 250), 0, -70, 3.5)
    return surf


def _paint_kid(b: Baby, k, crying, frame):
    """A toddler (stage 2) or a kid (stage 3): a normal little cartoon person in clothes."""
    w, h = CANVAS
    surf = pygame.Surface((round(w * k), round(h * k)), pygame.SRCALPHA)
    pen = Pen(surf, k)
    skin = BODY_COLORS[b.skin]
    hair = HAIR_COLORS[b.hair]
    shirt = ONESIE_COLORS[b.onesie]
    kid = b.stage >= 3
    teen = b.stage >= 4
    leg = 70 if teen else 46 if kid else 26
    pants = (70, 80, 120) if kid else shade(shirt, 0.8)
    body_y, body_h = -(leg + 30), 74 if teen else 58 if kid else 46
    head_y = body_y - body_h / 2 - (34 if kid else 30)
    for side in (-1, 1):                                    # legs and shoes
        lift, dx = _leg_pose(frame, side)
        pen.capsule(pants, side * 11 + dx, -leg / 2 - 4 - lift / 2, 15, leg + 6, steps=6)
        pen.blob((240, 240, 245) if kid else (230, 120, 140), side * 12 + dx, -6 - lift, 20, 11, steps=5)
    for side in (-1, 1):                                    # arms
        pen.capsule(shirt, side * (25 if kid else 22), body_y + 2, 13, body_h * 0.75, steps=6)
        pen.blob(skin, side * (25 if kid else 22), body_y + body_h * 0.38 + 2, 12, 12, steps=5)
    pen.blob(shirt, 0, body_y, 48 if kid else 46, body_h, steps=12)
    if kid:                                                 # a little star on the t-shirt
        pen.blob((250, 245, 230), 0, body_y - 4, 12, 12, steps=5, light=1.3)
    else:                                                   # overall straps
        for side in (-1, 1):
            pen.rrect(shade(shirt, 0.75), side * 10, body_y - 6, 5, body_h * 0.7, 2)
    pen.blob(skin, 0, head_y, 60 if kid else 58, 56 if kid else 54)
    rng = random.Random(hash((b.hair, b.name)))
    for _ in range(26 if kid else 15):                      # hair
        a = rng.uniform(math.pi * 1.05, math.pi * 1.95)
        r = rng.uniform(22, 30)
        pen.circle(shade(hair, rng.uniform(0.85, 1.2)), math.cos(a) * r, head_y + math.sin(a) * r * 0.9 - 4,
                   rng.uniform(4, 7))
    for side in (-1, 1):
        ex = side * 11
        pen.ellipse((25, 20, 20), ex, head_y - 1, 8, 10)
        pen.circle((255, 255, 255), ex - 1.5, head_y - 4, 1.7)
        pen.alpha_ellipse((245, 110, 130, 70), side * 18, head_y + 9, 10, 6)
        if crying:
            pen.blob((120, 190, 245), ex + side * 4, head_y + 11, 5, 8, steps=3)
    if crying:
        pen.ellipse((120, 40, 50), 0, head_y + 16, 12, 9)
    else:
        pen.ellipse((120, 40, 50), 0, head_y + 13, 14, 6)
        pen.ellipse(skin, 0, head_y + 10, 16, 5)
    if b.accessory == "Bow":
        for side in (-1, 1):
            pen.blob((240, 110, 160), side * 9 + 16, head_y - 26, 14, 11, steps=5)
        pen.circle((215, 80, 130), 16, head_y - 26, 3.5)
    elif b.accessory == "Beanie":
        pen.blob(shirt, 0, head_y - 22, 64, 30, steps=8)
        pen.rrect(shade(shirt, 0.85), 0, head_y - 12, 64, 9, 4)
    return surf


def draw_baby(surf, b: Baby, feet, scale=1.0, ticks=0, frame=-1):
    stage = getattr(b, "stage", 0)
    scale = round(scale * (0.85 if stage == 0 else 1.0), 2)
    key = ("b", b.skin, b.hair, b.onesie, b.accessory, b.name, b.crying, frame, scale, stage)
    painter = _paint_kid if stage >= 2 else (lambda bb, k, c, f: _paint_baby(bb, k, c, f))
    sprite = _scaled(key, lambda k: painter(b, k, b.crying, frame), scale)
    draw_shadow(surf, feet, 60 * scale)
    x, y = feet
    hop = abs(math.sin(ticks / 160)) * 3 * scale if frame >= 0 else 0
    surf.blit(sprite, (x - sprite.get_width() / 2, y - FEET_Y * scale - hop))


# ---- pets -----------------------------------------------------------------------------
PET_COLORS = {"testicles": (232, 178, 160), "ovaries": (238, 140, 160), "sperm": (240, 240, 248)}


def _paint_pet(kind, k, frame):
    surf = pygame.Surface((round(CANVAS[0] * k), round(CANVAS[1] * k)), pygame.SRCALPHA)
    pen = Pen(surf, k)
    col = PET_COLORS[kind]
    wob = math.sin(frame * math.pi / 2)

    def eyes(x, y, sz=1.0):
        for side in (-1, 1):
            pen.ellipse((30, 20, 20), x + side * 6 * sz, y, 6 * sz, 8 * sz)
            pen.circle((255, 255, 255), x + side * 6 * sz - 1, y - 2 * sz, 1.4 * sz)

    if kind == "testicles":
        for i, side in enumerate((-1, 1)):
            y = -32 - (abs(wob) * 8 if i == (frame % 2) else 0)
            for leg in (-6, 6):
                pen.capsule(shade(col, 0.85), side * 20 + leg, -8, 6, 14, steps=4)
            pen.blob(col, side * 20, y, 44, 46)
            rng = random.Random(side)
            for _ in range(14):
                pen.circle(shade(col, 0.7), side * 20 + rng.uniform(-18, 18), y + rng.uniform(-18, 18), 1.2)
            eyes(side * 20, y - 4, 0.9)
            pen.ellipse((150, 60, 70), side * 20, y + 9, 8, 4)
    elif kind == "ovaries":
        tube = (225, 120, 145)
        pen.blob(shade(col, 0.95), 0, -58, 34, 30, steps=8)          # little central bulb
        for side in (-1, 1):
            pts = [(side * 10, -62), (side * 26, -76 - wob * 6), (side * 42, -70), (side * 44, -52)]
            pen.stroke(tube, pts, 6)
            for f in range(3):                                         # waving fringe 'fingers'
                ang = side * (0.6 + f * 0.5) + wob * 0.3
                pen.stroke(tube, [(side * 44, -52), (side * 44 + math.cos(ang) * 10 * side, -52 + math.sin(ang) * 10)], 3)
            pen.blob(col, side * 34, -30, 36, 30)
            eyes(side * 34, -32, 0.8)
            pen.ellipse((150, 60, 80), side * 34, -23, 7, 3)
            pen.capsule(shade(col, 0.85), side * 34, -10, 6, 14, steps=4)
    else:  # sperm
        pts = [(16 + i * 9, -26 + math.sin(i * 0.9 + frame * 1.6) * 7) for i in range(9)]
        pen.stroke(shade(col, 0.9), pts, 5)
        pen.stroke(shade(col, 0.9), pts[4:], 3)
        pen.blob(col, 0, -28, 38, 30, light=1.05)
        pen.alpha_ellipse((150, 190, 230, 70), 4, -24, 30, 18)
        eyes(-2, -30, 0.9)
        pen.ellipse((150, 60, 80), -2, -21, 7, 3)
    return surf


def draw_pet(surf, kind, feet, scale=1.0, ticks=0, moving=False):
    scale = round(scale, 2)
    frame = int(ticks / 150) % 4 if moving or kind != "testicles" else 0
    key = ("pet", kind, frame, scale)
    sprite = _scaled(key, lambda k: _paint_pet(kind, k, frame), scale)
    draw_shadow(surf, feet, 70 * scale)
    x, y = feet
    hop = abs(math.sin(ticks / 140)) * 5 * scale if kind == "testicles" else 0
    surf.blit(sprite, (x - sprite.get_width() / 2, y - FEET_Y * scale - hop))
