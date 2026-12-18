"""Pygame front end for Brady in Genitopia: setup, a walkable town, interiors, NPCs, phone and baby."""
from __future__ import annotations

import asyncio
import math
import sys
import random
from dataclasses import dataclass, field
from typing import Callable

import pygame

from . import (actions, baby, baseball, body, booze, bushes, family, traits, bills, casino, cycle, events, football, jobs, military, npcs, pets, relationships,
               scenery, shops, stocks, texting, university, upgrades)
from .art import draw_baby, draw_character, draw_pet, shade
from .model import (BABY_ACCESSORIES, BODY_COLORS, CHARACTER_TYPES, HAIR_COLORS,
                    ONESIE_COLORS, PIERCINGS, SWIPES_PER_DAY, TOWN_NAME, Character, GameState, Partner,
                    piercing_label)
from .ui_games import GamesMixin
from .ui_work import WorkMixin
from .ui_war import WarMixin
from .ui_football import FootballMixin
from .ui_life import LifeMixin
from .ui_missions import MissionsMixin
from .ui_jobs import JobGamesMixin
from .ui_drive import DriveMixin
from .world import BUILDING_BY_KEY, BUILDINGS, FOUNTAIN, ROOMS, TOWN_SIZE, Hotspot, town_solids

W, H = 1280, 720          # 16:9 widescreen (matches the browser canvas, scales to fullscreen)
OX = (W - 1100) // 2
SPOUSE_SPOT = (560, 480)   # where your spouse hangs out at home in the evening      # centres the menu screens that were laid out for 1100px
BG = (24, 20, 32)
PANEL = (48, 42, 62)
TEXT = (240, 234, 246)
MUTED = (165, 155, 182)
ACCENT = (236, 96, 146)
GOOD = (100, 205, 140)
BAD = (232, 86, 86)

STAT_COLORS = {
    "health": (232, 84, 96),
    "hydration": (80, 200, 220),
    "hygiene": (96, 172, 232),
    "energy": (242, 202, 76),
    "fullness": (242, 146, 66),
    "mood": (202, 116, 232),
}
SPEED = 300
SCALE = 0.42          # characters in the world
BABY_SCALE = 0.55
MOVE_KEYS = (pygame.K_w, pygame.K_a, pygame.K_s, pygame.K_d,
             pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT)


def F(size, bold=True):
    return scenery.font(size, bold)


class Button:
    def __init__(self, rect, label, sub="", color=PANEL, size=19):
        self.rect = pygame.Rect(rect)
        self.label, self.sub, self.color, self.size = label, sub, color, size

    def draw(self, surf, mouse, enabled=True, selected=False):
        hover = self.rect.collidepoint(mouse) and enabled
        col = ACCENT if selected else self.color
        if hover:
            col = shade(col, 1.15)
        if not enabled:
            col = (58, 54, 66)
        scenery.alpha_rect(surf, (0, 0, 0, 70), self.rect.move(0, 3), 12)
        scenery.grad(surf, self.rect, shade(col, 1.1), shade(col, 0.85), 12)
        fg = TEXT if enabled else MUTED
        lbl = F(self.size).render(self.label, True, fg)
        if self.sub:
            surf.blit(lbl, lbl.get_rect(center=(self.rect.centerx, self.rect.centery - 9)))
            sub = F(13, False).render(self.sub, True, shade(fg, 0.8))
            surf.blit(sub, sub.get_rect(center=(self.rect.centerx, self.rect.centery + 12)))
        else:
            surf.blit(lbl, lbl.get_rect(center=self.rect.center))

    def hit(self, pos):
        return self.rect.collidepoint(pos)


@dataclass
class Option:
    label: str
    sub: str
    fn: Callable[[], None] | None  # None = disabled


@dataclass
class Popup:
    title: str
    options: list[Option]
    anchor: pygame.Rect | None = None  # pop-up closes when you walk out of this
    text: str = ""


@dataclass
class ClubGoer:
    partner: Partner
    x: float
    y: float
    phase: float


@dataclass
class Walker:
    x: float = 0
    y: float = 0
    dist: float = 0
    moving: bool = False

    @property
    def frame(self):
        return int(self.dist / 16) % 4 if self.moving else -1


@dataclass
class BabyDraft:
    name: str = ""
    skin: str = "Brown"
    hair: str = "Black"
    onesie: str = "Sky"
    accessory: str = "None"
    extra: dict = field(default_factory=dict)


def wrap(text, font, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        test = f"{cur} {w}".strip()
        if font.size(test)[0] <= width:
            cur = test
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def panel(surf, rect, alpha=215, radius=16):
    rect = pygame.Rect(rect)
    scenery.alpha_rect(surf, (0, 0, 0, 60), rect.move(0, 4), radius)
    scenery.alpha_rect(surf, (22, 18, 30, alpha), rect, radius)


class App(GamesMixin, WorkMixin, WarMixin, FootballMixin, LifeMixin, MissionsMixin, JobGamesMixin, DriveMixin):
    PHONE = pygame.Rect(W - 400, 80, 360, 600)

    def __init__(self, seed=None):
        pygame.init()
        pygame.display.set_caption(f"Brady: {TOWN_NAME}")
        flags = 0 if sys.platform == "emscripten" else pygame.SCALED | pygame.RESIZABLE
        self.screen = pygame.display.set_mode((W, H), flags)
        self.clock = pygame.time.Clock()
        self.seed = seed
        self.char = Character()
        self.scene = "setup"
        self.gs: GameState | None = None
        self.toast, self.toast_color, self.toast_until = "", BAD, 0
        self.running = True
        self.ticks = 0
        self.drag_start: int | None = None
        self.drag_x = 0
        self.draft = BabyDraft()

    # ================================================================ setup
    def setup_buttons(self):
        btns = {}
        for i, kind in enumerate(CHARACTER_TYPES):
            btns[("kind", kind)] = Button((OX + 190 + i * 380, 120, 340, 350), "", color=(40, 34, 52))
        for i, name in enumerate(BODY_COLORS):
            btns[("body", name)] = Button((OX + 300 + i * 108, 492, 98, 38), name)
        for i, name in enumerate(HAIR_COLORS):
            btns[("hair", name)] = Button((OX + 300 + i * 108, 546, 98, 38), name)
        btns[("start",)] = Button((W // 2 - 120, 630, 240, 58), f"Move to {TOWN_NAME}", color=(150, 55, 100))
        btns[("reroll",)] = Button((W - 250, 640, 210, 44), "Re-roll traits", color=(70, 58, 88), size=16)
        return btns

    def backdrop(self):
        scenery.grad(self.screen, (0, 0, W, H), (46, 30, 62), (18, 14, 26))
        for i in range(5):
            scenery.alpha_ellipse(self.screen, (236, 96, 146, 14), (i * 260 - 100, 520 - (i % 2) * 60, 420, 300))

    def draw_setup(self, mouse):
        self.backdrop()
        t = F(54).render("BRADY", True, ACCENT)
        self.screen.blit(t, t.get_rect(center=(W // 2, 44)))
        sub = F(17, False).render(f"Live your life in {TOWN_NAME}: work, love, party, raise a family. "
                                  "Adults only.", True, MUTED)
        self.screen.blit(sub, sub.get_rect(center=(W // 2, 88)))
        for key, b in self.setup_buttons().items():
            if key[0] == "kind":
                b.draw(self.screen, mouse, selected=self.char.kind == key[1])
                look = Character(key[1], self.char.name, self.char.body_color, self.char.hair_color)
                draw_character(self.screen, look, (b.rect.centerx, b.rect.bottom - 44), 0.86, ticks=self.ticks)
                lbl = F(20).render(key[1].capitalize(), True, TEXT)
                self.screen.blit(lbl, lbl.get_rect(center=(b.rect.centerx, b.rect.bottom - 20)))
            elif key[0] == "body":
                b.draw(self.screen, mouse, selected=self.char.body_color == key[1])
            elif key[0] == "hair":
                b.draw(self.screen, mouse, selected=self.char.hair_color == key[1])
            else:
                b.draw(self.screen, mouse)
        for y, txt in ((511, "Skin"), (565, "Hair")):
            t = F(18).render(txt, True, MUTED)
            self.screen.blit(t, t.get_rect(midright=(OX + 285, y)))
        name = F(18).render(f"Name: {self.char.name}_   (type to rename)", True, TEXT)
        self.screen.blit(name, name.get_rect(midleft=(30, 660)))
        if not getattr(self, "traits_draft", None):
            self.traits_draft = traits.roll(random.Random())
        box = pygame.Rect(W - 250, 400, 210, 230)
        panel(self.screen, box, 200, 14)
        self.screen.blit(F(16).render("Your natural gifts", True, ACCENT), (box.x + 12, box.y + 10))
        for i, (k, v) in enumerate(self.traits_draft.items()):
            y = box.y + 40 + i * 30
            self.screen.blit(F(13, False).render(traits.TRAITS[k][0], True, TEXT), (box.x + 12, y))
            scenery.alpha_rect(self.screen, (255, 255, 255, 30), (box.x + 100, y + 4, 96, 10), 5)
            col = GOOD if v >= 7 else (240, 200, 80) if v >= 4 else BAD
            scenery.grad(self.screen, (box.x + 100, y + 4, 96 * v / 10, 10), col, shade(col, 0.8), 5)

    def click_setup(self, pos):
        for key, b in self.setup_buttons().items():
            if not b.hit(pos):
                continue
            if key[0] == "kind":
                self.char.kind = key[1]
            elif key[0] == "body":
                self.char.body_color = key[1]
            elif key[0] == "hair":
                self.char.hair_color = key[1]
            elif key[0] == "start":
                self.start_game()
            elif key[0] == "reroll":
                self.traits_draft = traits.roll(random.Random())

    def key_setup(self, e):
        if e.key == pygame.K_BACKSPACE:
            self.char.name = self.char.name[:-1]
        elif e.key == pygame.K_RETURN:
            self.start_game()
        elif e.unicode and e.unicode.isprintable() and len(self.char.name) < 14:
            self.char.name += e.unicode

    def start_game(self):
        self.char.name = self.char.name.strip() or "Brady"
        self.gs = GameState(character=self.char, rng=random.Random(self.seed),
                            traits=dict(getattr(self, "traits_draft", None) or {}))
        self.gs.say(traits.describe(self.gs))
        self.gs.say(f"Welcome to {TOWN_NAME}, {self.char.name}! Walk with WASD/arrows, P for your phone.")
        self.room = "town"
        self.me = Walker(*BUILDING_BY_KEY["home"].outside_spot)
        self.bb = Walker(self.me.x - 40, self.me.y)
        self.pw = [Walker(self.me.x + 40, self.me.y), Walker(self.me.x + 80, self.me.y)]
        self.goers: list[ClubGoer] = []
        self.drive = None
        self.patrol = None
        self.traffic = None
        self.popup: Popup | None = None
        self.phone_open = False
        self.phone_tab = "swipe"
        self.card: Partner | None = None
        self.scene = "world"

    # ================================================================ baby setup
    def baby_buttons(self):
        btns = {}
        rows = [("skin", list(BODY_COLORS)), ("hair", list(HAIR_COLORS)), ("onesie", list(ONESIE_COLORS)),
                ("accessory", list(BABY_ACCESSORIES))]
        for r, (field_, values) in enumerate(rows):
            for i, v in enumerate(values):
                btns[(field_, v)] = Button((OX + 470 + i * 112, 190 + r * 70, 104, 40), v)
        btns[("done",)] = Button((OX + 610, 600, 240, 56), "Welcome, baby!", color=(150, 55, 100))
        return btns

    def draw_baby_setup(self, mouse):
        self.backdrop()
        t = F(40).render("It's a baby!", True, ACCENT)
        self.screen.blit(t, t.get_rect(center=(W // 2, 50)))
        s = F(17, False).render("Make them yours. They'll follow you everywhere (except the club).", True, MUTED)
        self.screen.blit(s, s.get_rect(center=(W // 2, 92)))
        d = self.draft
        card = pygame.Rect(OX + 60, 140, 360, 460)
        panel(self.screen, card, 180, 24)
        preview = self.preview_baby()
        draw_baby(self.screen, preview, (card.centerx, card.bottom - 90), 2.6, self.ticks)
        nm = F(26).render(d.name or "(type a name)", True, TEXT if d.name else MUTED)
        self.screen.blit(nm, nm.get_rect(center=(card.centerx, card.bottom - 40)))
        for key, b in self.baby_buttons().items():
            if key[0] == "done":
                b.draw(self.screen, mouse, enabled=bool(d.name.strip()))
            else:
                b.draw(self.screen, mouse, selected=getattr(d, key[0]) == key[1])
        for r, label in enumerate(("Skin", "Hair", "Onesie", "Extra")):
            t = F(18).render(label, True, MUTED)
            self.screen.blit(t, t.get_rect(midright=(OX + 455, 210 + r * 70)))
        hint = F(16, False).render("Type the baby's name on your keyboard", True, MUTED)
        self.screen.blit(hint, hint.get_rect(midleft=(OX + 470, 500)))

    def preview_baby(self):
        from .model import Baby
        d = self.draft
        return Baby(name=d.name or "?", skin=d.skin, hair=d.hair, onesie=d.onesie, accessory=d.accessory)

    def click_baby_setup(self, pos):
        for key, b in self.baby_buttons().items():
            if b.hit(pos):
                if key[0] == "done":
                    self.finish_baby()
                else:
                    setattr(self.draft, key[0], key[1])

    def key_baby_setup(self, e):
        d = self.draft
        if e.key == pygame.K_BACKSPACE:
            d.name = d.name[:-1]
        elif e.key == pygame.K_RETURN:
            self.finish_baby()
        elif e.unicode and e.unicode.isprintable() and len(d.name) < 12:
            d.name += e.unicode

    def finish_baby(self):
        d, b = self.draft, self.gs.baby
        if not d.name.strip():
            return
        b.name, b.skin, b.hair, b.onesie, b.accessory = d.name.strip(), d.skin, d.hair, d.onesie, d.accessory
        self.gs.baby_needs_setup = False
        self.gs.say(f"Say hi to {b.name}! Press B any time to feed or cuddle them.")
        self.bb.x, self.bb.y = self.me.x - 40, self.me.y
        self.scene = "world"

    # ================================================================ pet naming
    def draw_pet_name(self, mouse):
        self.backdrop()
        ne = self.name_entry
        t = F(40).render(ne["title"], True, ACCENT)
        self.screen.blit(t, t.get_rect(center=(W // 2, 80)))
        card = pygame.Rect(W // 2 - 200, 140, 400, 330)
        panel(self.screen, card, 180, 24)
        draw_pet(self.screen, ne["kind"], (card.centerx, card.bottom - 70), 2.2, self.ticks, True)
        nm = F(28).render(ne["name"] or "(type a name)", True, TEXT if ne["name"] else MUTED)
        self.screen.blit(nm, nm.get_rect(center=(W // 2, 520)))
        hint = F(16, False).render("Type a name and press Enter (or leave it blank to keep the shop's name)", True, MUTED)
        self.screen.blit(hint, hint.get_rect(center=(W // 2, 560)))
        Button((W // 2 - 110, 610, 220, 56), "Done", color=(150, 55, 100)).draw(self.screen, mouse)

    def finish_pet_name(self):
        name = self.name_entry["name"].strip()
        if name:
            self.gs.pets[-1].name = name
        p = self.gs.pets[-1]
        self.gs.say(f"Welcome home, {p.name}! Press B to feed and play with your pet.")
        i = len(self.gs.pets) - 1
        self.pw[i].x, self.pw[i].y = self.me.x + 40, self.me.y + 8
        self.scene = "world"

    def key_pet_name(self, e):
        ne = self.name_entry
        if e.key == pygame.K_BACKSPACE:
            ne["name"] = ne["name"][:-1]
        elif e.key == pygame.K_RETURN:
            self.finish_pet_name()
        elif e.unicode and e.unicode.isprintable() and len(ne["name"]) < 16:
            ne["name"] += e.unicode

    def click_pet_name(self, pos):
        if pygame.Rect(W // 2 - 110, 610, 220, 56).collidepoint(pos):
            self.finish_pet_name()

    # ================================================================ world: geometry
    def room_size(self):
        return TOWN_SIZE if self.room == "town" else ROOMS[self.room].size

    def solids(self):
        if self.room == "town":
            return town_solids() + [pygame.Rect(r) for r in upgrades.exterior_solids(self.gs)]
        return ROOMS[self.room].solids(self.gs.upgrades)

    def npc_pos(self, n: npcs.Npc):
        if not n.patrol:
            return n.pos
        pts = n.patrol + [n.patrol[0]]
        segs = [math.dist(a, b) for a, b in zip(pts, pts[1:])]
        d = (self.ticks / 1000 * 55) % sum(segs)
        for (a, b), L in zip(zip(pts, pts[1:]), segs):
            if d <= L:
                t = d / L
                return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            d -= L
        return n.pos

    def hotspots(self) -> list[Hotspot]:
        if self.room == "town":
            spots = [Hotspot(f"event:{i}", pygame.Rect(e.x - 70, e.y - 60, 140, 110), e.title)
                     for i, e in enumerate(self.gs.events)]
            for n in npcs.npcs_in("town", self.gs):
                x, y = self.npc_pos(n)
                spots.append(Hotspot(f"talk:{n.key}", pygame.Rect(x - 55, y - 50, 110, 90), n.name))
            fx_, fy_, fr_ = FOUNTAIN
            spots.append(Hotspot("fountain", pygame.Rect(fx_ - fr_ - 50, fy_ - fr_ - 40, 2 * fr_ + 100, 2 * fr_ + 80),
                                 "Fountain"))
            return (spots + self.life_spots() + [Hotspot(f"door:{b.key}", b.door_zone, b.name) for b in BUILDINGS]
                    + self.folk_spots())
        spots = ROOMS[self.room].spots(self.gs.upgrades)
        spots = [Hotspot(f"talk:{n.key}", pygame.Rect(n.pos[0] - 55, n.pos[1] - 50, 110, 90), n.name)
                 for n in npcs.npcs_in(self.room, self.gs) if n.key in ("coach", "brick")] + spots
        if self.room == "home" and self.partner_home():
            x, y = SPOUSE_SPOT
            spots = [Hotspot("partner", pygame.Rect(x - 55, y - 50, 110, 90), "Partner")] + spots
        if self.room == "club":
            spots = [Hotspot(f"goer:{i}", pygame.Rect(g.x - 55, g.y - 55, 110, 110), g.partner.name)
                     for i, g in enumerate(self.goers)] + spots
        return spots

    def uniform(self):
        from . import civic
        return civic.uniform(self.gs) or military.uniform_for(self.gs)

    def partner_home(self):
        """Is your live-in partner at home right now (and not already waiting in bed)?"""
        gs = self.gs
        who = relationships.current(gs)
        if not who or not gs.living_together or (gs.date and gs.date.name == who.name):
            return False
        if relationships.is_npc(who):
            return who in npcs.npcs_in("home", gs)
        return True

    def feet(self):
        return pygame.Rect(self.me.x - 16, self.me.y - 10, 32, 20)

    def move(self, dt):
        if self.room == "town":
            self.update_traffic(dt)
        if self.drive:
            if self.room != "town":
                self.drive = None
            else:
                return self.update_drive(dt)
        keys = pygame.key.get_pressed()
        dx = (keys[pygame.K_d] or keys[pygame.K_RIGHT]) - (keys[pygame.K_a] or keys[pygame.K_LEFT])
        dy = (keys[pygame.K_s] or keys[pygame.K_DOWN]) - (keys[pygame.K_w] or keys[pygame.K_UP])
        d = self.gs.drunk
        if d >= 40 and (dx or dy):                    # stumbling around
            k = (d - 30) / 80
            dx += math.sin(self.ticks / 260) * k
            dy += math.cos(self.ticks / 370) * k * 0.8
        if self.phone_open or not (dx or dy):
            self.me.moving = False
        else:
            self.step(dx, dy, dt)
        self.follow_baby(dt)

    def step(self, dx, dy, dt):
        norm = math.hypot(dx, dy)
        rw, rh = self.room_size()
        wall = 0 if self.room == "town" else 18
        top = 0 if self.room == "town" else 64
        solids = self.solids()
        x0, y0 = self.me.x, self.me.y
        for axis, d in (("x", dx), ("y", dy)):
            if not d:
                continue
            old = (self.me.x, self.me.y)
            if axis == "x":
                self.me.x = max(wall + 16, min(rw - wall - 16, self.me.x + d / norm * SPEED * dt))
            else:
                self.me.y = max(top + 20, min(rh - wall - 10, self.me.y + d / norm * SPEED * dt))
            if self.feet().collidelist(solids) != -1:
                self.me.x, self.me.y = old
        moved = math.hypot(self.me.x - x0, self.me.y - y0)
        self.me.dist += moved
        self.me.moving = moved > 0
        if self.popup and self.popup.anchor and not self.popup.anchor.collidepoint(self.me.x, self.me.y):
            self.popup = None

    def kid_walker(self, i):
        """One walker per kid (they trail behind you in a little line)."""
        if not hasattr(self, "kw"):
            self.kw = []
        while len(self.kw) <= i:
            self.kw.append(Walker(self.me.x - 40 - 34 * len(self.kw), self.me.y + 4))
        return self.kw[i]

    def follow_baby(self, dt):
        followers = []
        out = [k for k in self.gs.kids if not k.in_crib]
        for i, _ in enumerate(out):
            followers.append((self.kid_walker(i), (-38 - i * 34, 4 + (i % 2) * 8)))
        for i, _ in enumerate(self.gs.pets):
            followers.append((self.pw[i], (36 + i * 34, 8 + i * 6)))
        for w, (ox_, oy_) in followers:
            tx, ty = self.me.x + ox_, self.me.y + oy_
            d = math.hypot(tx - w.x, ty - w.y)
            if d > 30:
                step = min(d - 20, SPEED * 0.95 * dt)
                w.x += (tx - w.x) / d * step
                w.y += (ty - w.y) / d * step
                w.dist += step
                w.moving = True
            else:
                w.moving = False

    def current_spot(self) -> Hotspot | None:
        for h in self.hotspots():
            if h.zone.collidepoint(self.me.x, self.me.y):
                return h
        return None

    def warp(self, room, pos=None):
        self.room = room
        self.popup = None
        self.me.x, self.me.y = pos if pos is not None else ROOMS[room].spawn
        self.bb.x, self.bb.y = self.me.x - 40, self.me.y + 4
        for i in range(len(self.gs.kids) if self.gs else 0):
            w = self.kid_walker(i)
            w.x, w.y = self.me.x - 40 - i * 34, self.me.y + 4
        for i, w in enumerate(self.pw):
            w.x, w.y = self.me.x + 40 + i * 34, self.me.y + 8
        if room == "club":
            rng = self.gs.rng
            anat = None if self.gs.show_me == "everyone" else self.gs.show_me
            self.goers = [ClubGoer(Partner.random(rng, anat), rng.randint(460, 800), rng.randint(270, 500),
                                   rng.random() * 6) for _ in range(rng.randint(3, 4))]

    # ================================================================ choices
    def do(self, fn, *args, then=None):
        def run():
            err = fn(self.gs, *args)
            if err:
                self.show_toast(err)
            elif then:
                then()
            self.after_action()
        return run

    def after_action(self):
        if self.gs.blackout:
            self.gs.blackout = False
            self.popup = None
            self.warp("home")
        if self.gs.game_over:
            self.scene = "over"
        elif self.gs.baby_needs_setup:
            b = self.gs.baby
            self.draft = BabyDraft(skin=b.skin, hair=b.hair)
            self.popup = None
            self.scene = "baby_setup"

    def talk(self, key):
        gs = self.gs
        n = npcs.NPC_BY_KEY[key]
        line = npcs.pick_line(gs, n)
        spot = self.current_spot()

        def answer(reply):
            def run():
                npcs.respond(gs, n, line, reply)
                self.popup = None
                self.after_action()
            return run

        def romance(fn):
            def run():
                self.popup = None
                self.do(fn, n)()
            return run

        opts = [Option(r.text, "", answer(r)) for r in line.replies]
        aff = npcs.affection(gs, n)
        opts.append(Option("Flirt", "Charm check" if not n.decline else "Worth a shot?", romance(npcs.flirt)))
        if not n.decline and aff >= 35:
            opts.append(Option("Ask on a date", "$25 · +Affection", romance(npcs.go_on_date)))
        if not n.decline and aff >= 65:
            opts.append(Option("Come over to my place?", "Meet at your bed, any time of day", romance(npcs.invite_home)))
        if any(v > 0 for v in gs.gifts.values()):
            opts.append(Option("Give a gift", ", ".join(k for k, v in gs.gifts.items() if v > 0),
                               lambda: self.gift_menu(n)))
        if not n.decline and aff >= 65 and not gs.partner_key:
            word = "boyfriend" if n.look.kind == "penis" else "girlfriend"
            opts.append(Option(f"Be my {word}?", "Make it official", romance(relationships.ask_out)))
        if relationships.is_partner(gs, n) and gs.relationship == "dating":
            opts.append(Option("Propose", "On one knee" if gs.has_ring else "Buy a ring at Rock Solid first",
                               romance(relationships.propose) if gs.has_ring else None))
        if relationships.can_move_in(gs, n):
            opts.append(Option("Move in with me?", "Split the rent, share a bed", romance(relationships.move_in)))
        status = "" if n.decline else f" · {npcs.stage(gs, n)} {aff}/100"
        self.popup = Popup(f"{n.name}{status}", opts, anchor=spot.zone if spot else None,
                           text=f"\"{npcs.say(line.text, gs)}\"")

    def gift_menu(self, n):
        gs = self.gs
        spot = self.current_spot()

        def give(g):
            def run():
                self.popup = None
                self.do(relationships.give_gift, n, g)()
            return run

        self.popup = Popup(f"Give {n.name.split()[0]} a gift", [
            Option(f"{g} (x{c})", f"+{relationships.GIFTS[g][1]} affection", give(g))
            for g, c in gs.gifts.items() if c > 0], anchor=spot.zone if spot else None)

    def chat_option(self, spot):
        if not spot.npc:
            return []
        n = npcs.NPC_BY_KEY[spot.npc]
        return [Option(f"Chat with {n.name.split()[-1]}", n.role, lambda: self.talk(n.key))]

    def job_options(self, place):
        gs = self.gs
        out = []
        for job in jobs.JOBS.values():
            if job.place != place:
                continue
            if gs.job == job.key:
                hours = "/".join(("Morn", "Aft", "Eve", "Night")[s] for s in job.slots)
                ok = gs.slot in job.slots
                from . import civic
                title = (f"{military.rank_title(gs)}, {job.title}" if job.key in military.MILITARY_JOBS
                         else civic.rank_title(gs) if job.key in civic.JOB_DEPT else job.title)
                out.append(Option(f"Work a shift (~${jobs.pay_for(gs)})", f"{title} · {hours} · {jobs.pension_status(gs)}",
                                  self.begin_shift if ok else None))
                weekly = jobs.pension_for(gs, jobs.employer(job.key))
                if weekly:
                    out.append(Option("Retire with your pension", f"${weekly}/week for life · leaves this job",
                                      self.do(jobs.retire)))
            else:
                need = f" · needs charm {job.min_charm}" if job.min_charm else ""
                if job.key in military.SPECIAL:
                    miss = military.special_missing(gs, job.key)
                    need = " · QUALIFIED!" if not miss else " · needs " + ", ".join(m.split(" (")[0] for m in miss)
                elif job.degree == "any":
                    need = " · needs a degree" + (" (have one!)" if gs.degrees else "")
                elif job.degree:
                    need = f" · needs {job.degree} degree" + (" (you have it!)" if job.degree in gs.degrees else "")
                out.append(Option(f"Apply: {job.title}", f"${job.pay}/shift · {job.perk}{need}",
                                  self.do(jobs.apply, job.key)))
        return out

    def begin_shift(self):
        gs = self.gs
        err = jobs.can_work(gs)
        if err:
            return self.show_toast(err)
        game = jobs.JOBS[gs.job].minigame
        if game.startswith("patrol:"):
            return self.start_patrol(game[7:])
        if game.startswith("daily:"):
            from . import civic
            game = civic.duty_today(gs, game[6:])
        if game.startswith("mission:"):
            self.start_mission(game[8:], practice=True, shift=True)
        elif game:
            self.start_shift(game)
        else:
            self.do(jobs.work)()

    def frisky(self, p, place):
        gs, A = self.gs, actions
        n = gs.condoms

        def cuddle(g):
            g.say(f"You and {p.name} cuddle and talk till late. Cute.")
            g.adjust(mood=8)
            npc = npcs.npc_for(p.name)
            if npc:
                npcs.change_affection(g, npc, 6)
            g.date = None
            g.advance()

        then = lambda: self.afterglow(p)  # noqa: E731
        opts = [Option("Use a condom", f"{n} left", self.do(A.hook_up, p, "condom", then=then) if n else None),
                Option("No condom", "Risky...", self.ask_finish)]
        who = self.who(p)
        if any(v > 0 for v in gs.gifts.values()):
            opts.append(Option("Give a gift first", ", ".join(k for k, v in gs.gifts.items() if v > 0),
                               lambda: self.gift_menu(who)))
        if relationships.is_partner(gs, who) and gs.relationship == "dating":
            opts.append(Option("Propose", "On one knee" if gs.has_ring else "Buy a ring at Rock Solid first",
                               self.do(relationships.propose, who) if gs.has_ring else None))
        if relationships.can_move_in(gs, who):
            opts.append(Option("Ask them to move in", "Split the rent, share a bed",
                               self.do(relationships.move_in, who)))
        if actions.third_candidates(gs, p):
            opts.append(Option("Invite a third person", "One of your Spark matches", lambda: self.pick_third(p)))
        if place == "home" and "hottub" in gs.upgrades:
            def tub(g):
                g.adjust(mood=18, energy=8)
                npc = npcs.npc_for(p.name)
                if npc:
                    npcs.change_affection(g, npc, 8)
                g.say(f"You and {p.name} soak in the hot tub. Bubbles. Candles. Wow.")
            opts.append(Option("Hot tub first", "Set the mood", self.do(tub)))
        opts.append(Option("Just cuddle", "Call it a night", self.do(cuddle)))
        return Popup(f"Get frisky with {p.name}?", opts)

    def who(self, p):
        """A date's Partner record, or the town resident behind it."""
        return npcs.npc_for(p.name) or p

    def afterglow(self, p):
        """Right after hooking up: a chance to make it official."""
        gs = self.gs
        who = self.who(p)
        if gs.game_over or gs.baby_needs_setup:
            return
        self.glow_with = p
        if relationships.is_partner(gs, who):
            self.popup = Popup("Afterglow", [Option("Snuggle", "Perfect night", self.close_after(lambda: None))],
                               text=f"You and your {relationships.title(who, gs.relationship)} {who.name} lie "
                                    "tangled in the sheets, grinning.")
            return
        opts = []
        if relationships.can_ask(gs, who):
            word = relationships.ask_word(who)
            opts.append(Option(f"Ask {who.name.split()[0]} to be your {word}", "Make it official?",
                               self.close_after(self.do(relationships.ask_after_hookup, who))))
        opts.append(Option("Just enjoy the moment", "Keep it casual", self.close_after(lambda: None)))
        note = "" if relationships.can_ask(gs, who) else " (You're already seeing someone. Careful...)"
        self.popup = Popup("Afterglow", opts, text=f"{who.name} is lying next to you, smiling at the ceiling.{note}")

    def open_stocks(self):
        self.popup = None
        self.phone_open, self.phone_tab = True, "stocks"

    def draw_ticker(self, ox, oy):
        gs, s = self.gs, self.screen
        r = pygame.Rect(150 - ox, 80 - oy, 800, 96)
        syms = list(stocks.STOCKS)
        for i, sym in enumerate(syms):
            col_x = r.x + 16 + (i % 5) * 158
            row_y = r.y + 12 + (i // 5) * 42
            ch = stocks.change_pct(gs, sym)
            col = GOOD if ch >= 0 else BAD
            s.blit(F(15).render(sym, True, (255, 220, 90)), (col_x, row_y))
            s.blit(F(15).render(f"{gs.prices[sym]:.2f}", True, (240, 240, 240)), (col_x + 50, row_y))
            s.blit(F(12).render(f"{'+' if ch >= 0 else ''}{ch * 100:.1f}%", True, col), (col_x + 50, row_y + 18))

    def football_popup(self, key, spot):
        gs = self.gs
        live = football.game_on(gs)
        if key == "fb_stands":
            opts = []
            if live:
                t = football.TEAMS[live]
                opts.append(Option(f"Watch {t['short']} vs {football.opponent(gs, live)}", f"${football.TICKET} · live now",
                                   lambda: self.watch_football(live)))
            for lg, t in football.TEAMS.items():
                last = gs.football_last.get(lg, "no games yet")
                opts.append(Option(t["name"], f"{t['day']}s · {football.record(gs, lg)} · last: {last}", None))
            return Popup("Genitopia Bowl stands", opts, text="Games kick off in the afternoon.")
        if key == "fb_field":
            opts = []
            role = gs.football_role
            if role and live == role and gs.football_played_day != gs.day:
                opts.append(Option("Kick in today's game!", f"vs {football.opponent(gs, role)}",
                                   lambda: self.start_kick(role)))
            elif role:
                nd = football.next_game_day(gs, role)
                opts.append(Option("Next game", f"Day {nd}, afternoon ({football.TEAMS[role]['day']})", None))
            opts.append(Option("Practice field goals", "Free · 4 kicks", lambda: self.start_kick(None)))
            return Popup("Kicking tee", opts)
        opts = [Option("Walk on to the GU Fighting Sperm", "College kicker · students only", self.do(football.walk_on)),
                Option("Try out for the Tight Ends", f"Pro kicker · ${football.PRO_PAY}/game · made {gs.fg_made}/4 college FGs",
                       self.do(football.tryout))]
        return Popup("Coach Bubba", opts + self.chat_option(spot),
                     text=f"Your role: {gs.football_role or 'fan'}")

    def watch_football(self, league):
        gs = self.gs
        if gs.money < football.TICKET:
            return self.show_toast(f"Tickets are ${football.TICKET}.")
        gs.money -= football.TICKET
        self.start_fbwatch(league)

    def class_popup(self, spot):
        gs = self.gs
        if not gs.major:
            opts = [Option(f"Enroll: {m}", f"${university.TUITION} · {blurb} → {job}",
                           self.do(university.enroll, m) if m not in gs.degrees else None)
                    for m, (blurb, job) in university.MAJORS.items()]
        else:
            err = university.can_attend(gs)
            opts = [Option(f"Attend {gs.major} class", f"{gs.credits}/{university.CREDITS_TO_GRADUATE} credits · pop quiz!",
                           self.pop_quiz if not err else None)]
        text = f"Degrees: {', '.join(gs.degrees)}" if gs.degrees else "Graduate to unlock better jobs."
        text += f"  ·  {traits.progress(gs, 'smarts')}"
        return Popup("Genitopia University", opts + self.train_options("tutor", "study") + self.chat_option(spot),
                     text=text)

    def train_options(self, *keys):
        gs = self.gs
        out = []
        for k in keys:
            label, price, energy, gains, blurb = traits.SESSIONS[k]
            what = ", ".join(f"+{traits.TRAITS[t][0].lower()}" for t in gains)
            cost = "Free" if not price or (gs.job == "trainer" and k in ("lift", "cardio", "sprints")) else f"${price}"
            out.append(Option(label, f"{cost} · {what} · {blurb}", self.do(traits.do_session, k)))
        return out

    def traits_popup(self):
        gs = self.gs
        lines = "  ·  ".join(traits.progress(gs, k) for k in traits.TRAITS)
        self.popup = Popup("Your traits", [Option("Close", "Train at the gym, university, boutique, bar, cage...",
                                                  self.close_after(lambda: None))],
                           anchor=pygame.Rect(self.me.x - 80, self.me.y - 80, 160, 160), text=lines)

    def pop_quiz(self):
        gs = self.gs
        err = university.can_attend(gs)
        if err:
            return self.show_toast(err)
        q, answers, right = university.quiz_for(gs)
        spot = self.current_spot()

        def answer(i):
            def run():
                self.popup = None
                self.do(university.attend, i == right)()
            return run

        self.popup = Popup("Pop quiz!", [Option(a, "", answer(i)) for i, a in enumerate(answers)],
                           anchor=spot.zone if spot else None, text=f"Professor Fallopia: \"{q}\"")

    def partner_popup(self):
        gs = self.gs
        who = relationships.current(gs)
        if not who:
            return None
        word = relationships.title(who, gs.relationship)

        def kiss(g):
            relationships.change(g, who, 3)
            relationships.chat_with_partner(g, who)
            g.adjust(mood=6)
            g.say(f"You kiss your {word} {who.name}. They smile into it.")

        def couch(g):
            relationships.change(g, who, 5)
            relationships.chat_with_partner(g, who)
            relationships.fulfill(g, "cuddle")
            g.adjust(mood=12, energy=5)
            g.say(f"You and {who.name} cuddle on the couch and argue about what to watch.")
            g.advance()

        def bed():
            gs.date, gs.date_place = texting.rel_partner(gs, who), "home"
            self.popup = None
            self.show_toast(f"{who.name} heads to the bedroom. Meet them at your bed.", GOOD)

        R = relationships
        h = gs.rel_health
        text = f"Relationship: {R.health_label(h)} ({int(h)}/100)"
        if gs.quarrel:
            text += f" · You're fighting about {R.QUARREL_SHORT[gs.quarrel]}."
            opts = [Option("Apologize", "+Relationship, swallow your pride", self.do(R.make_up, "apologize")),
                    Option("Talk it through", "Could fix it for good... or make it worse", self.do(R.make_up, "talk")),
                    Option("Give them space", "Cools off, fixes nothing", self.do(R.make_up, "space"))]
        else:
            if gs.wish and gs.wish_day == gs.day:
                text += f" · They'd love: {R.WISHES[gs.wish][0].lower()}."
            opts = [Option("Kiss", "+Mood", self.do(kiss)),
                    Option("Cuddle on the couch", "+Mood, +Energy", self.do(couch)),
                    Option("Talk about your day", "+Relationship · once a day",
                           self.do(R.talk_about_day) if gs.talk_day != gs.day else None),
                    Option("Cook dinner together", "Uses a meal kit or $8 · +Relationship", self.do(R.cook_together)),
                    Option("Do the chores together", "+Relationship · once a day",
                           self.do(R.chores_together) if gs.chores_day != gs.day else None),
                    Option(f"Date night out (${R.DATE_NIGHT_PRICE})", "Evenings · +Relationship, +Mood",
                           self.do(R.date_night) if gs.slot in (2, 3) and gs.date_night_day != gs.day else None),
                    Option("Go to bed together", "Meet at your bed", bed)]
        if relationships.is_npc(who):
            opts.append(Option("Chat", who.role, lambda: self.talk(who.key)))
        return Popup(f"Your {word} {who.name}", opts, text=text)

    def pick_third(self, a):
        gs = self.gs
        spot = self.current_spot()

        def ask(b):
            def run():
                self.popup = None
                if not actions.threesome_consent(gs, a, b):
                    gs.say(f"You text {b.name}. {b.name}: \"lol... flattered, but no thanks.\" {a.name} shrugs.")
                    gs.adjust(mood=-4)
                    return
                gs.say(f"{b.name} shows up ten minutes later with a bottle of wine. {a.name} is grinning.")
                n = gs.condoms
                self.popup = Popup(f"You, {a.name} and {b.name}", [
                    Option("Condoms for everyone", f"needs 2 · you have {n}",
                           self.close_after(self.do(actions.threesome, a, b, "condom")) if n >= 2 else None),
                    Option("No condoms", "Double the risk", self.close_after(self.do(actions.threesome, a, b, "none"))),
                    Option("Actually, never mind", "Awkward...", self.close_after(lambda: None)),
                ], anchor=spot.zone if spot else None)
            return run

        self.popup = Popup(f"Invite someone to join you and {a.name}?", [
            Option(b.name, f"{b.label}, {b.age} · {b.vibe}", ask(b)) for b in actions.third_candidates(gs, a)],
            anchor=spot.zone if spot else None, text="Both of them have to be into it.")

    def watch_live(self):
        gs = self.gs
        if gs.job != "concessions":
            if gs.money < baseball.TICKET:
                return self.show_toast(f"Tickets are ${baseball.TICKET}.")
            gs.money -= baseball.TICKET
        self.start_watch("stadium")

    def sportsbook_popup(self):
        gs = self.gs
        odds = casino.sports_odds(gs)
        day = baseball.next_game_day(gs)
        opp = baseball.opponent_on(day)
        picks = [("ballers", "Ballers to win"), ("opp", f"{opp} to win"), ("over", "Over 8.5 runs"), ("under", "Under 8.5 runs")]
        fb_opts = []
        for lg, t in football.TEAMS.items():
            fday = football.next_game_day(gs, lg)
            fb_opts.append(Option(f"{t['short']} to win (day {fday})", "pays 1.9x",
                                  lambda lg=lg, t=t: self.fb_bet_amounts(lg, "home", t["name"])))
        mine = [f"${b.amount} {b.kind} (day {b.game_day})" for b in gs.bets]
        return Popup(f"Sportsbook · next game day {day}", [
            Option(label, f"pays {odds[k]}x your bet", lambda k=k, label=label: self.bet_amounts(k, label))
            for k, label in picks] + fb_opts, text="Your open bets: " + (", ".join(mine) if mine else "none"))

    def fb_bet_amounts(self, league, kind, label):
        spot = self.current_spot()
        self.popup = Popup(f"Bet on: {label}", [
            Option(f"${a}", "", self.close_after(self.do(casino.place_football_bet, league, kind, a)))
            for a in casino.SPORTS_AMOUNTS], anchor=spot.zone if spot else None)

    def bet_amounts(self, kind, label):
        spot = self.current_spot()
        self.popup = Popup(f"Bet on: {label}", [
            Option(f"${a}", "", self.close_after(self.do(casino.place_bet, kind, a))) for a in casino.SPORTS_AMOUNTS],
            anchor=spot.zone if spot else None)

    def options_for(self, spot: Hotspot) -> Popup | None:
        gs, key, A = self.gs, spot.key, actions
        if key.startswith("talk:"):
            n = npcs.NPC_BY_KEY[key[5:]]
            sub = n.role if n.decline else f"{n.role} · {npcs.stage(gs, n)}"
            return Popup(n.name, [Option("Talk", sub, lambda: self.talk(n.key))])
        if key.startswith("event:"):
            ev = gs.events[int(key[6:])]
            opts = [Option(o.label, o.sub, self.do(o.fn) if o.fn else None) for o in events.options(gs, ev)]
            return Popup(ev.title, opts, text=events.intro(ev))
        if key.startswith("door:"):
            b = BUILDING_BY_KEY[key[5:]]
            if b.key == "club" and not gs.is_night_time:
                return Popup(b.name, [Option("Closed", "Opens in the evening", None)])
            if b.key == "club" and gs.baby_with_you:
                return Popup(b.name, [Option("Bouncer: \"No babies!\"", "Leave the baby in the crib at home", None)])
            if b.key in ("office", "diner", "pharmacy", "studio", "hardware", "grocery", "dealer",
                         "barber") and gs.time_name == "Night":
                return Popup(b.name, [Option("Closed", "Come back in the morning", None)])
            if b.key == "casino" and gs.slot == 0:
                return Popup(b.name, [Option("Closed", "Opens in the afternoon", None)])
            if b.key == "home" and gs.home_lot:
                lot = bushes.LOT_BY_KEY[gs.home_lot]
                return Popup("Your old place", [Option("Someone else lives here now",
                                                        f"Your home is {lot.name} in The Bushes", None)])
            if b.key == "apartments" and not (gs.date and gs.date_place == "apartments"):
                return Popup(b.name, [Option("Locked", "Nobody's expecting you. Text a match.", None)])
            sub = ""
            if b.key == "apartments":
                sub = f"{gs.date.name} is waiting"
            elif b.key == "home" and gs.date and gs.date_place == "home":
                sub = f"{gs.date.name} is waiting in your bedroom"
            elif b.key == "clinic" and gs.in_labor:
                sub = "Labor! Hurry!"
            elif b.key == "ballpark":
                sub = f"Game tonight vs the {baseball.opponent(gs)}!" if baseball.is_game_day(gs) else f"Ballers {baseball.record(gs)}"
            return Popup(b.name, [Option("Go inside", sub, lambda: self.warp(b.key))])
        if key in ("pd_desk", "fd_desk", "pd_academy", "fd_academy"):
            return self.civic_popup(key, spot)
        if key == "bushes_bus":
            return self.bus_popup(-1)
        if key.startswith("folk:"):
            return self.folk_popup(int(key[5:]))
        if key.startswith("bus:"):
            return self.bus_popup(int(key[4:]))
        if key == "pier":
            return self.pier_popup()
        if key == "bait":
            return self.bait_popup()
        if key == "grocery":
            return self.grocery_popup(spot)
        if key == "fishmonger":
            return self.fishmonger_popup()
        if key == "dealer":
            return self.dealer_popup(spot)
        if key.startswith("showcar:"):
            return self.showcar_popup(key[8:])
        if key == "snack":
            return self.kitchen_popup("Fridge", False)
        if key == "cook":
            return self.kitchen_popup("Chef's kitchen", True)
        if key in ("navy_recruit", "helm", "periscope", "navyjet"):
            return self.navy_popup(key, spot)
        if key == "exit":
            if self.room == "home" and gs.home_lot:
                lot = bushes.LOT_BY_KEY[gs.home_lot]
                return Popup("Exit", [Option("Leave", "Out to The Bushes",
                                             lambda: self.warp("bushes", bushes.door_pos(lot)))])
            if self.room == "kidhome":
                kid = family.find(gs, getattr(self, "visit_kid", ""))
                pos = bushes.door_pos(bushes.LOT_BY_KEY[kid.lot]) if kid and kid.lot else None
                return Popup("Exit", [Option("Say goodbye", "Back out to The Bushes",
                                             lambda: self.warp("bushes", pos))])
            b = BUILDING_BY_KEY[self.room]
            return Popup("Exit", [Option("Leave", f"Back to {TOWN_NAME}", lambda: self.warp("town", b.outside_spot))])
        if key.startswith("lot:"):
            return self.lot_popup(key[4:])
        if key.startswith("kid:"):
            return self.kidhome_popup(key[4:])
        simple = {
            "mirror": ("Mirror", "Check yourself out", "See your charm", A.mirror),
            "snack": ("Fridge", "Grab a snack", f"${A.SNACK_PRICE} · +20 fullness", A.snack),
            "shower": ("Bathroom", "Take a shower", "Hygiene to 100", A.shower),
            "pee": ("Bathroom", "Use the toilet", "", A.pee),
            "dance": ("Dance floor", "Dance", "+Mood, sweaty", A.dance),
            "cook": ("Chef's kitchen", "Cook a meal", "$4 · +45 fullness", upgrades.cook),
            "tv": ("Giant TV", "Watch TV", "Something trashy", upgrades.watch_tv),
            "gym": ("Home gym", "Work out", "+Fitness (charm), sweaty", upgrades.workout),
            "hottub": ("Hot tub", "Soak", "+Mood, +Energy", upgrades.hot_tub),
        }
        if key == "tv" and baseball.game_on(gs) and not gs.played_today and not gs.utilities_off:
            return Popup("Giant TV", [Option("Watch the Ballers game LIVE", f"vs the {baseball.opponent(gs)}",
                                             lambda: self.start_watch("tv")),
                                      Option("Watch something else", "Something trashy", self.do(upgrades.watch_tv))])
        if key in simple:
            title, label, sub, fn = simple[key]
            return Popup(title, [Option(label, sub, self.do(fn))])
        if key == "sleep":
            if gs.date and gs.date_place == "home":
                return self.frisky(gs.date, "home")
            return Popup("Your bed", [Option("Sleep", "Skip to morning, full energy", self.do(A.sleep))])
        if key == "work":
            return Popup("Your desk", self.job_options("office"))
        if key == "bar":
            return Popup("Bar", [Option("Order a drink", f"${A.DRINK_PRICE} · +Mood · gets you tipsy", self.do(A.drink)),
                                 Option("Round of shots", f"${A.SHOTS_PRICE} · WOOO · gets you drunk fast", self.do(A.shots)),
                                 *self.train_options("darts"),
                                 *self.job_options("club"), *self.chat_option(spot)])
        if key == "eat":
            opts = [Option("Burger meal", f"${A.MEAL_PRICE} · +45 fullness · junk food", self.do(A.eat)),
                    Option("Garden salad", f"${A.SALAD_PRICE} · +30 fullness · healthy", self.do(A.salad)),
                    Option("Soda", "$3 · +Hydration", self.do(A.soda))]
            if gs.craving:
                who = "you" if gs.is_carrier else gs.conception.partner if gs.conception else "you"
                opts.insert(0, Option(f"Craving: {gs.craving}", f"${A.MEAL_PRICE} · for {who}",
                                      self.do(A.satisfy_craving)))
            return Popup("Bean's Diner", opts + self.job_options("diner") + self.chat_option(spot))
        if key == "crib":
            if not gs.kids:
                return Popup("Crib", [Option("An empty crib", "Waiting for a little one...", None)])
            opts = []
            for kid in gs.kids:
                where = "their room" if kid.stage >= 3 else "the crib"
                label = f"Bring {kid.name} along" if kid.in_crib else f"Put {kid.name} in {where}"
                sub = "They'll come with you" if kid.in_crib else "Safe at home (they still need care!)"

                def toggle(kid=kid):
                    gs.baby = kid
                    self.do(A.crib_baby)()
                opts.append(Option(label, sub, toggle))
            if any(k.in_crib for k in gs.kids):
                done = all(k.sitter_day == gs.day for k in gs.kids if k.in_crib)
                opts.append(Option("Hire a babysitter for today", f"${baby.sitter_price(gs)} · watches everyone at home",
                                   self.do(baby.hire_sitter) if not done else None))
            return Popup("The kids' room" if len(gs.kids) > 1 else "Crib", opts,
                         text=" | ".join(self.kid_line(k) for k in gs.kids))
        if key == "pharmacy":
            opts = [Option(f"Condoms x{A.CONDOM_PACK_SIZE}", f"${A.CONDOM_PACK_PRICE}", self.do(A.buy_condoms)),
                    Option("Pregnancy test", f"${A.TEST_PRICE}", self.do(A.pregnancy_test)),
                    Option("Morning-after pill", f"${A.PILL_PRICE} · best within a day", self.do(A.morning_after_pill)),
                    Option("Baby formula x2", f"${A.FORMULA_PRICE} · you have {gs.formula}", self.do(A.buy_formula)),
                    Option(f"Diapers x{baby.DIAPERS_PACK}", f"${baby.DIAPERS_PRICE} · you have {gs.diapers}",
                           self.do(baby.buy_diapers))]
            if gs.character.kind == "vagina":
                opts += [Option("Pads & tampons x6", f"${A.SUPPLIES_PRICE} · you have {gs.period_supplies}",
                                self.do(A.buy_supplies)),
                         Option("Painkillers x3", f"${A.PAINKILLER_PRICE} · for cramps", self.do(A.buy_painkillers))]
            return Popup("Pharmacy", opts + self.job_options("pharmacy") + self.chat_option(spot))
        if key == "trade":
            return Popup("Genitopia Exchange", [
                Option("Trade stocks", f"Portfolio ${gs.portfolio_value():.0f}", self.open_stocks),
                *self.job_options("exchange"), *self.chat_option(spot)],
                text=gs.news[-1] if gs.news else "Markets are open. Prices move every few hours.")
        if key == "sink":
            return Popup("Bathroom sink", [Option("Drink water", "Free · +Hydration", self.do(A.drink_water))])
        if key == "fountain":
            return Popup("Genitopia Square fountain", [Option("Drink from the fountain", "Free · +Hydration",
                                                              self.do(A.fountain_drink))])
        if key in ("fb_stands", "fb_field", "fb_sideline"):
            return self.football_popup(key, spot)
        if key == "recruit":
            orders = gs.deploy_orders_day > 0
            opts = self.job_options("base")
            if military.in_military(gs) and not military.in_navy(gs):
                opts.insert(0, Option("REPORT FOR DEPLOYMENT" if orders else "Volunteer for deployment",
                                      "3 combat missions · $300 + medals" if not orders else "Your unit ships out now",
                                      self.start_deployment))
            medals = military.medal_summary(gs)
            info = []
            if military.branch(gs):
                br = military.branch(gs)
                nxt = military.next_rank(gs)
                info.append(f"Rank: {military.rank_title(gs)} ({gs.service.get(br, 0)} service pts"
                            + (f", {nxt[1]} for {nxt[0]})" if nxt else ", top rank!)"))
            if medals:
                info.append("Medals: " + medals)
            return Popup("Fort Genitopia recruiting", opts + self.chat_option(spot), text="  ·  ".join(info))
        if key == "range":
            if gs.job == "soldier":
                return Popup("Shooting range", self.job_options("base")[:1])
            return Popup("Shooting range", [Option("Target practice", "Free · just for fun", lambda: self.start_shift("range"))])
        if key == "jet":
            if gs.job == "pilot":
                return Popup("Fighter jet", [o for o in self.job_options("base") if o.label.startswith("Work")]
                             + self.chat_option(spot))
            return Popup("Fighter jet", [Option("Try the flight simulator", "Free practice",
                                                lambda: self.start_shift("flight")), *self.chat_option(spot)])
        if key == "class":
            return self.class_popup(spot)
        if key == "partner":
            return self.partner_popup()
        if key == "slots":
            return Popup("Slot machines", [Option("Play the slots", "$5 or $25 a spin", lambda: self.start_casino("slots"))])
        if key == "blackjack":
            return Popup("Blackjack", [Option("Sit down at Lucky's table", "$10 / $25 / $50 hands",
                                              lambda: self.start_casino("blackjack")),
                                       *self.job_options("casino"), *self.chat_option(spot)])
        if key == "roulette":
            return Popup("Roulette", [Option("Play roulette", "Red, black, odd, even, green 0...",
                                             lambda: self.start_casino("roulette"))])
        if key == "sportsbook":
            return self.sportsbook_popup()
        if key == "jeweler":
            return Popup("Rock Solid Jewelers", [
                Option("Engagement ring", f"${relationships.RING_PRICE} · for proposing" if not gs.has_ring else "You have one",
                       self.do(relationships.buy_ring) if not gs.has_ring else None),
                Option("Necklace (gift)", f"${relationships.GIFTS['Necklace'][0]} · +25 affection",
                       self.do(relationships.buy_gift, "Necklace")),
                *self.chat_option(spot)])
        if key == "florist":
            return Popup("Petal Pushers", [
                Option(f"{g} (gift)", f"${p} · +{a} affection", self.do(relationships.buy_gift, g))
                for g, (p, a, shop) in relationships.GIFTS.items() if shop == "florist"] + self.chat_option(spot))
        if key == "petshop":
            opts = [Option(f"Adopt: pet {k}", f"${p} · {blurb}", lambda k=k: self.adopt_pet(k))
                    for k, (p, blurb) in pets.PET_KINDS.items()]
            opts.append(Option("Pet food x3", f"${pets.FOOD_PRICE} · you have {gs.pet_food}", self.do(pets.buy_food)))
            return Popup("Nuts & Eggs pet shop", opts + self.chat_option(spot))
        if key == "boutique":
            opts = []
            for k, (label, charm, price) in shops.ACCESSORIES.items():
                if k in gs.wardrobe:
                    sub = "Wearing · click to take off" if gs.wearing == k else f"Owned · +{charm} charm"
                    opts.append(Option(("Take off " if gs.wearing == k else "Wear ") + label, sub,
                                       self.do(shops.buy_or_wear, k)))
                else:
                    opts.append(Option(label, f"${price} · +{charm} charm", self.do(shops.buy_or_wear, k)))
            return Popup("Birthday Suits boutique", opts + self.train_options("facial") + self.chat_option(spot))
        if key == "chapel":
            partner = relationships.current(gs)
            if gs.relationship == "engaged" and partner:
                opts = [Option(f"Marry {partner.name}!", f"${relationships.WEDDING_PRICE} · the big day",
                               self.do(relationships.wedding))]
            elif gs.relationship == "married":
                opts = [Option("You're married!", f"to {partner.name}" if partner else "", None)]
            else:
                opts = [Option("Get married", "Get engaged first: date, go steady, buy a ring, propose", None)]
            return Popup("Genitopia Chapel", opts + self.chat_option(spot))
        if key in ("workout", "workout2"):
            sub = "Free (you work here)" if gs.job == "trainer" else f"${shops.GYM_PRICE} day pass"
            return Popup("Pump House Gym", [Option("Work out", f"{sub} · +Fitness, +strength", self.do(shops.gym_workout)),
                                            *self.train_options("lift", "cardio", "sprints"),
                                            *self.job_options("gym")],
                         text="  ·  ".join(traits.progress(gs, k) for k in ("power", "athletic", "speed")))
        if key == "clinic":
            opts = []
            if gs.in_labor:
                opts.append(Option("Deliver the baby!", "Free at Genitopia General", self.do(A.deliver_at_clinic)))
            elif gs.conception and gs.conception.revealed and gs.is_carrier:
                opts.append(Option("Prenatal checkup", f"${A.CHECKUP_PRICE} · +Health", self.do(A.prenatal_checkup)))
                opts.append(Option("Talk about ending the pregnancy", "Private and judgement-free",
                                   self.pregnancy_options))
            for kid in gs.kids:
                gs.baby = kid
                due = baby.checkup_due(gs)

                def check(kid=kid):
                    gs.baby = kid
                    self.do(baby.checkup)()
                opts.append(Option(f"Checkup for {kid.name}", ("Free (you work here)" if gs.job == "nurse" else
                                   f"${baby.CHECKUP_PRICE}") + (" · SICK" if kid.sick else "")
                                   + (" · overdue!" if due < 0 else f" · due in {due}d" if due else " · due today"),
                                   check))
            opts.append(Option("STI test & treatment", f"${A.CLINIC_PRICE}", self.do(A.clinic)))
            return Popup("Dr. Ova", opts + self.job_options("clinic") + self.chat_option(spot))
        if key == "studio":
            return Popup("Piercings", [
                Option(piercing_label(n, gs.character.kind), f"${A.piercing_price(gs, n)} · +{c} charm",
                       self.do(A.get_piercing, n) if n not in gs.piercings else None)
                for n, (_, c) in PIERCINGS.items()] + self.job_options("studio") + self.chat_option(spot))
        if key == "hardware":
            def catalog(title, items):
                def run():
                    self.popup = Popup(title, [
                        Option(u.name, f"${u.price:,} · {u.blurb}" if u.key not in gs.upgrades else "Owned",
                               self.do(upgrades.buy, u.key) if u.key not in gs.upgrades else None)
                        for u in items.values()], anchor=spot.zone)
                return run
            n_in = sum(k in gs.upgrades for k in upgrades.UPGRADES)
            n_out = sum(k in gs.upgrades for k in upgrades.EXTERIOR)
            return Popup("Screw & Nail: home upgrades", [
                Option("Inside the house", f"Bed, kitchen, TV, hot tub... ({n_in}/{len(upgrades.UPGRADES)} owned)",
                       catalog("Interior upgrades", upgrades.UPGRADES)),
                Option("Outside the house", f"Paint, garden, fence, pool, garage... ({n_out}/{len(upgrades.EXTERIOR)} owned)",
                       catalog("Exterior upgrades", upgrades.EXTERIOR)),
            ] + self.chat_option(spot))
        if key == "tattoo":
            def chooser(title):
                def run():
                    opts = []
                    for name, (price, charm, blurb) in body.TATTOOS.items():
                        opts.append(Option(name, f"${body.tattoo_price(gs, name)} · +{charm} charm · {blurb}",
                                           self.do(body.get_tattoo, name)))
                    self.paged(title, opts, text=f"You have {len(gs.tattoos)}/{body.MAX_TATTOOS} tattoos.")
                return run
            have = ", ".join(body.tattoo_label(t) for t in gs.tattoos) or "none yet"
            opts = [Option("Get a tattoo", f"{len(gs.tattoos)}/{body.MAX_TATTOOS} · discounted if you work here",
                           chooser("Pick a design") if len(gs.tattoos) < body.MAX_TATTOOS else None),
                    Option("Laser removal", f"${body.REMOVAL_PRICE} · removes your newest tattoo",
                           self.do(body.remove_tattoo) if gs.tattoos else None)]
            return Popup("Tattoo chair", opts + self.job_options("studio"), text=f"Your ink: {have}")
        if key == "barber":
            now_style = body.STYLE_NAMES.get(gs.pube_style, "Natural")
            extras = (f" · dyed {gs.pube_dye.lower()}" if gs.pube_dye else "") + (" · bedazzled" if gs.pube_gems else "")
            free = gs.job == "barber"

            def styles():
                self.paged("Pick a style", [
                    Option(body.STYLE_NAMES[k], ("Free" if free or not p else f"${p}") + f" · {'+' if c >= 0 else ''}{c} charm"
                           + (f" · lasts {d} days" if d else "") + f" · {b}", self.do(body.style, k))
                    for k, (p, c, d, b) in body.STYLES.items() if k != "bush"], text=f"Right now: {now_style}{extras}")

            def dyes():
                self.paged("Dye job", [Option(c, "Free" if free else f"${body.DYE_PRICE} · +3 charm · lasts {body.DYE_DAYS} days",
                                              self.do(body.dye, c)) for c in body.DYES]
                           + [Option("Back to natural color", "Free", self.do(body.dye, ""))])
            return Popup("Short & Curlies", [
                Option("Get a style", "Trim, landing strip, heart, lightning bolt, full wax...", styles),
                Option("Dye job", "Pink, blue, green, purple, platinum", dyes),
                Option("Bedazzle", ("Free" if free else f"${body.GEMS_PRICE}") + f" · +4 charm · rhinestones for {body.GEMS_DAYS} days",
                       self.do(body.bedazzle)),
                *self.job_options("barber"), *self.chat_option(spot)], text=f"Your look: {now_style}{extras}")
        if key == "pool":
            return Popup("Backyard pool", [Option("Swim some laps", "+Fitness, +Mood" + (" · moonlight swim together"
                                                                                       if gs.living_together else ""),
                                                  self.do(upgrades.swim))])
        if key == "swing":
            return Popup("Porch swing", [Option("Sit on the swing", "+Mood, +Energy" + (" · with your partner"
                                                                                       if gs.living_together else ""),
                                                self.do(upgrades.porch_swing))])
        if key == "plate":
            avg = f"{gs.hits_total / gs.at_bats:.3f}".lstrip("0") if gs.at_bats else ".000"
            stats = f"Your season: {gs.hits_total} hits in {gs.at_bats} at-bats ({avg})"
            if not gs.on_ballers:
                err = baseball.can_tryout(gs)
                return Popup("Home plate", [Option("Try out for the Ballers",
                                                   f"{baseball.TRYOUT_PITCHES} pitches · Coach Rod is watching" if not err
                                                   else err, (lambda: self.start_batting("tryout")) if not err else None)],
                             text=f"Make the team to play in games. Your athleticism ({traits.get(gs, 'athletic')}/10), "
                                  f"hand-eye ({traits.get(gs, 'eye')}) and strength ({traits.get(gs, 'power')}) all help.")
            if baseball.game_on(gs) and not gs.played_today:
                return Popup("Home plate", [Option(f"Play tonight vs the {baseball.opponent(gs)}", "4 at-bats · SPACE to swing",
                                                   lambda: self.start_batting("game"))], text=stats)
            nxt = baseball.next_game_day(gs)
            return Popup("Home plate", [Option("No game right now", f"Next game: day {nxt}, evening", None)], text=stats)
        if key == "cage":
            return Popup("Batting cage", [Option("Batting practice", f"${baseball.PRACTICE} · 10 pitches",
                                                 lambda: self.start_batting("practice"))])
        if key == "bleachers":
            ok = baseball.game_on(gs) and not gs.played_today
            return Popup("Bleachers", [Option(f"Watch the game (${baseball.TICKET})",
                                              f"Live vs the {baseball.opponent(gs)}" if ok else "Games: evening every 3rd day",
                                              self.watch_live if ok else None)])
        if key == "concession":
            def hotdog(g):
                if g.money < 6:
                    return "Hot dogs are $6."
                g.money -= 6
                g.adjust(fullness=30, mood=5)
                g.eat_junk(5)
                g.say("A ballpark hot dog. Mustard everywhere. Perfect.")
            return Popup("Concessions", [Option("Hot dog", "$6 · +30 fullness", self.do(hotdog)),
                                         Option("Cold beer", f"${A.BEER_PRICE} · +Mood", self.do(A.beer)),
                                         Option("Soda", "$3 · +Hydration", self.do(A.soda)),
                                         *self.job_options("ballpark")])
        if key.startswith("goer:"):
            p = self.goers[int(key[5:])].partner
            title = f"{p.name}, {p.age} · {p.vibe}"
            if p in gs.matches:
                go = self.do(A.go_home_with, p, then=lambda: self.warp("apartments"))
                return Popup(title, [Option("Go home with them", "Things are heating up", go)])
            return Popup(title, [Option("Chat them up", f"Your charm: {gs.charm}", self.do(A.chat_up, p))])
        if key == "bed":
            p = gs.date
            if not p or gs.date_place != "apartments":
                return Popup("Their bed", [Option("Nobody here", "Time to head home", None)])
            return self.frisky(p, "apartments")
        return None

    def lot_popup(self, key):
        gs = self.gs
        lot = bushes.LOT_BY_KEY[key]
        who = bushes.occupant(gs, key)
        if who == "you":
            opts = [Option("Go inside", "Home sweet home", lambda: self.warp("home"))]
            if gs.home_mode == "own":
                debt = bushes.owed(gs)
                opts.append(Option("Sell the house", f"${bushes.sale_value(gs):,} after fees · ${debt:,} still owed on "
                                   "the mortgage · move back downtown", self.do(bushes.move_out)))
            else:
                opts.append(Option("End the lease", f"Get your ${lot.rent * bushes.DEPOSIT_WEEKS:,} deposit back · "
                                   "move back downtown", self.do(bushes.move_out)))
            return Popup(lot.name, opts, text=f"You {'own' if gs.home_mode == 'own' else 'rent'} this house. {lot.blurb}.")
        if who:
            kid = family.find(gs, who)
            return Popup(f"{who}'s house", [Option(f"Visit {who}", "Knock knock!", lambda: self.visit(kid))],
                         text=f"{lot.name}. Closeness with {who}: {int(kid.closeness)}/100")
        owner = gs.home_mode == "own"
        opts = [Option(f"Buy for ${lot.price:,}", f"${bushes.down_payment(lot) + bushes.CLOSING_COSTS:,} at closing "
                       f"(20% down + fees), then ${bushes.mortgage_weekly(lot):,}/wk mortgage + ${lot.tax}/wk tax",
                       self.do(bushes.buy, key) if not owner else None),
                Option(f"Rent for ${lot.rent:,}/week", f"${bushes.deposit(lot):,} up front (first week + deposit)",
                       self.do(bushes.rent, key) if not owner else None)]
        return Popup(f"{lot.name}: for sale or rent", opts,
                     text=f"{lot.blurb}. Mortgage: {bushes.MORTGAGE_WEEKS} weekly payments. Miss them and the bank "
                          "takes it back.")

    def visit(self, kid):
        self.visit_kid = kid.name
        self.warp("kidhome")

    def kidhome_popup(self, what):
        gs = self.gs
        kid = family.find(gs, getattr(self, "visit_kid", ""))
        if not kid:
            return None
        if what == "chat":
            opts = [Option(f"Catch up with {kid.name}", "+Closeness, +Mood", self.do(family.chat, kid)),
                    Option("Help them out ($100)", "+Closeness", self.do(family.give_money, kid))]
            partner = f" Partner: {kid.partner['name']}." if kid.partner else " Still single."
            return Popup(kid.name, opts, text=f"Your grown-up {kid.kind} kid. Closeness {int(kid.closeness)}/100.{partner}")
        if what == "dinner":
            return Popup("Dining table", [Option("Family dinner", "+Closeness, a home-cooked meal",
                                                 self.do(family.dinner, kid))])
        names = ", ".join(g.name for g in kid.grandkids) or "no grandkids yet"
        return Popup("Toy corner", [Option("Babysit the grandkids", names,
                                           self.do(family.babysit, kid) if kid.grandkids else None)])

    def civic_popup(self, key, spot):
        from . import civic
        gs = self.gs
        dept = "police" if key.startswith("pd") else "fire"
        d = civic.DEPTS[dept]
        today = civic.DUTY_NAMES[civic.duty_today(gs, dept)]
        if key.endswith("academy"):
            if civic.graduated(gs, dept):
                return Popup(d["academy"], [Option("You graduated!", "Work shifts at the desk", None)])
            err = civic.academy_ready(gs, dept)
            n = gs.academy.get(dept, 0)
            return Popup(d["academy"], [Option(f"Training session {n + 1}/{civic.ACADEMY_SESSIONS}",
                                               f"Today: {today.lower()} · pass with 50%+" if not err else err,
                                               (lambda: self.start_academy(dept)) if not err else None)],
                         text="One session a day. Athletic (and, for the PD, fast / for the FD, strong) cadets "
                              "get a little extra credit.")
        opts = self.job_options(dept)
        if dept == "police" and gs.job in ("police", "swat"):
            err = civic.swat_can_try(gs)
            if gs.job != "swat":
                opts.insert(0, Option("Try out for SWAT", "Shoot/no-shoot selection course" if not err else err,
                                      self.start_swat_selection if not err else None))
        info = [f"Today's duty: {today}" if dept != "police" or gs.job != "police" else "Patrol: drive the squad car to calls"]
        if civic.dept_of(gs) == dept:
            nxt = civic.next_rank(gs)
            info.append(f"Rank: {civic.rank_title(gs)} ({gs.civic_points.get(dept, 0)} pts"
                        + (f", {nxt[1]} for {nxt[0]})" if nxt else ", top rank!)"))
            info.append(jobs.pension_status(gs))
        elif not civic.graduated(gs, dept):
            info.append(f"{d['academy']}: {gs.academy.get(dept, 0)}/{civic.ACADEMY_SESSIONS} sessions passed "
                        "(training mat)")
        return Popup(d["name"], opts + self.chat_option(spot), text="  ·  ".join(info))

    def start_swat_selection(self):
        self.popup = None
        self.start_mission("cqb", practice=True)
        self.m["selection"] = "swat"
        self.gs.mission_name_cache = "SWAT selection course"

    def start_academy(self, dept):
        from . import civic
        self.academy_dept = dept
        self.start_shift(civic.duty_today(self.gs, dept))

    def pregnancy_options(self):
        gs, A = self.gs, actions
        spot = self.current_spot()
        d = gs.pregnancy_days
        opts = []
        for method, label, price, ok in A.abortion_options(gs):
            limit = A.PILL_MAX_DAYS if method == "pill" else A.PROCEDURE_MAX_DAYS
            opts.append(Option(label, f"${price} · up to day {limit}" if ok else "Too far along for this option",
                               self.close_after(self.do(A.abortion, method)) if ok else None))
        opts.append(Option("Keep the pregnancy", "Close", self.close_after(lambda: None)))
        self.popup = Popup("Your options", opts, anchor=spot.zone if spot else None,
                           text=f"Dr. Ova: \"You're about {d} day{'s' * (d != 1)} along. Whatever you decide is "
                                "your choice, and I'll support you. You'll need a day or two of rest afterwards.\"")

    def adopt_pet(self, kind):
        err = pets.buy(self.gs, kind)
        if err:
            return self.show_toast(err)
        self.name_entry = {"title": f"Name your pet {kind}", "kind": kind, "name": ""}
        self.popup = None
        self.scene = "pet_name"

    def ask_finish(self):
        gs, p = self.gs, self.gs.date
        if gs.energy < 15:
            return self.show_toast("Too tired for that right now.")
        if not actions.can_conceive(gs, p):
            return self.do(actions.hook_up, p, "inside", then=lambda: self.afterglow(p))()
        if gs.character.kind == "penis":
            a, b = "Pull out", "Finish inside"
        else:
            a, b = "Ask them to pull out", "Let them finish inside"
        spot = self.current_spot()
        self.popup = Popup("When it's time...", [
            Option(a, "Lower risk, not zero",
                   self.close_after(self.do(actions.hook_up, p, "pull_out", then=lambda: self.afterglow(p)))),
            Option(b, "Highest pregnancy risk",
                   self.close_after(self.do(actions.hook_up, p, "inside", then=lambda: self.afterglow(p)))),
        ], anchor=spot.zone if spot else None)

    def close_after(self, fn):
        def run():
            self.popup = None
            fn()
        return run


    def kid_line(self, kid):
        gs = self.gs
        focus = gs.baby
        gs.baby = kid
        needs = baby.needs(gs)
        line = f"{kid.name} ({baby.STAGES[kid.stage]})" + (": " + ", ".join(needs) if needs else ": all good")
        if focus in gs.kids:
            gs.baby = focus
        return line

    def baby_menu(self, kid=None):
        """B: look after the kids and pets. With several kids along, pick who first."""
        gs = self.gs
        out = [k for k in gs.kids if not k.in_crib]
        if kid is None and len(out) > 1:
            opts = [Option(f"Look after {k.name}", self.kid_line(k).split(": ", 1)[1],
                           lambda k=k: self.baby_menu(k)) for k in out]
            for i, p in enumerate(gs.pets):
                opts += [Option(f"Feed {p.name}", f"{gs.pet_food} cans left",
                                self.close_after(self.do(pets.feed, i)) if gs.pet_food else None)]
            home = [k.name for k in gs.kids if k.in_crib]
            self.popup = Popup("Family", opts, text="Who needs you?" + (f" (At home: {', '.join(home)})" if home else ""))
            return
        if kid is not None:
            gs.baby = kid
        elif out:
            gs.baby = out[0]
        A = actions
        opts, info = [], []
        b = gs.baby
        if b and not b.in_crib:
            food = {0: f"{gs.formula} bottles", 1: f"{gs.formula} bottles",
                    2: f"{gs.baby_food} jars / {gs.formula} bottles", 3: "meal kit or $6", 4: "meal kit or $6"}[b.stage]
            opts.append(Option(f"Feed {b.name}", food, self.close_after(self.do(baby.feed))))
            if not baby.potty_trained(b):
                opts.append(Option("Change diaper", f"{gs.diapers} diapers" + (" · NEEDS IT" if b.diaper > 65 else ""),
                                   self.close_after(self.do(baby.change))))
            opts.append(Option(["Cuddle & rock", "Play peekaboo", "Play with blocks", "Play catch", "Shoot hoops"][b.stage],
                               "+Happiness, +Mood", self.close_after(self.do(baby.play))))
            if b.stage >= 2:
                opts.append(Option("Homework help" if baby.age(gs) >= baby.SCHOOL_AGE else "Read a story",
                                   "+Happiness", self.close_after(self.do(baby.story))))
            if b.stage == 2 and not baby.potty_trained(b):
                opts.append(Option("Potty training", f"{b.potty}/{baby.POTTY_SESSIONS} · then no more diapers",
                                   self.close_after(self.do(baby.potty))))
            m = baby.age(gs)
            if m and m % 12 == 0 and b.party_year != m // 12:
                opts.append(Option("Throw a birthday party!", f"${baby.PARTY_PRICE}", self.close_after(self.do(baby.party))))
            info.append(baby.status(gs))
        elif b:
            info.append(f"{b.name} is at home" + (" with the babysitter." if b.sitter_day == gs.day else
                                                 " ALONE. They still get hungry and need changing!"))
        if len(gs.kids) > 1:
            others = [k.name for k in gs.kids if k is not b]
            info.append("Also: " + ", ".join(others))
        for i, p in enumerate(gs.pets):
            opts += [Option(f"Feed {p.name}", f"{gs.pet_food} cans left",
                            self.close_after(self.do(pets.feed, i)) if gs.pet_food else None),
                     Option(f"Play with {p.name}", "+Pet happiness, +Mood", self.close_after(self.do(pets.play, i)))]
            info.append(f"{p.name}: fed {int(p.fullness)}, happy {int(p.happiness)}")
        if not opts:
            return self.show_toast("No baby or pets with you.")
        title = b.name if b and kid is not None else "Family"
        if len(opts) > 8:
            self.paged(title, opts, text=" · ".join(info))
        else:
            self.popup = Popup(title, opts, text=" · ".join(info))

    def active_popup(self) -> Popup | None:
        if self.popup:
            return self.popup
        if self.drive:                                   # no shop menus while you're behind the wheel
            return None
        spot = self.current_spot()
        return self.options_for(spot) if spot else None

    def popup_layout(self, popup):
        x, w, h = W - 410, 390, 50
        lines = wrap(popup.text, F(16, False), w - 24) if popup.text else []
        top = H - 18 - len(popup.options) * (h + 8)
        btns = [Button((x, top + i * (h + 8), w, h), f"{i + 1}. {o.label}", o.sub, color=(70, 58, 88))
                for i, o in enumerate(popup.options)]
        text_top = top - 10 - len(lines) * 20
        return btns, lines, text_top

    def choose(self, i):
        popup = self.active_popup()
        if popup and 0 <= i < len(popup.options) and popup.options[i].fn:
            popup.options[i].fn()

    # ================================================================ world: drawing
    def camera(self):
        rw, rh = self.room_size()
        cx = (rw - W) / 2 if rw <= W else max(0, min(rw - W, self.me.x - W / 2))
        cy = (rh - H) / 2 - 20 if rh <= H else max(0, min(rh - H, self.me.y - H / 2))
        return int(cx), int(cy)

    def draw_world(self, mouse):
        cam = self.camera()
        ox, oy = cam
        s, gs = self.screen, self.gs
        if self.room == "town":
            bg = scenery.town_surface()
            occluders = scenery.town_occluders()
        else:
            room = ROOMS[self.room]
            bg = scenery.room_surface(room, gs.upgrades if self.room == "home" else ())
            occluders = scenery.room_occluders(room)
            s.fill((12, 10, 16))
        s.blit(bg, (0, 0), pygame.Rect(ox, oy, W, H)) if self.room == "town" else s.blit(bg, (-ox, -oy))
        if self.room == "club":
            scenery.dance_floor(s, ROOMS["club"].furniture[0].rect.move(-ox, -oy), self.ticks)

        drawables = []  # (sort_y, fn)
        view = pygame.Rect(ox - 200, oy - 200, W + 400, H + 400)
        owned = upgrades.exterior_owned(gs)
        if self.room == "town" and owned and view.colliderect(scenery.EXT_REGION):
            ground, house = scenery.home_exterior(owned)
            ex, ey = scenery.EXT_REGION.x - ox, scenery.EXT_REGION.y - oy
            s.blit(ground, (ex, ey))
            drawables.append((620.5, lambda: s.blit(house, (ex, ey))))

        def person(look, x, y, frame=-1, scale=SCALE, **kw):
            if view.collidepoint(x, y):
                drawables.append((y, lambda: draw_character(s, look, (x - ox, y - oy), scale, ticks=self.ticks,
                                                            frame=frame, **kw)))

        if self.drive:
            self.draw_vehicle(drawables, ox, oy)
        else:
            person(gs.character, self.me.x, self.me.y, self.me.frame, mood=gs.mood, energy=gs.energy,
                   hygiene=gs.hygiene, infected=gs.infection is not None, piercings=gs.piercings, belly=gs.belly_stage,
                   fat=gs.fat_level, muscle=gs.muscle_level, uniform=self.uniform(), medals=gs.medals,
                   rank=military.insignia(gs), tattoos=gs.tattoos, pubes=body.look(gs))
        if self.room == "town":
            self.draw_patrol_world(drawables, ox, oy)
        if not gs.baby_needs_setup and not self.drive:
            out = [k for k in gs.kids if not k.in_crib]
            for i, kid in enumerate(out):
                w = self.kid_walker(i)
                drawables.append((w.y, lambda kid=kid, w=w: draw_baby(s, kid, (w.x - ox, w.y - oy), BABY_SCALE,
                                                                      self.ticks, w.frame)))
            if self.room == "home":
                for i, kid in enumerate(k for k in gs.kids if k.in_crib):
                    x, y = 360 + (i % 2) * 70 - 35 * (i > 0), 128 + (i // 2) * 60 + (i % 2) * 20
                    drawables.append((y + 20, lambda kid=kid, x=x, y=y: draw_baby(s, kid, (x - ox, y - oy),
                                                                                  BABY_SCALE * 0.9, self.ticks)))
        if self.room == "home" and gs.date and gs.date_place == "home":
            npc = npcs.npc_for(gs.date.name)
            look = npc.look if npc else gs.date.look
            person(look, 340, 300)
            drawables.append((301, lambda: self.name_tag(gs.date.name, 340 - ox, 300 - oy - 132)))
        if self.room == "home" and gs.partner_obj is not None and self.partner_home():
            sp = gs.partner_obj
            person(sp.look, *SPOUSE_SPOT)
            drawables.append((SPOUSE_SPOT[1] + 1, lambda: self.name_tag(sp.name, SPOUSE_SPOT[0] - ox,
                                                                         SPOUSE_SPOT[1] - oy - 132)))
        if self.room == "ballpark":
            drawables.append((0, lambda: self.draw_scoreboard(ox, oy)))
        if self.room == "bushes":
            for lot in bushes.LOTS:
                x, y = bushes.door_pos(lot)
                who = bushes.occupant(gs, lot.key)
                label = ("HOME SWEET HOME" if who == "you" else f"{who}'s house" if who
                         else f"FOR SALE ${lot.price // 1000}K · RENT ${lot.rent}/wk")
                drawables.append((y - 40, lambda x=x, y=y, label=label, who=who: self.lot_sign(x + 100, y - 30, label, who)))
        if self.room == "kidhome":
            kid = family.find(gs, getattr(self, "visit_kid", ""))
            if kid:
                person(kid.look, 500, 400)
                drawables.append((401, lambda: self.name_tag(kid.name, 500 - ox, 400 - oy - 132)))
                if kid.partner:
                    pl = kid.partner_look
                    person(pl, 640, 400)
                    drawables.append((401, lambda: self.name_tag(pl.name, 640 - ox, 400 - oy - 132)))
                for i, gk in enumerate(kid.grandkids):
                    x, y = 170 + i * 60, 580
                    drawables.append((y, lambda gk=gk, x=x, y=y: draw_baby(s, gk, (x - ox, y - oy), BABY_SCALE,
                                                                           self.ticks)))
        if self.room == "exchange":
            drawables.append((0, lambda: self.draw_ticker(ox, oy)))
        if self.room == "petshop":                      # pets on display in their cages
            for kind, (x, y) in zip(("testicles", "ovaries", "sperm"), ((135, 380), (400, 392), (665, 380))):
                drawables.append((y, lambda k=kind, x=x, y=y: draw_pet(s, k, (x - ox, y - oy), 0.62, self.ticks)))
        for i, p in enumerate(gs.pets if not self.drive else []):
            w = self.pw[i]
            drawables.append((w.y, lambda p=p, w=w: draw_pet(s, p.kind, (w.x - ox, w.y - oy), 0.62, self.ticks, w.moving)))
        for n in npcs.npcs_in(self.room, gs):
            x, y = SPOUSE_SPOT if self.room == "home" and n.key == gs.partner_key else self.npc_pos(n)
            frame = int(self.ticks / 120) % 4 if n.patrol else -1
            person(n.look, x, y, frame)
            drawables.append((y + 1, lambda x=x, y=y, n=n: self.name_tag(n.name, x - ox, y - oy - 132)))
        if self.room == "town":
            self.town_vehicles(drawables, view, ox, oy)
            for ev in gs.events:
                if view.collidepoint(ev.x, ev.y):
                    drawables.append((ev.y, lambda ev=ev: scenery.draw_event(s, ev, (ev.x - ox, ev.y - oy),
                                                                             self.ticks, SCALE)))
        if self.room == "club":
            for g in self.goers:
                f = int(self.ticks / 140 + g.phase) % 4
                person(g.partner.look, g.x, g.y, f)
                drawables.append((g.y + 1, lambda g=g: self.name_tag(g.partner.name, g.x - ox, g.y - oy - 132)))
        glow = self.popup and self.popup.title == "Afterglow" and getattr(self, "glow_with", None)
        if glow and self.room in ("apartments", "home"):
            gp = self.glow_with
            npc = npcs.npc_for(gp.name)
            gx, gy = (520, 250) if self.room == "apartments" else (340, 300)
            person(npc.look if npc else gp.look, gx, gy)
            drawables.append((gy + 1, lambda: self.name_tag(gp.name, gx - ox, gy - oy - 132)))
        if self.room == "apartments" and gs.date:
            person(gs.date.look, 520, 250)
            drawables.append((251, lambda: self.name_tag(gs.date.name, 520 - ox, 250 - oy - 132)))
        for sort_y, rect in occluders:
            if view.colliderect(rect):
                drawables.append((sort_y, lambda r=rect: s.blit(bg, (r.x - ox, r.y - oy), r)))
        for _, fn in sorted(drawables, key=lambda d: d[0]):
            fn()

        if self.room == "town":
            scenery.town_lights(s, cam, gs.slot, self.ticks)
            if gs.raining:
                scenery.rain(s, self.ticks)
        elif self.room == "club":
            scenery.club_lights(s, cam, self.ticks)
        self.draw_hud()
        self.draw_drive_overlay()
        self.draw_minimap()
        self.draw_diary()
        if self.phone_open:
            self.draw_phone(mouse)
        else:
            self.draw_popup(mouse)

    def draw_scoreboard(self, ox, oy):
        gs = self.gs
        r = pygame.Rect(560 - ox, 4 - oy, 280, 56)
        t1 = F(16).render(f"BALLERS  {baseball.record(gs)}", True, (255, 210, 90))
        nxt = f"TONIGHT vs {baseball.opponent(gs).upper()}" if baseball.is_game_day(gs) else f"NEXT GAME: DAY {baseball.next_game_day(gs)}"
        t2 = F(11).render(nxt, True, (250, 250, 250))
        self.screen.blit(t1, t1.get_rect(center=(r.centerx, r.y + 18)))
        self.screen.blit(t2, t2.get_rect(center=(r.centerx, r.y + 40)))

    def lot_sign(self, x, y, label, who):
        t = F(12).render(label, True, (255, 255, 255))
        r = t.get_rect(center=(x - self.camera()[0], y - self.camera()[1]))
        col = (60, 130, 80, 220) if who == "you" else (60, 80, 140, 220) if who else (170, 50, 60, 220)
        scenery.alpha_rect(self.screen, col, r.inflate(14, 8), 6)
        self.screen.blit(t, r)

    def name_tag(self, name, x, y):
        t = F(13).render(name, True, (255, 255, 255))
        r = t.get_rect(center=(x, y))
        scenery.alpha_rect(self.screen, (0, 0, 0, 120), r.inflate(12, 6), 8)
        self.screen.blit(t, r)

    def draw_hud(self):
        s, gs = self.screen, self.gs
        panel(s, (8, 8, W - 16, 56), 200, 14)
        s.blit(F(16).render(f"Day {gs.day} · {gs.weekday[:3]} · {gs.time_name}", True, TEXT), (22, 17))
        where = f"Age {gs.age} · " + (TOWN_NAME if self.room == "town" else ROOMS[self.room].name)
        if gs.raining and self.room == "town":
            where += " · raining"
        s.blit(F(13, False).render(where, True, MUTED), (22, 40))
        for i, stat in enumerate(STAT_COLORS):
            x = 245 + i * 104
            val = getattr(gs, stat)
            s.blit(F(12, False).render(stat.capitalize(), True, MUTED), (x, 16))
            scenery.alpha_rect(s, (255, 255, 255, 25), (x, 34, 94, 12), 6)
            col = STAT_COLORS[stat] if val > 25 else BAD
            if val > 1:
                scenery.grad(s, (x, 34, max(12, int(94 * val / 100)), 12), shade(col, 1.15), shade(col, 0.85), 6)
        love = f"  ·  Love {int(gs.rel_health)}" if gs.relationship else ""
        info = F(16).render(f"${gs.money}  ·  Condoms {gs.condoms}  ·  Charm {gs.charm}{love}", True, GOOD)
        s.blit(info, info.get_rect(topright=(W - 22, 16)))
        hint = "P phone · B family · T traits · 1-9 choose" if (gs.kids or gs.pets) else "P phone · T traits · 1-9 / E choose · F11 fullscreen"
        if gs.car:
            hint = "C drive · " + hint
        h = F(12, False).render(hint, True, MUTED)
        s.blit(h, h.get_rect(topright=(W - 22, 40)))
        sym = gs.symptoms()
        due = bills.due_soon(gs)
        if due:
            late = any(b.overdue(gs) for b in due)
            sym = sym + [("BILLS OVERDUE (phone)" if late else "Bills due soon (phone)")]
        if sym:
            t = F(15).render("  ·  ".join(sym), True, (255, 200, 200))
            r = t.get_rect(midtop=(W // 2, 72))
            scenery.alpha_rect(s, (120, 30, 40, 200), r.inflate(24, 10), 10)
            s.blit(t, r)

    def draw_diary(self):
        s = self.screen
        box = pygame.Rect(12, H - 108, 640, 96)
        panel(s, box, 185, 14)
        y = box.bottom - 10
        f = F(15, False)
        for msg in reversed(self.gs.log):
            for line in reversed(wrap(msg, f, box.width - 28)):
                y -= 20
                if y < box.top + 6:
                    return
                col = TEXT if msg is self.gs.log[-1] else MUTED
                s.blit(f.render(line, True, col), (box.left + 14, y))
            y -= 4

    def draw_popup(self, mouse):
        popup = self.active_popup()
        if not popup:
            return
        s = self.screen
        btns, lines, text_top = self.popup_layout(popup)
        title = F(18).render(popup.title, True, ACCENT)
        title_y = text_top - 26
        bg = pygame.Rect(btns[0].rect.left - 10, title_y - 10, 410, btns[-1].rect.bottom - title_y + 20)
        panel(s, bg, 225, 16)
        s.blit(title, (bg.left + 14, title_y))
        for i, line in enumerate(lines):
            s.blit(F(16, False).render(line, True, TEXT), (bg.left + 14, text_top + i * 20))
        for b, o in zip(btns, popup.options):
            b.draw(s, mouse, enabled=o.fn is not None)

    def draw_minimap(self):
        if self.room != "town":
            return
        k = 0.072
        mw, mh = int(TOWN_SIZE[0] * k), int(TOWN_SIZE[1] * k)
        mm = pygame.Rect(W - mw - 16, 76, mw, mh)
        small = scenery._cache.get("minimap")
        if small is None:
            small = scenery._cache["minimap"] = pygame.transform.smoothscale(scenery.town_surface(), (mw, mh))
        panel(self.screen, mm.inflate(10, 10), 200, 10)
        self.screen.blit(small, mm)
        for ev in self.gs.events:
            pygame.draw.circle(self.screen, (255, 220, 90), (mm.x + ev.x * k, mm.y + ev.y * k), 3)
        from .world import BUS_STOPS
        for x, y, _ in BUS_STOPS:
            pygame.draw.rect(self.screen, (60, 150, 220), (mm.x + x * k - 2, mm.y + y * k - 2, 5, 5))
        if self.gs.car and not self.drive:
            cx, cy = self.car_spot()
            if (self.ticks // 400) % 2:
                pygame.draw.rect(self.screen, (120, 230, 255), (mm.x + cx * k - 3, mm.y + cy * k - 3, 7, 7))
        call = self.patrol and self.patrol["call"]
        if call:
            pygame.draw.circle(self.screen, (255, 80, 60), (mm.x + call["pos"][0] * k, mm.y + call["pos"][1] * k), 5)
        bx, by, _ = self.bus_position()
        pygame.draw.rect(self.screen, (250, 210, 70), (mm.x + bx * k - 3, mm.y + by * k - 2, 7, 5))
        pygame.draw.circle(self.screen, (255, 255, 255), (mm.x + self.me.x * k, mm.y + self.me.y * k), 5)
        pygame.draw.circle(self.screen, ACCENT, (mm.x + self.me.x * k, mm.y + self.me.y * k), 4)

    def click_world(self, pos):
        if self.phone_open:
            return self.click_phone(pos)
        popup = self.active_popup()
        if popup:
            for i, b in enumerate(self.popup_layout(popup)[0]):
                if b.hit(pos):
                    return self.choose(i)

    def key_world(self, e):
        if e.key in (pygame.K_p, pygame.K_TAB):
            self.phone_open = not self.phone_open
            return
        if e.key == pygame.K_ESCAPE:
            self.phone_open, self.popup = False, None
            return
        if self.phone_open:
            if self.phone_tab == "swipe" and not self.gs.phone_off and e.key in (pygame.K_LEFT, pygame.K_RIGHT):
                self.do_swipe(e.key == pygame.K_RIGHT)
            return
        if e.key == pygame.K_b:
            if self.popup and (self.popup.title == "Family" or any(k.name == self.popup.title for k in self.gs.kids)):
                self.popup = None
            else:
                self.baby_menu()
        elif pygame.K_1 <= e.key <= pygame.K_9:
            self.choose(e.key - pygame.K_1)
        elif e.key == pygame.K_t:
            if self.popup and self.popup.title == "Your traits":
                self.popup = None
            else:
                self.traits_popup()
        elif e.key == pygame.K_c:
            self.toggle_car()
        elif e.key in (pygame.K_e, pygame.K_RETURN, pygame.K_SPACE):
            popup = self.active_popup()
            if popup:
                for i, o in enumerate(popup.options):
                    if o.fn:
                        return self.choose(i)

    # ================================================================ phone
    def phone_tabs(self):
        tabs = [("swipe", "Spark"), ("matches", "Matches")]
        if relationships.current(self.gs):
            tabs.append(("texts", "Love"))
        tabs.append(("stocks", "Stocks"))
        tabs.append(("bills", "Bills"))
        if len(tabs) >= 5:
            tabs = [(k, "Match" if k == "matches" else lbl) for k, lbl in tabs]
        if self.gs.character.kind == "vagina":
            tabs.append(("cycle", "Cycle"))
        return tabs

    def phone_buttons(self):
        P, gs = self.PHONE, self.gs
        tabs = self.phone_tabs()
        tw = (320 - 8 * (len(tabs) - 1)) / len(tabs)
        btns = {f"tab_{k}": Button((P.x + 20 + i * (tw + 8), P.y + 52, tw, 34), label, color=(70, 60, 88),
                                   size=19 if len(tabs) < 4 else 15 if len(tabs) == 4 else 12 if len(tabs) == 5 else 11)
                for i, (k, label) in enumerate(tabs)}
        blocked = gs.phone_off and self.phone_tab in ("swipe", "matches")
        if self.phone_tab == "swipe" and not blocked:
            label = {"everyone": "Everyone", "vagina": "Women", "penis": "Men"}[gs.show_me]
            btns["filter"] = Button((P.x + 20, P.y + 94, 320, 28), f"Show me: {label}", color=(60, 52, 76))
            btns["nope"] = Button((P.x + 30, P.bottom - 70, 130, 50), "Nope", color=(170, 60, 70))
            btns["like"] = Button((P.right - 160, P.bottom - 70, 130, 50), "Like", color=(60, 160, 100))
        elif self.phone_tab == "matches" and not blocked:
            for i, p in enumerate(reversed(gs.matches)):
                btns[("text", i)] = Button((P.right - 104, P.y + 104 + i * 60, 84, 42), "Text", color=(160, 60, 105))
        elif self.phone_tab == "texts":
            acts = ([("apologize", "Apologize"), ("talk", "Talk it through")] if gs.quarrel
                    else [("date", f"Date night (${relationships.DATE_NIGHT_PRICE})"), ("gift", "Give a gift")])
            for i, (k, label) in enumerate(acts):
                btns[("love", k)] = Button((P.x + 20 + i * 162, P.y + 190, 156, 36), label, color=(120, 70, 150),
                                           size=13)
            for i, (k, (label, _, _)) in enumerate(texting.MESSAGES.items()):
                btns[("send", k)] = Button((P.x + 20 + (i % 2) * 162, P.bottom - 186 + (i // 2) * 52, 156, 44), label,
                                           color=(160, 60, 105), size=13)
        elif self.phone_tab == "stocks":
            for i, sym in enumerate(stocks.STOCKS):
                btns[("pick", sym)] = Button((P.x + 14, P.y + 96 + i * 42, 332, 38), "", color=(245, 240, 248))
            sel = getattr(self, "stock_sel", "BEAN")
            for i, (label, kind, n) in enumerate((("Buy 1", "buy", 1), ("Buy 10", "buy", 10),
                                                  ("Sell 1", "sell", 1), ("Sell all", "sell", None))):
                btns[(kind, sel, n)] = Button((P.x + 14 + i * 84, P.bottom - 62, 78, 40), label,
                                              color=(60, 160, 100) if kind == "buy" else (170, 60, 70), size=14)
        elif self.phone_tab == "bills":
            for i, b in enumerate(gs.bills):
                btns[("pay", b.key)] = Button((P.right - 104, P.y + 112 + i * (70 if len(gs.bills) <= 6 else 62), 84, 44), "Pay", color=(60, 160, 100))
        return btns

    def draw_phone(self, mouse):
        s, gs, P = self.screen, self.gs, self.PHONE
        scenery.alpha_rect(s, (0, 0, 0, 90), P.inflate(24, 24).move(0, 8), 40)
        scenery.grad(s, P.inflate(16, 16), (40, 36, 46), (14, 12, 18), 38)
        scenery.grad(s, P, (252, 246, 250), (238, 230, 240), 30)
        title = dict(self.phone_tabs()).get(self.phone_tab, "Phone")
        t = F(22).render(title if self.phone_tab != "matches" else "Spark", True, ACCENT)
        s.blit(t, t.get_rect(center=(P.centerx, P.y + 28)))
        btns = self.phone_buttons()
        for k, b in btns.items():
            if isinstance(k, str) and k.startswith("tab_"):
                b.draw(s, mouse, selected=k == f"tab_{self.phone_tab}")
            elif isinstance(k, str):
                b.draw(s, mouse)
        dark, soft = (40, 30, 50), (130, 110, 140)
        if gs.phone_off and self.phone_tab in ("swipe", "matches"):
            for i, line in enumerate(["Service suspended.", "Pay your phone bill", "in the Bills app."]):
                m = F(18 if i == 0 else 15, i == 0).render(line, True, BAD if i == 0 else soft)
                s.blit(m, m.get_rect(center=(P.centerx, P.centery - 20 + i * 26)))
            return
        if self.phone_tab == "swipe":
            left = SWIPES_PER_DAY - gs.swipes_today
            if left <= 0:
                msg = F(20).render("No swipes left today", True, soft)
                s.blit(msg, msg.get_rect(center=P.center))
                return
            if self.card is None:
                self.card = actions.new_profile(gs)
            p = self.card
            card = pygame.Rect(P.x + 30, P.y + 134, 300, 362).move(self.drag_x, 0)
            scenery.alpha_rect(s, (0, 0, 0, 40), card.move(0, 6), 20)
            pygame.draw.rect(s, (255, 255, 255), card, border_radius=20)
            photo = pygame.Rect(card.x + 12, card.y + 12, card.w - 24, 206)
            scenery.grad(s, photo, (255, 210, 225), (220, 170, 210), 14)
            s.set_clip(photo)
            draw_character(s, p.look, (photo.centerx, photo.bottom + 26), 0.68, ticks=self.ticks, shadow=False)
            s.set_clip(None)
            s.blit(F(26).render(f"{p.name}, {p.age}", True, dark), (card.x + 18, photo.bottom + 10))
            s.blit(F(15, False).render(f"{p.label} · {p.vibe}", True, soft), (card.x + 18, photo.bottom + 44))
            for i, line in enumerate(wrap(f"\"{p.bio}\"", F(15, False), card.w - 36)):
                s.blit(F(15, False).render(line, True, dark), (card.x + 18, photo.bottom + 70 + i * 20))
            if abs(self.drag_x) > 30:
                stamp = F(30).render("LIKE" if self.drag_x > 0 else "NOPE", True, GOOD if self.drag_x > 0 else BAD)
                s.blit(stamp, stamp.get_rect(center=(card.centerx, card.y + 40)))
            hint = F(12, False).render(f"Drag the card or use arrow keys · {left} swipes left", True, soft)
            s.blit(hint, hint.get_rect(center=(P.centerx, P.bottom - 86)))
        elif self.phone_tab == "matches":
            if not gs.matches:
                msg = F(16, False).render("No matches yet. Get swiping!", True, soft)
                s.blit(msg, msg.get_rect(center=P.center))
            for i, p in enumerate(reversed(gs.matches)):
                y = P.y + 104 + i * 60
                clip = pygame.Rect(P.x + 18, y, 50, 50)
                pygame.draw.ellipse(s, (240, 215, 230), clip)
                s.set_clip(clip)
                draw_character(s, p.look, (clip.centerx, clip.bottom + 52), 0.3, shadow=False, bob=False)
                s.set_clip(None)
                s.blit(F(18).render(f"{p.name}, {p.age}", True, dark), (P.x + 78, y + 6))
                extra = f" · together {p.times}x" if p.times else ""
                if relationships.is_partner(gs, p):
                    extra = f" · your {relationships.title(p, gs.relationship)}"
                s.blit(F(13, False).render(p.vibe + extra, True, soft), (P.x + 78, y + 28))
            for k, b in btns.items():
                if isinstance(k, tuple):
                    b.draw(s, mouse)
        elif self.phone_tab == "bills":
            for i, b in enumerate(gs.bills):
                y = P.y + 104 + i * (70 if len(gs.bills) <= 6 else 62)
                row = pygame.Rect(P.x + 16, y, 328, 60)
                scenery.alpha_rect(s, (255, 255, 255, 200), row, 12)
                left = f"  ({b.left} left)" if b.left else ""
                s.blit(F(17).render(f"{b.name}  ${b.amount(gs)}{left}", True, dark), (row.x + 12, row.y + 8))
                over, days = b.overdue(gs), b.due_day - gs.day
                txt, col = ((f"OVERDUE by {over} day{'s' * (over > 1)}", BAD) if over else
                            ("Due today", (210, 140, 40)) if days == 0 else (f"Due day {b.due_day} (in {days})", soft))
                s.blit(F(13, over > 0).render(txt, True, col), (row.x + 12, row.y + 34))
            for k, b in btns.items():
                if isinstance(k, tuple):
                    b.draw(s, mouse)
            y = P.y + 330
            job = jobs.JOBS[gs.job] if gs.job else None
            lines = [
                ("Wallet", f"${gs.money}"),
                ("Job", f"{job.title} · ${jobs.pay_for(gs)}/shift" if job else "Unemployed"),
                ("Shifts worked", f"{gs.shifts} (raise every {jobs.RAISE_EVERY})" if job else "-"),
                ("Home upgrades", f"{len(gs.upgrades)} of {len(upgrades.UPGRADES)}"),
                ("Ballers", f"{baseball.record(gs)} · next game day {baseball.next_game_day(gs)}"),
            ]
            for i, (a, v) in enumerate(lines):
                s.blit(F(13, False).render(a, True, soft), (P.x + 24, y + i * 40))
                s.blit(F(16).render(v, True, dark), (P.x + 24, y + 16 + i * 40))
        elif self.phone_tab == "cycle":
            self.draw_cycle_app(P, dark, soft)
        elif self.phone_tab == "texts":
            self.draw_texts(P, dark, soft, mouse, btns)
        elif self.phone_tab == "stocks":
            self.draw_stocks(P, dark, soft, mouse, btns)

    def draw_texts(self, P, dark, soft, mouse, btns):
        s, gs = self.screen, self.gs
        who = relationships.current(gs)
        if not who:
            return
        head = F(15).render(f"{who.name} · your {relationships.title(who, gs.relationship)}", True, dark)
        s.blit(head, (P.x + 22, P.y + 96))
        awake = "online" if gs.slot <= 2 else "asleep (replies in the morning)"
        s.blit(F(12, False).render(awake, True, GOOD if gs.slot <= 2 else soft), (P.x + 22, P.y + 116))
        h = gs.rel_health
        bar = pygame.Rect(P.x + 22, P.y + 140, 200, 10)
        scenery.alpha_rect(s, (0, 0, 0, 40), bar, 5)
        col = (90, 200, 120) if h >= 60 else (240, 190, 60) if h >= 30 else BAD
        if h > 1:
            scenery.grad(s, (bar.x, bar.y, bar.w * h / 100, bar.h), col, shade(col, 0.8), 5)
        s.blit(F(12).render(f"{relationships.health_label(h)} {int(h)}", True, dark), (bar.right + 10, bar.y - 3))
        if gs.quarrel:
            note = f"You're fighting about {relationships.QUARREL_SHORT[gs.quarrel]}. Make up!"
        elif gs.wish and gs.wish_day == gs.day:
            note = f"Wants: {relationships.WISHES[gs.wish][0].lower()} · {relationships.WISHES[gs.wish][1]}"
        else:
            note = "No requests today. Keep the spark alive."
        for i, ln in enumerate(wrap(note, F(12, False), 316)[:2]):
            s.blit(F(12, False).render(ln, True, BAD if gs.quarrel else soft), (P.x + 22, P.y + 156 + i * 15))
        for k, b in btns.items():
            if isinstance(k, tuple) and k[0] == "love":
                b.draw(s, mouse)
        y = P.bottom - 200
        f = F(14, False)
        for sender, text in reversed(gs.texts[-12:]):
            lines = wrap(text, f, 210)
            h = 18 * len(lines) + 12
            y -= h + 6
            if y < P.y + 234:
                break
            if sender == "info":
                t = F(12, False).render(text, True, soft)
                s.blit(t, t.get_rect(center=(P.centerx, y + h / 2)))
                continue
            w = max(f.size(ln)[0] for ln in lines) + 20
            x = P.right - 20 - w if sender == "you" else P.x + 20
            col = (236, 96, 146) if sender == "you" else (225, 222, 232)
            pygame.draw.rect(s, col, (x, y, w, h), border_radius=12)
            for i, ln in enumerate(lines):
                s.blit(f.render(ln, True, (255, 255, 255) if sender == "you" else dark), (x + 10, y + 6 + i * 18))
        if not gs.texts:
            m = F(14, False).render("Say something sweet...", True, soft)
            s.blit(m, m.get_rect(center=(P.centerx, P.centery + 20)))
        left = texting.TEXTS_PER_DAY - gs.texts_today
        s.blit(F(12, False).render(f"{left} texts left today", True, soft), (P.x + 22, P.bottom - 210))
        for k, b in btns.items():
            if isinstance(k, tuple) and k[0] == "send":
                b.draw(s, mouse, enabled=left > 0 and not gs.phone_off)

    def draw_stocks(self, P, dark, soft, mouse, btns):
        s, gs = self.screen, self.gs
        sel = getattr(self, "stock_sel", "BEAN")
        for i, sym in enumerate(stocks.STOCKS):
            row = pygame.Rect(P.x + 14, P.y + 96 + i * 42, 332, 38)
            pygame.draw.rect(s, (255, 236, 246) if sym == sel else (255, 255, 255), row, border_radius=10)
            ch = stocks.change_pct(gs, sym)
            col = (40, 160, 90) if ch >= 0 else (210, 60, 70)
            s.blit(F(15).render(sym, True, dark), (row.x + 10, row.y + 4))
            s.blit(F(10, False).render(stocks.STOCKS[sym][0][:18], True, soft), (row.x + 10, row.y + 22))
            hist = gs.price_history.get(sym, [])[-16:]
            if len(hist) > 1:
                lo, hi = min(hist), max(hist)
                pts = [(row.x + 130 + j * 60 / (len(hist) - 1),
                        row.bottom - 8 - (v - lo) / ((hi - lo) or 1) * 22) for j, v in enumerate(hist)]
                pygame.draw.lines(s, col, False, pts, 2)
            pr = F(15).render(f"${gs.prices[sym]:.2f}", True, dark)
            s.blit(pr, pr.get_rect(topright=(row.right - 64, row.y + 4)))
            pc = F(12).render(f"{'+' if ch >= 0 else ''}{ch * 100:.1f}%", True, col)
            s.blit(pc, pc.get_rect(topright=(row.right - 64, row.y + 21)))
            own = gs.portfolio.get(sym, 0)
            ot = F(12).render(f"{own} sh" if own else "-", True, dark if own else soft)
            s.blit(ot, ot.get_rect(topright=(row.right - 8, row.y + 12)))
        value = gs.portfolio_value()
        basis = sum(gs.cost_basis.values())
        pl = value - basis
        line = f"Cash ${gs.money} · Stocks ${value:.0f} · {'+' if pl >= 0 else '-'}${abs(pl):.0f}"
        s.blit(F(13).render(line, True, (40, 160, 90) if pl >= 0 else (210, 60, 70)), (P.x + 18, P.bottom - 92))
        if gs.tip:
            s.blit(F(11, False).render(f"Insider tip today: {gs.tip}", True, ACCENT), (P.x + 18, P.bottom - 76))
        for k, b in btns.items():
            if isinstance(k, tuple) and k[0] in ("buy", "sell"):
                b.draw(s, mouse)
        s.blit(F(11, False).render(f"Selected: {sel}", True, soft), (P.right - 110, P.bottom - 76))

    def draw_cycle_app(self, P, dark, soft):
        s, gs = self.screen, self.gs
        if gs.conception:
            for i, line in enumerate(["Cycle paused", "You're pregnant!" if gs.visibly_pregnant else "Your period is late...",
                                      "Tracking resumes after the baby."]):
                m = F(18 if i == 0 else 15, i == 0).render(line, True, ACCENT if i == 0 else soft)
                s.blit(m, m.get_rect(center=(P.centerx, P.y + 200 + i * 28)))
            return
        w = 30
        x0 = P.x + (P.w - (w + 2) * cycle.CYCLE_LEN) // 2
        y = P.y + 112
        for d in range(1, cycle.CYCLE_LEN + 1):
            name, col = cycle.PHASE_INFO[cycle.PHASES[d]]
            r = pygame.Rect(x0 + (d - 1) * (w + 2), y, w, 46)
            scenery.grad(s, r, shade(col, 1.1), shade(col, 0.85), 6)
            if d == gs.cycle_day:
                pygame.draw.rect(s, dark, r.inflate(6, 6), 3, border_radius=8)
            t = F(12).render(str(d), True, (255, 255, 255))
            s.blit(t, t.get_rect(center=r.center))
        phase = cycle.phase(gs)
        name, col = cycle.PHASE_INFO[phase]
        s.blit(F(24).render(name, True, col), (P.x + 24, P.y + 182))
        s.blit(F(14, False).render(f"Day {gs.cycle_day} of {cycle.CYCLE_LEN}", True, soft), (P.x + 24, P.y + 214))
        until = cycle.days_until_period(gs)
        tips = {
            "period": "Cramps likely. Painkillers help. Pads/tampons get used up each time slot.",
            "follicular": "Energy's coming back. Good days ahead.",
            "fertile": "Fertile window: unprotected sex is MUCH riskier. You're glowing, though (+charm).",
            "luteal": "Winding down. Pregnancy risk is low (not zero!).",
            "pms": "Moody and snacky. Chocolate helps. Period soon.",
        }
        for i, line in enumerate(wrap(tips[phase], F(15, False), 300)):
            s.blit(F(15, False).render(line, True, dark), (P.x + 24, P.y + 248 + i * 20))
        rows = [("Next period", "now" if phase == "period" else f"in {until} day{'s' * (until != 1)}"),
                ("Pads & tampons", str(gs.period_supplies)),
                ("Painkillers", str(gs.painkillers)),
                ("Pregnancy risk today", {"period": "Low", "follicular": "Medium", "fertile": "HIGH",
                                          "luteal": "Low", "pms": "Low"}[phase])]
        for i, (a, v) in enumerate(rows):
            yy = P.y + 360 + i * 44
            s.blit(F(13, False).render(a, True, soft), (P.x + 24, yy))
            s.blit(F(17).render(v, True, BAD if v == "HIGH" or (a != "Next period" and v == "0") else dark),
                   (P.x + 24, yy + 16))

    def click_phone(self, pos):
        if not self.PHONE.collidepoint(pos):
            self.phone_open = False
            return
        for k, b in self.phone_buttons().items():
            if not b.hit(pos):
                continue
            if isinstance(k, str) and k.startswith("tab_"):
                self.phone_tab = k[4:]
            elif k in ("nope", "like"):
                self.do_swipe(k == "like")
            elif k == "filter":
                order = ["everyone", "vagina", "penis"]
                self.gs.show_me = order[(order.index(self.gs.show_me) + 1) % 3]
                self.card = None
            elif isinstance(k, tuple) and k[0] == "text":
                p = list(reversed(self.gs.matches))[k[1]]
                actions.text_match(self.gs, p)
                self.phone_open = False
            elif isinstance(k, tuple) and k[0] == "pick":
                self.stock_sel = k[1]
            elif isinstance(k, tuple) and k[0] in ("buy", "sell"):
                fn = stocks.buy if k[0] == "buy" else stocks.sell
                err = fn(self.gs, k[1], k[2])
                if err:
                    self.show_toast(err)
            elif isinstance(k, tuple) and k[0] == "love":
                gs = self.gs
                who = relationships.current(gs)
                if k[1] == "date":
                    err = relationships.date_night(gs)
                elif k[1] == "gift":
                    have = [g for g, n in gs.gifts.items() if n > 0]
                    err = (relationships.give_gift(gs, who, have[0]) if have
                           else "You don't have a gift. Petal Pushers or Rock Solid have some.")
                else:
                    err = relationships.make_up(gs, k[1])
                if err:
                    self.show_toast(err)
                self.after_action()
            elif isinstance(k, tuple) and k[0] == "send":
                err = texting.send(self.gs, k[1])
                if err:
                    self.show_toast(err)
            elif isinstance(k, tuple) and k[0] == "pay":
                err = bills.pay(self.gs, k[1])
                if err:
                    self.show_toast(err)
                else:
                    self.show_toast("Paid!", GOOD)
            return
        card = pygame.Rect(self.PHONE.x + 30, self.PHONE.y + 134, 300, 362)
        if self.phone_tab == "swipe" and card.collidepoint(pos) and not self.gs.phone_off:
            self.drag_start = pos[0]

    def do_swipe(self, right):
        if self.card is None:
            return
        res = actions.swipe(self.gs, self.card, right)
        if isinstance(res, str):
            self.show_toast(res)
        elif res:
            self.show_toast(f"It's a match with {self.card.name}!", GOOD)
        self.card, self.drag_x = None, 0

    # ================================================================ batting mini-game
    PLATE = (550 + OX, 640)
    RELEASE = (550 + OX, 300)

    def start_batting(self, mode):
        gs = self.gs
        if mode == "practice":
            if gs.money < baseball.PRACTICE:
                return self.show_toast(f"Batting practice costs ${baseball.PRACTICE}.")
            if gs.energy < 15:
                return self.show_toast("Too tired to swing a bat.")
            gs.money -= baseball.PRACTICE
            self.ab = baseball.AtBat("practice")
        elif mode == "tryout":
            err = baseball.can_tryout(gs)
            if err:
                return self.show_toast(err)
            self.ab = baseball.AtBat("tryout", pitches_left=baseball.TRYOUT_PITCHES)
        else:
            if not baseball.game_on(gs) or gs.played_today:
                return self.show_toast("No game right now.")
            if not gs.on_ballers:
                return self.show_toast("You're not on the team. Try out at home plate first!")
            self.ab = baseball.AtBat("game")
        self.ab.new_pitch(gs.rng)
        self.ab.swing_t = -1.0
        self.popup = None
        self.bat_phase, self.bat_t0, self.pitch_t, self.swing_t0 = "windup", pygame.time.get_ticks(), 0.0, None
        self.hit_anim = None
        self.scene = "batting"

    def update_batting(self):
        ab, now = self.ab, pygame.time.get_ticks()
        if self.bat_phase == "windup" and now - self.bat_t0 > 900:
            self.bat_phase, self.bat_t0 = "pitch", now
        elif self.bat_phase == "pitch":
            self.pitch_t = (now - self.bat_t0) / 1000 / baseball.PITCHES[ab.pitch]
            if self.pitch_t > 1.12:
                baseball.resolve(ab, "taken")
                self.bat_phase, self.result_until = "result", now + 1300
        elif self.bat_phase == "result" and now > self.result_until:
            if ab.done:
                return self.end_batting()
            ab.new_pitch(self.gs.rng)
            ab.swing_t, ab.timing = -1.0, ""
            self.bat_phase, self.bat_t0, self.pitch_t, self.swing_t0, self.hit_anim = "windup", now, 0.0, None, None

    def swing(self):
        now = pygame.time.get_ticks()
        if self.swing_t0 and now - self.swing_t0 < 250:
            return
        self.swing_t0 = now
        if self.bat_phase != "pitch" or self.ab.swung:
            return
        ab = self.ab
        ab.swung = True
        outcome = baseball.judge_swing(ab, self.pitch_t, self.gs)
        baseball.resolve(ab, outcome)
        if outcome in ("homer", "double", "single", "foul"):
            spread = {"homer": 0, "double": 140, "single": 260, "foul": 520}[outcome]
            self.hit_anim = (outcome, now, self.gs.rng.choice((-1, 1)) * self.gs.rng.uniform(0.3, 1) * spread,
                             self.ball_pos(self.pitch_t))
        self.bat_phase, self.result_until = "result", now + 1500

    def end_batting(self):
        gs, ab = self.gs, self.ab
        if ab.mode == "game":
            ab.at_bats_left = 0
        baseball.finish(gs, ab)
        self.scene = "world"
        self.toast_until = 0
        self.after_action()

    def ball_pos(self, t):
        ab = self.ab
        (x0, y0), (x1, y1) = self.RELEASE, self.PLATE
        t = max(0.0, t)
        x = x0 + (x1 - x0) * t
        if ab.pitch == "Curveball":
            x += math.sin(math.pi * min(t, 1)) * 70
        if not ab.is_strike:
            x += (110 if (hash(ab.pitch) + ab.strikes + ab.balls) % 2 else -110) * t ** 2
        y = y0 + (y1 - 50 - y0) * t ** 1.15
        return x, y

    def batting_bg(self, mode=None):
        mode = mode or self.ab.mode
        key = ("batting_bg", mode)
        bg = scenery._cache.get(key)
        if bg is None:
            bg = pygame.Surface((W, H))
            C = 550 + OX
            night = mode == "game"
            scenery.grad(bg, (0, 0, W, 170), (40, 30, 80) if night else (120, 180, 235),
                         (230, 120, 110) if night else (200, 225, 245))
            stands = scenery.crowd_surface(("ballpark", night), (W, 125), 5, 0.17, (120, 125, 140), (90, 95, 110),
                                           (60, 110, 200))
            bg.blit(stands, (0, 38))
            scenery.grad(bg, (0, 160, W, 40), (40, 100, 60), (30, 80, 50))
            for i, ad in enumerate(["GENITOPIA", "BEAN'S DINER", "WRAP IT UP!", "SCREW & NAIL", "CLUB VELVET"]):
                t = scenery.font(14).render(ad, True, (240, 240, 220))
                bg.blit(t, t.get_rect(center=(W // 10 + i * W // 5, 180)))
            scenery.grad(bg, (0, 200, W, H - 200), (90, 160, 80), (60, 130, 60))
            for i in range(-10, 12):                     # mowing stripes in perspective
                pts = [(C + i * 30, 200), (C + (i + 0.5) * 30, 200), (C + (i + 0.5) * 160, H), (C + i * 160, H)]
                tmp = pygame.Surface((W, H), pygame.SRCALPHA)
                pygame.draw.polygon(tmp, (255, 255, 255, 12), pts)
                bg.blit(tmp, (0, 0))
            pygame.draw.polygon(bg, (195, 145, 95), [(C, 250), (C + 350, 470), (C, 720), (C - 350, 470)])
            pygame.draw.polygon(bg, (85, 155, 80), [(C, 330), (C + 230, 470), (C, 600), (C - 230, 470)])
            pygame.draw.ellipse(bg, (185, 135, 88), (C - 50, 280, 100, 40))
            for x, y in ((C + 350, 470), (C, 250), (C - 350, 470)):
                pygame.draw.rect(bg, (250, 250, 250), (x - 9, y - 6, 18, 12), border_radius=2)
            pygame.draw.ellipse(bg, (185, 135, 88), (C - 120, 600, 240, 80))
            px, py = self.PLATE
            pygame.draw.polygon(bg, (250, 250, 250), [(px - 22, py - 8), (px + 22, py - 8), (px + 22, py + 2), (px, py + 12), (px - 22, py + 2)])
            scenery._cache[key] = bg
        return bg

    def draw_bat(self, pivot, angle):
        s = self.screen
        for i in range(26):
            k = i / 25
            r = 5 + 6 * k ** 1.6
            x = pivot[0] + math.cos(angle) * 150 * k
            y = pivot[1] + math.sin(angle) * 150 * k
            pygame.draw.circle(s, shade((200, 150, 90), 0.85 + 0.25 * k), (x, y), r)
        pygame.draw.circle(s, (60, 60, 70), pivot, 7)

    def draw_batting(self, mouse):
        s, gs, ab, now = self.screen, self.gs, self.ab, pygame.time.get_ticks()
        s.blit(self.batting_bg(), (0, 0))
        if ab.mode == "practice":                       # pitching machine
            scenery.grad(s, (OX + 515, 262, 70, 46), (120, 125, 135), (80, 85, 95), 10)
            pygame.draw.circle(s, (40, 40, 46), (OX + 550, 284), 16)
            pygame.draw.circle(s, (180, 185, 195), (OX + 550, 284), 6)
        else:
            lean = 6 if self.bat_phase == "windup" and (now - self.bat_t0) > 500 else 0
            draw_character(s, Character("penis", "Pitcher", "Tan", "Black", "cap"), (OX + 550 + lean, 318), 0.36,
                           ticks=self.ticks)
        if self.bat_phase == "pitch" or (self.bat_phase == "result" and not self.hit_anim and self.pitch_t < 1.25):
            t = min(self.pitch_t, 1.2)
            x, y = self.ball_pos(t)
            r = 3 + 10 * t
            scenery.alpha_ellipse(s, (0, 0, 0, 60), (x - r, self.PLATE[1] - 50 + (y - 300) * 0.1 + 40 * t, r * 2, r * 0.7))
            scenery.ball(s, (250, 250, 245), (x, y), r, light=1.0, dark=0.8, steps=6)
            pygame.draw.arc(s, (200, 40, 40), (x - r * 0.8, y - r * 0.8, r * 1.6, r * 1.6), 0.3, 1.8, max(1, int(r / 5)))
        if self.hit_anim:
            outcome, t0, dx, (hx, hy) = self.hit_anim
            k = min(1.0, (now - t0) / 900)
            x = hx + dx * k
            y = hy - (hy - (40 if outcome == "homer" else 220)) * k - math.sin(math.pi * k) * 120
            r = max(2, 13 * (1 - k * 0.85))
            scenery.ball(s, (250, 250, 245), (x, y), r, light=1.0, dark=0.8, steps=5)
        zone = pygame.Rect(self.PLATE[0] - 60, self.PLATE[1] - 150, 120, 110)
        scenery.alpha_rect(s, (255, 255, 255, 28), zone, 6)
        pygame.draw.rect(s, (255, 255, 255), zone, 2, border_radius=6)
        if self.bat_phase in ("windup", "pitch"):         # the catcher's mitt shows where it's going
            tx, ty = self.ball_pos(1.0)
            col = (120, 230, 140) if ab.is_strike else (255, 120, 100)
            k = 0.5 + 0.5 * math.sin(now / 120)
            pygame.draw.circle(s, col, (tx, ty), 16 + 4 * k, 3)
            lbl = F(13).render("STRIKE" if ab.is_strike else "BALL - let it go", True, col)
            s.blit(lbl, lbl.get_rect(center=(tx, ty - 30)))
        draw_character(s, gs.character, (OX + 400, 715), 0.95, gs.mood, gs.energy, gs.hygiene, ticks=self.ticks,
                       piercings=gs.piercings, belly=gs.belly_stage, fat=gs.fat_level, muscle=gs.muscle_level,
                       tattoos=gs.tattoos, pubes=body.look(gs))
        pivot = (OX + 452, 560)
        swing_k = min(1.0, (now - self.swing_t0) / 160) if self.swing_t0 else 0
        self.draw_bat(pivot, -2.2 + swing_k * 2.9)
        box = pygame.Rect(16, 16, 330, 132)
        panel(s, box, 200, 14)
        title = {"practice": "Batting practice", "tryout": "Ballers tryout"}.get(ab.mode, f"Ballers vs {baseball.opponent(gs)}")
        s.blit(F(18).render(title, True, ACCENT), (box.x + 14, box.y + 10))
        left = f"Pitches left: {ab.pitches_left}" if ab.mode != "game" else f"At-bats left: {ab.at_bats_left}"
        if ab.mode == "tryout":
            left += f" · score {baseball.tryout_score(gs, ab):.1f}/{baseball.TRYOUT_PASS:.0f}"
        s.blit(F(16).render(f"Balls {ab.balls} · Strikes {ab.strikes}", True, TEXT), (box.x + 14, box.y + 40))
        s.blit(F(16).render(left, True, TEXT), (box.x + 14, box.y + 64))
        hits = ", ".join(ab.hits) if ab.hits else "no hits yet"
        s.blit(F(14, False).render(f"Hits: {hits}", True, MUTED), (box.x + 14, box.y + 92))
        if self.bat_phase in ("pitch", "result"):
            t = F(18).render(ab.pitch + ("" if ab.is_strike else " (outside)"), True, (255, 255, 255))
            s.blit(t, t.get_rect(center=(OX + 550, 240)))
        if self.bat_phase == "result" and ab.result:
            good = any(w in ab.result for w in ("HOME", "Double", "hit", "base"))
            t = F(44).render(ab.result, True, (255, 220, 90) if good else (255, 255, 255))
            r = t.get_rect(center=(W // 2, 360))
            scenery.alpha_rect(s, (0, 0, 0, 120), r.inflate(40, 20), 14)
            s.blit(t, r)
        self.draw_timing_meter()
        hint = F(15, False).render("SPACE or click to swing when the ball hits the GREEN zone · let BALLS go by · Esc to leave",
                                   True, TEXT)
        hr = hint.get_rect(center=(W // 2, H - 22))
        scenery.alpha_rect(s, (0, 0, 0, 120), hr.inflate(24, 10), 10)
        s.blit(hint, hr)

    def draw_timing_meter(self):
        """A bar showing the pitch coming in, the sweet spot (wider with better hand-eye) and your swing."""
        s, ab = self.screen, self.ab
        bar = pygame.Rect(W // 2 - 260, H - 70, 520, 18)
        scenery.alpha_rect(s, (0, 0, 0, 140), bar.inflate(12, 12), 10)
        lo, hi = 0.55, 1.15

        def px(t):
            return bar.x + (min(hi, max(lo, t)) - lo) / (hi - lo) * bar.w
        w = baseball.window(self.gs)
        x0, x1 = px(baseball.SWEET - w * 0.72), px(baseball.SWEET + w * 0.72)
        scenery.alpha_rect(s, (240, 200, 70, 150), (px(baseball.SWEET - w), bar.y, px(baseball.SWEET + w) - px(baseball.SWEET - w), bar.h), 6)
        scenery.alpha_rect(s, (90, 220, 120, 230), (x0, bar.y, x1 - x0, bar.h), 6)
        pygame.draw.line(s, (255, 255, 255), (px(baseball.SWEET), bar.y - 4), (px(baseball.SWEET), bar.bottom + 4), 2)
        if self.bat_phase == "pitch":
            pygame.draw.circle(s, (250, 250, 245), (px(self.pitch_t), bar.centery), 8)
        if ab.swing_t >= 0 and self.bat_phase == "result":
            sx = px(ab.swing_t)
            pygame.draw.line(s, (255, 90, 90), (sx, bar.y - 8), (sx, bar.bottom + 8), 4)
            t = F(16).render(ab.timing.upper(), True, (255, 230, 120) if ab.timing.startswith("perfect") else (255, 255, 255))
            s.blit(t, t.get_rect(center=(sx, bar.y - 20)))

    def key_batting(self, e):
        if e.key in (pygame.K_SPACE, pygame.K_RETURN):
            self.swing()
        elif e.key == pygame.K_ESCAPE:
            self.end_batting()

    def click_batting(self, pos):
        self.swing()

    # ================================================================= over
    def draw_over(self, mouse):
        gs = self.gs
        self.backdrop()
        t = F(52).render("You died" if gs.dead else "Game over", True, BAD if gs.dead else ACCENT)
        self.screen.blit(t, t.get_rect(center=(W // 2, 70)))
        r = F(20, False).render(gs.end_reason, True, TEXT)
        self.screen.blit(r, r.get_rect(center=(W // 2, 118)))
        draw_character(self.screen, gs.character, (W // 2 - (40 if gs.baby else 0), 420), 0.8, gs.mood, gs.energy,
                       gs.hygiene, gs.infection is not None, self.ticks, gs.piercings, gs.belly_stage,
                       fat=gs.fat_level, muscle=gs.muscle_level, uniform=self.uniform(), medals=gs.medals,
               rank=military.insignia(gs), tattoos=gs.tattoos, pubes=body.look(gs))
        if gs.baby:
            draw_baby(self.screen, gs.baby, (W // 2 + 90, 420), 1.0, self.ticks)
        lines = [
            f"Days lived: {gs.day} (age {gs.age})",
            f"Hookups: {gs.total_hookups}  (with condom: {gs.protected_hookups})",
            f"Infections caught: {gs.infections_caught}   Piercings: {len(gs.piercings)}",
            (f"Kids: {', '.join(k.name for k in gs.kids)}" if gs.kids else "No kids (yet)") + (f"   Medals: {len(gs.medals)}" if gs.medals else ""),
            f"SCORE: {gs.score()}",
        ]
        for i, line in enumerate(lines):
            surf = F(19, i == 4).render(line, True, TEXT if i < 4 else GOOD)
            self.screen.blit(surf, surf.get_rect(center=(W // 2, 470 + i * 30)))
        Button((W // 2 - 100, 640, 200, 52), "Play again", color=(150, 55, 100)).draw(self.screen, mouse)

    def click_over(self, pos):
        if pygame.Rect(W // 2 - 100, 640, 200, 52).collidepoint(pos):
            self.char = Character(self.char.kind, self.char.name, self.char.body_color, self.char.hair_color)
            self.scene = "setup"

    # ================================================================= misc
    def show_toast(self, msg, color=BAD):
        self.toast, self.toast_color = msg, color
        self.toast_until = pygame.time.get_ticks() + 2600

    def draw_toast(self):
        if pygame.time.get_ticks() > self.toast_until:
            return
        t = F(18).render(self.toast, True, (255, 255, 255))
        r = t.get_rect(center=(W // 2, 112))
        scenery.alpha_rect(self.screen, (0, 0, 0, 80), r.inflate(34, 20).move(0, 3), 12)
        scenery.grad(self.screen, r.inflate(34, 20), shade(self.toast_color, 1.1), shade(self.toast_color, 0.85), 12)
        self.screen.blit(t, r)

    def drag_active(self):
        return self.scene == "world" and self.phone_open and self.drag_start is not None

    def frame(self, events_, dt=1 / 60):
        self.ticks = pygame.time.get_ticks()
        mouse = pygame.mouse.get_pos()
        for e in events_:
            if e.type == pygame.QUIT:
                self.running = False
            elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                getattr(self, f"click_{self.scene}")(e.pos)
            elif e.type == pygame.MOUSEMOTION and self.scene == "range":
                self.mouse_range(e.pos)
            elif e.type == pygame.MOUSEMOTION and self.drag_active():
                self.drag_x = e.pos[0] - self.drag_start
            elif e.type == pygame.MOUSEBUTTONUP and e.button == 1 and self.drag_active():
                if abs(self.drag_x) > 100:
                    self.do_swipe(self.drag_x > 0)
                self.drag_start, self.drag_x = None, 0
            elif e.type == pygame.KEYDOWN and e.key == pygame.K_F11 and sys.platform != "emscripten":
                pygame.display.toggle_fullscreen()
            elif e.type == pygame.KEYDOWN and hasattr(self, f"key_{self.scene}"):
                getattr(self, f"key_{self.scene}")(e)
        if self.scene == "world":
            self.move(dt)
            self.after_action()
        elif self.scene == "batting":
            self.update_batting()
        elif self.scene == "watch":
            self.update_watch()
        elif hasattr(self, f"update_{self.scene}"):
            getattr(self, f"update_{self.scene}")()
        self.screen.fill(BG)
        getattr(self, f"draw_{self.scene}")(mouse)
        if self.gs and self.gs.drunk >= 15 and self.scene not in ("setup", "over"):
            self.drunk_vision()
        self.draw_toast()
        pygame.display.flip()

    def drunk_vision(self):
        """Seeing double, swaying and a warm haze, stronger the drunker you are."""
        k = min(1.0, (self.gs.drunk - 10) / 80)
        t = self.ticks / 1000
        base = self.screen.copy()
        sx, sy = math.sin(t * 1.3) * 14 * k, math.cos(t * 0.9) * 8 * k
        self.screen.fill((0, 0, 0))
        self.screen.blit(base, (sx, sy))
        ghost = base.copy()
        ghost.set_alpha(int(40 + 70 * k))
        self.screen.blit(ghost, (sx + math.sin(t * 2.1) * 22 * k + 10 * k, sy + math.cos(t * 1.7) * 10 * k))
        haze = pygame.Surface((W, H), pygame.SRCALPHA)
        haze.fill((255, 170, 90, int(18 + 40 * k)))
        self.screen.blit(haze, (0, 0))
        if k > 0.4:                                   # dark tunnel vision at the edges
            v = scenery._cache.get(("vignette", W, H))
            if v is None:
                v = pygame.Surface((W, H), pygame.SRCALPHA)
                for i in range(40):
                    pygame.draw.rect(v, (0, 0, 0, 6), (i * 8, i * 5, W - i * 16, H - i * 10), 14)
                scenery._cache[("vignette", W, H)] = v
            v2 = v.copy()
            v2.set_alpha(int(255 * (k - 0.4) / 0.6))
            self.screen.blit(v2, (0, 0))

    async def run(self):
        while self.running:
            dt = self.clock.tick(60) / 1000
            self.frame(pygame.event.get(), min(dt, 0.05))
            await asyncio.sleep(0)  # lets the browser build breathe each frame
        pygame.quit()


def main():
    asyncio.run(App().run())
