"""A short work mini-game for every job, so each shift is something you actually do.

Each game runs ~40 seconds and turns your score into a 0..1 performance that pays the shift through
jobs.work(gs, performance) (via WorkMixin.finish_shift). Mixed into ui.App.
"""
from __future__ import annotations

import math
import random

import pygame

from . import scenery
from .art import draw_character, shade
from .model import BODY_COLORS, HAIR_COLORS, Character

GAME_SECONDS = 40
# game: (title, score needed for a perfect shift, instructions)
GAMES = {
    "filing": ("Office: file the paperwork", 18, "Send each document to the right tray: click it or press 1 / 2 / 3"),
    "approve": ("Manager: approve or reject", 16, "Approve (A) projects that make more than they cost; reject (D) the rest"),
    "pharmacy": ("Pharmacy: fill the orders", 16, "Click the product the customer asks for"),
    "pierce": ("Apprentice: steady hands", 12, "Press SPACE when the needle is right over the marked dot"),
    "pour": ("Bartender: pour the perfect pint", 12, "HOLD SPACE (or mouse) to pour, let go inside the green band"),
    "reps": ("Trainer: count the reps", 28, "Press the arrow key shown before your client drops the weight"),
    "count": ("Dealer: count the hands", 16, "Click the right total (or press 1 / 2 / 3). Aces count as 1 or 11"),
    "hotdog": ("Concessions: hot dog toss", 22, "Click fans with their hands up to toss them a hot dog"),
    "trade": ("Broker: buy low, sell high", 60, "Press B to buy, S to sell (or click the buttons). Make a profit!"),
    "triage": ("Nurse: triage the patients", 16, "Pick the right treatment: 1 Bandage · 2 Ice pack · 3 Medicine · 4 Doctor"),
    "channel": ("Navigate the harbor channel", 20, "A / D to steer between the red and green buoys. Miss the rocks"),
    "sonar": ("Sonar watch", 14, "Click RED contacts (enemy subs) while they glow. Leave whales and fish alone"),
    "scan": ("Checkout: scan the groceries", 26, "Click each item on the belt before it falls off the end"),
    "pitch": ("Close the deal", 14, "Pick the pitch that fits the customer (click or 1-4)"),
    "trim": ("Barber: trim to the stencil", 3, "Hold the mouse over hair OUTSIDE the dotted shape. Don't cut inside it!"),
}


def _ui():
    from . import ui
    return ui


def _random_look(rng, acc=""):
    return Character(rng.choice(("penis", "vagina")), "Customer", rng.choice(list(BODY_COLORS)),
                     rng.choice([h for h in HAIR_COLORS if h != "Gray"]), acc)


class JobGamesMixin:
    def jg_start(self, game):
        self.jg = {"game": game, "score": 0, "miss": 0, "rng": random.Random(self.gs.rng.random()),
                   "msg": "", "msg_until": 0, "last": pygame.time.get_ticks()}
        getattr(self, f"jg_init_{game}")()
        self.scene = f"job_{game}"

    def jg_left(self):
        return max(0.0, GAME_SECONDS - (pygame.time.get_ticks() - self.shift_t0) / 1000)

    def jg_flash(self, text, good=True):
        self.jg["msg"], self.jg["good"], self.jg["msg_until"] = text, good, pygame.time.get_ticks() + 900

    def jg_hit(self, text="Nice!"):
        self.jg["score"] += 1
        self.jg_flash(text, True)

    def jg_miss(self, text="Oops!"):
        self.jg["miss"] += 1
        self.jg_flash(text, False)

    def jg_perf(self):
        g = self.jg
        target = GAMES[g["game"]][1]
        if g["game"] == "trade":
            return max(0.0, min(1.0, g["profit"] / target))
        if g["game"] == "trim":
            return max(0.0, min(1.0, g["quality"] / target))
        return max(0.0, min(1.0, (g["score"] - g["miss"] * 0.5) / target))

    def jg_tick(self):
        g = self.jg
        now = pygame.time.get_ticks()
        g["dt"] = min(0.05, (now - g["last"]) / 1000)
        g["last"] = now
        if self.jg_left() <= 0:
            title = GAMES[g["game"]][0]
            self.gs.say(f"{title}: {g['score']} done, {g['miss']} slip-ups.")
            return self.finish_shift(self.jg_perf(), "Practice: {pct}%.")
        getattr(self, f"jg_update_{g['game']}", lambda: None)()

    def jg_draw(self, mouse):
        U = _ui()
        s, g = self.screen, self.jg
        getattr(self, f"jg_draw_{g['game']}")(mouse)
        title, target, how = GAMES[g["game"]]
        self._timer_bar(GAME_SECONDS, title)
        box = pygame.Rect(16, 16, 250, 60)
        U.panel(s, box, 200, 12)
        if g["game"] == "trade":
            line = f"Profit ${g['profit']:.0f} / ${target}"
        elif g["game"] == "trim":
            line = f"Clients done {g['score']} · quality {g['quality']:.1f}/{target}"
        else:
            line = f"Done {g['score']}/{target} · slips {g['miss']}"
        s.blit(U.F(17).render(line, True, (255, 220, 90)), (box.x + 12, box.y + 10))
        s.blit(U.F(13, False).render(f"{int(self.jg_perf() * 100)}% shift rating", True, U.TEXT), (box.x + 12, box.y + 36))
        if pygame.time.get_ticks() < g["msg_until"]:
            t = U.F(26).render(g["msg"], True, (140, 240, 150) if g.get("good") else (255, 120, 110))
            r = t.get_rect(center=(U.W // 2, 120))
            scenery.alpha_rect(s, (0, 0, 0, 150), r.inflate(26, 12), 10)
            s.blit(t, r)
        self._hint_bar(how)

    def jg_click(self, pos):
        fn = getattr(self, f"jg_click_{self.jg['game']}", None)
        if fn:
            fn(pos)

    def jg_key(self, e):
        fn = getattr(self, f"jg_key_{self.jg['game']}", None)
        if fn:
            fn(e)

    def _bg(self, top, bottom):
        U = _ui()
        scenery.grad(self.screen, (0, 0, U.W, U.H), top, bottom)

    def _button(self, rect, label, col, mouse, sub=""):
        U = _ui()
        b = U.Button(rect, label, sub, color=col, size=18)
        b.draw(self.screen, mouse)
        return b

    # ================================================================ office: filing
    TRAYS = [("Invoices", (220, 80, 80)), ("Memos", (80, 130, 220)), ("Contracts", (80, 180, 110))]

    def jg_init_filing(self):
        self.jg["doc"] = None
        self._new_doc()

    def _new_doc(self):
        g = self.jg
        g["doc"] = {"tray": g["rng"].randrange(3), "t0": pygame.time.get_ticks(),
                    "dur": max(1600, 3200 - g["score"] * 80)}

    def jg_update_filing(self):
        d = self.jg["doc"]
        if pygame.time.get_ticks() - d["t0"] > d["dur"]:
            self.jg_miss("Too slow! The boss saw that.")
            self._new_doc()

    def _tray_rects(self):
        U = _ui()
        return [pygame.Rect(U.W // 2 - 420 + i * 290, 470, 250, 140) for i in range(3)]

    def jg_draw_filing(self, mouse):
        U = _ui()
        s = self.screen
        self._bg((200, 205, 215), (150, 155, 165))
        scenery.grad(s, (0, 440, U.W, 300), (150, 115, 80), (110, 82, 55))
        for (name, col), r in zip(self.TRAYS, self._tray_rects()):
            scenery.grad(s, r, shade(col, 1.1), shade(col, 0.75), 10)
            t = U.F(20).render(f"{self._tray_rects().index(r) + 1}. {name}", True, (255, 255, 255))
            s.blit(t, t.get_rect(center=(r.centerx, r.bottom - 26)))
        d = self.jg["doc"]
        name, col = self.TRAYS[d["tray"]]
        page = pygame.Rect(U.W // 2 - 110, 150, 220, 270)
        scenery.alpha_rect(s, (0, 0, 0, 50), page.move(6, 8), 6)
        scenery.grad(s, page, (252, 252, 248), (230, 230, 225), 6)
        pygame.draw.rect(s, col, (page.x, page.y, page.w, 40), border_top_left_radius=6, border_top_right_radius=6)
        s.blit(U.F(20).render(name.upper()[:-1], True, (255, 255, 255)), (page.x + 14, page.y + 8))
        for i in range(8):
            pygame.draw.rect(s, (200, 200, 205), (page.x + 18, page.y + 60 + i * 24, page.w - 36 - (i % 3) * 30, 8),
                             border_radius=4)
        left = 1 - (pygame.time.get_ticks() - d["t0"]) / d["dur"]
        pygame.draw.rect(s, (60, 160, 90), (page.x, page.bottom + 8, page.w * max(0, left), 6), border_radius=3)

    def _file(self, i):
        if i == self.jg["doc"]["tray"]:
            self.jg_hit("Filed!")
        else:
            self.jg_miss("Wrong tray!")
        self._new_doc()

    def jg_click_filing(self, pos):
        for i, r in enumerate(self._tray_rects()):
            if r.collidepoint(pos):
                return self._file(i)

    def jg_key_filing(self, e):
        if pygame.K_1 <= e.key <= pygame.K_3:
            self._file(e.key - pygame.K_1)

    # ================================================================ manager: approve or reject
    def jg_init_approve(self):
        self._new_proposal()

    def _new_proposal(self):
        rng = self.jg["rng"]
        cost = rng.randint(2, 40) * 1000
        profit = cost + rng.choice((-1, 1)) * rng.randint(1, 15) * 1000
        what = rng.choice(["New coffee machine", "Rebrand the logo (again)", "Team-building trip to the casino",
                           "Hire three interns", "Buy Big Johnson pickups for sales", "Office hot tub",
                           "Expand to Pubeville", "AI-powered stapler", "Billboard by the bus stop"])
        self.jg["prop"] = {"what": what, "cost": cost, "profit": max(0, profit)}

    def _decide(self, approve):
        p = self.jg["prop"]
        good = p["profit"] > p["cost"]
        if approve == good:
            self.jg_hit("Smart call!" if approve else "Dodged a bad one!")
        else:
            self.jg_miss("That one loses money!" if approve else "You passed on a winner!")
        self._new_proposal()

    def _approve_btns(self):
        U = _ui()
        return pygame.Rect(U.W // 2 - 260, 520, 240, 64), pygame.Rect(U.W // 2 + 20, 520, 240, 64)

    def jg_draw_approve(self, mouse):
        U = _ui()
        s, p = self.screen, self.jg["prop"]
        self._bg((60, 70, 90), (30, 34, 46))
        card = pygame.Rect(U.W // 2 - 300, 170, 600, 300)
        scenery.grad(s, card, (250, 250, 252), (225, 228, 235), 16)
        s.blit(U.F(28).render(p["what"], True, (40, 40, 60)), (card.x + 30, card.y + 30))
        s.blit(U.F(24).render(f"Costs:            ${p['cost']:,}", True, (190, 60, 60)), (card.x + 30, card.y + 120))
        s.blit(U.F(24).render(f"Expected return:  ${p['profit']:,}", True, (40, 140, 80)), (card.x + 30, card.y + 170))
        a, d = self._approve_btns()
        self._button(a, "A · APPROVE", (60, 150, 90), mouse)
        self._button(d, "D · REJECT", (170, 60, 70), mouse)

    def jg_click_approve(self, pos):
        a, d = self._approve_btns()
        if a.collidepoint(pos):
            self._decide(True)
        elif d.collidepoint(pos):
            self._decide(False)

    def jg_key_approve(self, e):
        if e.key in (pygame.K_a, pygame.K_LEFT):
            self._decide(True)
        elif e.key in (pygame.K_d, pygame.K_RIGHT):
            self._decide(False)

    # ================================================================ pharmacy clerk: fill the order
    PRODUCTS = [("Condoms", (230, 80, 140)), ("Pregnancy test", (120, 180, 230)), ("Painkillers", (240, 200, 70)),
                ("Baby formula", (250, 250, 240)), ("Vitamins", (240, 140, 60)), ("Cough syrup", (150, 90, 200))]

    def jg_init_pharmacy(self):
        self._new_order()

    def _new_order(self):
        g = self.jg
        g["want"] = g["rng"].randrange(len(self.PRODUCTS))
        g["look"] = _random_look(g["rng"])
        g["t0"] = pygame.time.get_ticks()

    def _shelf_rects(self):
        return [pygame.Rect(130 + i * 175, 470, 150, 160) for i in range(len(self.PRODUCTS))]

    def jg_update_pharmacy(self):
        if pygame.time.get_ticks() - self.jg["t0"] > 4500:
            self.jg_miss("The customer gave up and left.")
            self._new_order()

    def jg_draw_pharmacy(self, mouse):
        U = _ui()
        s, g = self.screen, self.jg
        self._bg((235, 245, 240), (190, 210, 200))
        draw_character(s, g["look"], (300, 380), 0.7, ticks=self.ticks)
        bubble = pygame.Rect(420, 170, 420, 90)
        scenery.grad(s, bubble, (255, 255, 255), (235, 235, 240), 20)
        s.blit(U.F(26).render(f"\"I need {self.PRODUCTS[g['want']][0].lower()}, please!\"", True, (40, 40, 60)),
               (bubble.x + 20, bubble.y + 28))
        scenery.grad(s, (100, 440, U.W - 200, 220), (60, 160, 100), (40, 120, 75), 12)
        for (name, col), r in zip(self.PRODUCTS, self._shelf_rects()):
            hover = r.collidepoint(mouse)
            scenery.grad(s, r, (250, 250, 250) if not hover else (255, 255, 220), (225, 225, 225), 10)
            scenery.grad(s, (r.centerx - 30, r.y + 20, 60, 80), shade(col, 1.1), shade(col, 0.8), 8)
            t = U.F(14).render(name, True, (40, 40, 60))
            s.blit(t, t.get_rect(center=(r.centerx, r.bottom - 24)))

    def jg_click_pharmacy(self, pos):
        for i, r in enumerate(self._shelf_rects()):
            if r.collidepoint(pos):
                if i == self.jg["want"]:
                    self.jg_hit("Here you go!")
                else:
                    self.jg_miss("That's not what they asked for!")
                return self._new_order()

    # ================================================================ piercing apprentice: steady hands
    def jg_init_pierce(self):
        self._new_spot()

    def _new_spot(self):
        g = self.jg
        g["dot"] = (g["rng"].randint(420, 860), g["rng"].randint(260, 460))
        g["phase"] = 0.0
        g["speed"] = 1.6 + g["score"] * 0.2

    def jg_update_pierce(self):
        self.jg["phase"] += self.jg["dt"] * self.jg["speed"]

    def _needle(self):
        x, y = self.jg["dot"]
        return x + math.sin(self.jg["phase"]) * 160, y

    def jg_draw_pierce(self, mouse):
        s, g = self.screen, self.jg
        self._bg((70, 66, 76), (40, 38, 46))
        x, y = g["dot"]
        pygame.draw.ellipse(s, (225, 180, 150), (x - 240, y - 150, 480, 300))
        pygame.draw.ellipse(s, (210, 160, 130), (x - 200, y - 110, 400, 220))
        pygame.draw.circle(s, (200, 40, 60), (x, y), 7)
        pygame.draw.circle(s, (200, 40, 60), (x, y), 16, 2)
        nx, ny = self._needle()
        pygame.draw.line(s, (220, 225, 235), (nx, ny - 120), (nx, ny - 6), 4)
        pygame.draw.circle(s, (255, 255, 255), (nx, ny - 6), 3)

    def _poke(self):
        nx, _ = self._needle()
        if abs(nx - self.jg["dot"][0]) < 18:
            self.jg_hit("Perfect placement!")
        else:
            self.jg_miss("Crooked! The client winces.")
        self._new_spot()

    def jg_click_pierce(self, pos):
        self._poke()

    def jg_key_pierce(self, e):
        if e.key == pygame.K_SPACE:
            self._poke()

    # ================================================================ bartender: pour the perfect pint
    def jg_init_pour(self):
        self._new_glass()

    def _new_glass(self):
        g = self.jg
        lo = g["rng"].uniform(0.62, 0.82)
        g["fill"], g["band"], g["pouring"] = 0.0, (lo, lo + 0.1), False
        g["drink"] = g["rng"].choice([("Pint of lager", (240, 190, 60)), ("Rosé", (240, 140, 160)),
                                      ("Stout", (50, 30, 20)), ("Blue lagoon", (70, 150, 230))])

    def jg_update_pour(self):
        g = self.jg
        k = pygame.key.get_pressed()
        held = k[pygame.K_SPACE] or pygame.mouse.get_pressed()[0]
        if held:
            g["pouring"] = True
            g["fill"] += g["dt"] * 0.55
            if g["fill"] >= 1.0:
                self.jg_miss("It overflowed all over the bar!")
                self._new_glass()
        elif g["pouring"]:
            lo, hi = g["band"]
            if lo <= g["fill"] <= hi:
                self.jg_hit(f"{g['drink'][0]}: perfect pour!")
            else:
                self.jg_miss("Short pour! The customer frowns.")
            self._new_glass()

    def jg_draw_pour(self, mouse):
        U = _ui()
        s, g = self.screen, self.jg
        self._bg((60, 35, 70), (25, 15, 32))
        scenery.grad(s, (0, 560, U.W, 160), (120, 80, 50), (80, 52, 32))
        glass = pygame.Rect(U.W // 2 - 70, 250, 140, 300)
        scenery.alpha_rect(s, (255, 255, 255, 50), glass, 14)
        lo, hi = g["band"]
        band = pygame.Rect(glass.x - 12, glass.bottom - glass.h * hi, glass.w + 24, glass.h * (hi - lo))
        scenery.alpha_rect(s, (90, 220, 110, 120), band, 4)
        h = glass.h * min(1, g["fill"])
        col = g["drink"][1]
        scenery.grad(s, (glass.x + 6, glass.bottom - h, glass.w - 12, h), shade(col, 1.1), shade(col, 0.8), 10)
        if g["fill"] > 0.05:
            scenery.alpha_rect(s, (255, 250, 235, 220), (glass.x + 6, glass.bottom - h - 10, glass.w - 12, 14), 6)
        if g["pouring"]:
            pygame.draw.rect(s, col, (glass.centerx - 5, 130, 10, glass.bottom - h - 130))
        scenery.grad(s, (glass.centerx - 50, 90, 100, 40), (190, 190, 200), (130, 130, 140), 8)
        s.blit(U.F(22).render(g["drink"][0], True, (255, 255, 255)), (glass.right + 40, glass.y))

    # ================================================================ trainer: rep counter
    ARROWS = {pygame.K_UP: "UP", pygame.K_DOWN: "DOWN", pygame.K_LEFT: "LEFT", pygame.K_RIGHT: "RIGHT"}

    def jg_init_reps(self):
        self.jg["look"] = _random_look(self.jg["rng"], "headband")
        self._new_rep()

    def _new_rep(self):
        g = self.jg
        g["want"] = g["rng"].choice(list(self.ARROWS))
        g["t0"] = pygame.time.get_ticks()
        g["dur"] = max(700, 1500 - g["score"] * 25)

    def jg_update_reps(self):
        if pygame.time.get_ticks() - self.jg["t0"] > self.jg["dur"]:
            self.jg_miss("Your client dropped the bar!")
            self._new_rep()

    def jg_draw_reps(self, mouse):
        U = _ui()
        s, g = self.screen, self.jg
        self._bg((90, 92, 100), (45, 46, 52))
        lift = math.sin(self.ticks / 150) * 20
        draw_character(s, g["look"], (U.W // 2 - 200, 560), 1.0, ticks=self.ticks, muscle=2)
        pygame.draw.rect(s, (60, 60, 64), (U.W // 2 - 380, 300 + lift, 360, 10))
        for x in (U.W // 2 - 390, U.W // 2 - 40):
            pygame.draw.rect(s, (30, 30, 34), (x, 270 + lift, 30, 70), border_radius=5)
        cx, cy = U.W // 2 + 250, 330
        left = 1 - (pygame.time.get_ticks() - g["t0"]) / g["dur"]
        pygame.draw.circle(s, (40, 40, 46), (cx, cy), 110)
        pygame.draw.arc(s, (90, 210, 120), (cx - 110, cy - 110, 220, 220), 0, math.tau * max(0, left), 10)
        ang = {"UP": 90, "DOWN": 270, "LEFT": 180, "RIGHT": 0}[self.ARROWS[g["want"]]]
        a = math.radians(ang)
        tip = (cx + math.cos(a) * 60, cy - math.sin(a) * 60)
        base = [(cx + math.cos(a + math.pi / 2) * 30, cy - math.sin(a + math.pi / 2) * 30),
                (cx + math.cos(a - math.pi / 2) * 30, cy - math.sin(a - math.pi / 2) * 30)]
        pygame.draw.polygon(s, (255, 220, 90), [tip] + base)
        s.blit(U.F(30).render(f"Rep {g['score'] + 1}!", True, (255, 255, 255)), (cx - 60, cy + 130))

    def jg_key_reps(self, e):
        if e.key in self.ARROWS:
            if e.key == self.jg["want"]:
                self.jg_hit("One more! ONE MORE!")
            else:
                self.jg_miss("Wrong cue!")
            self._new_rep()

    # ================================================================ casino dealer: count the hand
    def jg_init_count(self):
        self._new_hand()

    def _new_hand(self):
        g = self.jg
        rng = g["rng"]
        cards = [rng.choice(["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]) for _ in range(rng.randint(2, 4))]
        total = sum(10 if c in ("J", "Q", "K") else 1 if c == "A" else int(c) for c in cards)
        if "A" in cards and total + 10 <= 21:
            total += 10
        wrong = {total + d for d in (-3, -2, -1, 1, 2, 10) if total + d > 1}
        opts = [total] + rng.sample(sorted(wrong), 2)
        rng.shuffle(opts)
        g["cards"], g["total"], g["opts"] = cards, total, opts
        g["t0"] = pygame.time.get_ticks()

    def jg_update_count(self):
        if pygame.time.get_ticks() - self.jg["t0"] > 5000:
            self.jg_miss("The table is getting impatient!")
            self._new_hand()

    def _count_btns(self):
        U = _ui()
        return [pygame.Rect(U.W // 2 - 330 + i * 230, 520, 200, 70) for i in range(3)]

    def jg_draw_count(self, mouse):
        U = _ui()
        s, g = self.screen, self.jg
        self._bg((30, 110, 70), (15, 70, 42))
        for i, c in enumerate(g["cards"]):
            r = pygame.Rect(U.W // 2 - len(g["cards"]) * 70 + i * 140, 200, 120, 170)
            scenery.alpha_rect(s, (0, 0, 0, 60), r.move(5, 6), 10)
            scenery.grad(s, r, (255, 255, 255), (235, 235, 235), 10)
            red = i % 2 == 0
            t = U.F(48).render(c, True, (200, 40, 50) if red else (30, 30, 30))
            s.blit(t, t.get_rect(center=r.center))
        for i, (r, n) in enumerate(zip(self._count_btns(), g["opts"])):
            self._button(r, f"{i + 1}.  {n}", (70, 58, 88), mouse)

    def _answer(self, i):
        if self.jg["opts"][i] == self.jg["total"]:
            self.jg_hit("Correct payout!")
        else:
            self.jg_miss(f"Wrong! It was {self.jg['total']}.")
        self._new_hand()

    def jg_click_count(self, pos):
        for i, r in enumerate(self._count_btns()):
            if r.collidepoint(pos):
                return self._answer(i)

    def jg_key_count(self, e):
        if pygame.K_1 <= e.key <= pygame.K_3:
            self._answer(e.key - pygame.K_1)

    # ================================================================ stadium concessions: hot dog toss
    def jg_init_hotdog(self):
        g = self.jg
        g["seats"] = [{"x": 160 + c * 160, "y": 230 + r * 150, "up_until": 0,
                       "look": _random_look(g["rng"], "redcap" if (r + c) % 3 == 0 else "")}
                      for r in range(3) for c in range(7)]
        g["next"] = 0

    def jg_update_hotdog(self):
        g, now = self.jg, pygame.time.get_ticks()
        for seat in g["seats"]:
            if seat["up_until"] and now > seat["up_until"]:
                seat["up_until"] = 0
                self.jg_miss("A hungry fan gave up!")
        if now >= g["next"]:
            free = [st for st in g["seats"] if not st["up_until"]]
            if free:
                g["rng"].choice(free)["up_until"] = now + g["rng"].randint(1300, 2000)
            g["next"] = now + g["rng"].randint(350, 700)

    def jg_draw_hotdog(self, mouse):
        s, g = self.screen, self.jg
        self._bg((40, 90, 160), (30, 60, 110))
        for r in range(3):
            scenery.grad(s, (60, 240 + r * 150, 1160, 30), (170, 170, 176), (130, 130, 136), 6)
        for seat in g["seats"]:
            draw_character(s, seat["look"], (seat["x"], seat["y"]), 0.33, ticks=self.ticks,
                           mood=90 if seat["up_until"] else 50, shadow=False)
            if seat["up_until"]:
                for side in (-1, 1):
                    pygame.draw.line(s, (60, 60, 60), (seat["x"] + side * 22, seat["y"] - 60),
                                     (seat["x"] + side * 34, seat["y"] - 110), 5)
                t = _ui().F(14).render("HOT DOG!", True, (255, 230, 120))
                s.blit(t, t.get_rect(center=(seat["x"], seat["y"] - 122)))

    def jg_click_hotdog(self, pos):
        for seat in self.jg["seats"]:
            if abs(pos[0] - seat["x"]) < 50 and seat["y"] - 130 < pos[1] < seat["y"] + 10:
                if seat["up_until"]:
                    seat["up_until"] = 0
                    self.jg_hit("Caught it! +tips")
                else:
                    self.jg_miss("They didn't want one. Splat.")
                return

    # ================================================================ stockbroker: trade the ticker
    def jg_init_trade(self):
        g = self.jg
        g["prices"] = [100.0]
        g["holding"], g["profit"], g["vel"] = None, 0.0, 0.0

    def jg_update_trade(self):
        g = self.jg
        g["vel"] = g["vel"] * 0.96 + g["rng"].uniform(-0.6, 0.6)
        p = max(20.0, g["prices"][-1] + g["vel"] * 0.6 + (100 - g["prices"][-1]) * 0.004)
        g["prices"].append(p)
        del g["prices"][:-300]

    def _trade(self, buy):
        g = self.jg
        p = g["prices"][-1]
        if buy and g["holding"] is None:
            g["holding"] = p
            self.jg_flash(f"Bought at ${p:.1f}")
        elif not buy and g["holding"] is not None:
            gain = (p - g["holding"]) * 2
            g["profit"] += gain
            g["holding"] = None
            if gain >= 0:
                self.jg_hit(f"Sold! +${gain:.0f}")
            else:
                self.jg_miss(f"Sold at a loss: ${gain:.0f}")

    def _trade_btns(self):
        U = _ui()
        return pygame.Rect(U.W // 2 - 260, 600, 240, 60), pygame.Rect(U.W // 2 + 20, 600, 240, 60)

    def jg_draw_trade(self, mouse):
        U = _ui()
        s, g = self.screen, self.jg
        self._bg((20, 40, 34), (10, 22, 18))
        chart = pygame.Rect(100, 120, U.W - 200, 440)
        scenery.alpha_rect(s, (0, 0, 0, 120), chart, 12)
        ps = g["prices"]
        lo, hi = min(ps) - 5, max(ps) + 5
        pts = [(chart.x + i * chart.w / 300, chart.bottom - (p - lo) / (hi - lo) * chart.h) for i, p in enumerate(ps)]
        if len(pts) > 1:
            pygame.draw.lines(s, (90, 230, 140), False, pts, 3)
        if g["holding"] is not None:
            y = chart.bottom - (g["holding"] - lo) / (hi - lo) * chart.h
            pygame.draw.line(s, (255, 210, 90), (chart.x, y), (chart.right, y), 1)
        t = U.F(30).render(f"GNTP  ${ps[-1]:.1f}", True, (255, 255, 255))
        s.blit(t, (chart.x + 20, chart.y + 16))
        b, sl = self._trade_btns()
        self._button(b, "B · BUY", (60, 150, 90), mouse, "" if g["holding"] is None else "holding")
        self._button(sl, "S · SELL", (170, 60, 70), mouse)

    def jg_click_trade(self, pos):
        b, sl = self._trade_btns()
        if b.collidepoint(pos):
            self._trade(True)
        elif sl.collidepoint(pos):
            self._trade(False)

    def jg_key_trade(self, e):
        if e.key == pygame.K_b:
            self._trade(True)
        elif e.key == pygame.K_s:
            self._trade(False)

    # ================================================================ nurse: triage
    CASES = [("A nasty cut on the arm", 0), ("Scraped knee from a bike fall", 0), ("Sprained ankle at the gym", 1),
             ("Swollen wrist after bowling", 1), ("High fever and chills", 2), ("Pounding headache", 2),
             ("Itchy, burning rash", 2), ("Crushing chest pain", 3), ("Can't breathe properly", 3),
             ("Took a baseball to the head and is confused", 3)]
    TREATMENTS = ["Bandage", "Ice pack", "Medicine", "Get the doctor!"]

    def jg_init_triage(self):
        self._new_patient()

    def _new_patient(self):
        g = self.jg
        g["case"] = g["rng"].choice(self.CASES)
        g["look"] = _random_look(g["rng"])
        g["t0"] = pygame.time.get_ticks()

    def jg_update_triage(self):
        if pygame.time.get_ticks() - self.jg["t0"] > 6000:
            self.jg_miss("The patient waited too long!")
            self._new_patient()

    def _triage_btns(self):
        U = _ui()
        return [pygame.Rect(U.W // 2 - 520 + i * 265, 560, 245, 64) for i in range(4)]

    def jg_draw_triage(self, mouse):
        U = _ui()
        s, g = self.screen, self.jg
        self._bg((225, 238, 248), (180, 200, 220))
        draw_character(s, g["look"], (330, 500), 0.8, mood=20, ticks=self.ticks)
        card = pygame.Rect(480, 220, 640, 120)
        scenery.grad(s, card, (255, 255, 255), (235, 240, 245), 16)
        s.blit(U.F(14).render("PATIENT CHART", True, (60, 120, 200)), (card.x + 20, card.y + 14))
        s.blit(U.F(26).render(g["case"][0], True, (40, 40, 60)), (card.x + 20, card.y + 50))
        for i, (r, t) in enumerate(zip(self._triage_btns(), self.TREATMENTS)):
            self._button(r, f"{i + 1}. {t}", (60, 120, 200) if i < 3 else (190, 60, 70), mouse)

    def _treat(self, i):
        if i == self.jg["case"][1]:
            self.jg_hit("Good call, nurse!")
        else:
            self.jg_miss(f"No! They needed: {self.TREATMENTS[self.jg['case'][1]].lower()}")
        self._new_patient()

    def jg_click_triage(self, pos):
        for i, r in enumerate(self._triage_btns()):
            if r.collidepoint(pos):
                return self._treat(i)

    def jg_key_triage(self, e):
        if pygame.K_1 <= e.key <= pygame.K_4:
            self._treat(e.key - pygame.K_1)

    # ================================================================ sailor / warship captain: harbor channel
    def jg_init_channel(self):
        g = self.jg
        g["x"], g["gates"], g["rocks"], g["next"], g["dist"] = 640.0, [], [], 0, 0.0
        g["hit_until"] = 0

    def jg_update_channel(self):
        U = _ui()
        g, now, rng = self.jg, pygame.time.get_ticks(), self.jg["rng"]
        k = pygame.key.get_pressed()
        dx = (k[pygame.K_d] or k[pygame.K_RIGHT]) - (k[pygame.K_a] or k[pygame.K_LEFT])
        g["x"] = max(120, min(U.W - 120, g["x"] + dx * 6))
        g["dist"] += 4
        if now >= g["next"]:
            gx = rng.randint(260, U.W - 260)
            g["gates"].append({"x": gx, "y": -40, "w": 190, "done": False})
            if rng.random() < 0.6:
                g["rocks"].append({"x": gx + rng.choice((-1, 1)) * rng.randint(200, 320), "y": -40})
            g["next"] = now + 1350
        for o in g["gates"] + g["rocks"]:
            o["y"] += 4
        sy = U.H - 120
        for gt in g["gates"]:
            if not gt["done"] and gt["y"] >= sy:
                gt["done"] = True
                if abs(g["x"] - gt["x"]) < gt["w"] / 2 - 20:
                    self.jg_hit("Right through the gate!")
                else:
                    self.jg_miss("Missed the channel!")
        for r in g["rocks"]:
            if abs(r["y"] - sy) < 40 and abs(r["x"] - g["x"]) < 60 and now > g["hit_until"]:
                g["hit_until"] = now + 800
                self.jg_miss("SCRAPE! You hit the rocks!")
        g["gates"] = [o for o in g["gates"] if o["y"] < U.H + 60]
        g["rocks"] = [o for o in g["rocks"] if o["y"] < U.H + 60]

    def jg_draw_channel(self, mouse):
        U = _ui()
        s, g = self.screen, self.jg
        self._bg((60, 130, 190), (30, 80, 140))
        for i in range(40):
            y = (i * 47 + g["dist"]) % U.H
            scenery.alpha_rect(s, (255, 255, 255, 40), ((i * 131) % U.W, y, 30, 3), 2)
        for gt in g["gates"]:
            for side, col in ((-1, (220, 50, 50)), (1, (50, 170, 80))):
                scenery.ball(s, col, (gt["x"] + side * gt["w"] / 2, gt["y"]), 14, steps=5)
        for r in g["rocks"]:
            scenery.ball(s, (110, 100, 90), (r["x"], r["y"]), 34, steps=6)
        sy = U.H - 120
        ship = pygame.Surface((360, 120), pygame.SRCALPHA)
        scenery.ship_top(ship, "destroyer", (180, 60))
        ship = pygame.transform.rotate(ship, 90)
        s.blit(ship, ship.get_rect(center=(g["x"], sy)))

    # ================================================================ submarine captain: sonar watch
    def jg_init_sonar(self):
        self.jg["angle"], self.jg["contacts"], self.jg["next"] = 0.0, [], 0

    def jg_update_sonar(self):
        g, now, rng = self.jg, pygame.time.get_ticks(), self.jg["rng"]
        prev = g["angle"]
        g["angle"] = (g["angle"] + g["dt"] * 2.4) % math.tau
        if now >= g["next"]:
            a, r = rng.uniform(0, math.tau), rng.uniform(60, 250)
            g["contacts"].append({"a": a, "r": r, "enemy": rng.random() < 0.5, "seen": 0, "gone": False})
            g["next"] = now + rng.randint(600, 1200)
        for c in g["contacts"]:
            between = (c["a"] - prev) % math.tau <= (g["angle"] - prev) % math.tau
            if between:
                c["seen"] = now
        for c in g["contacts"]:
            if c["seen"] and now - c["seen"] > 1800 and not c["gone"]:
                c["gone"] = True
                if c["enemy"]:
                    self.jg_miss("An enemy sub slipped away!")
        g["contacts"] = [c for c in g["contacts"] if not c["gone"]]

    def _sonar_center(self):
        U = _ui()
        return U.W // 2, U.H // 2 + 30

    def jg_draw_sonar(self, mouse):
        s, g = self.screen, self.jg
        now = pygame.time.get_ticks()
        self._bg((10, 25, 20), (5, 12, 10))
        cx, cy = self._sonar_center()
        pygame.draw.circle(s, (10, 50, 30), (cx, cy), 270)
        for r in (90, 180, 270):
            pygame.draw.circle(s, (40, 120, 70), (cx, cy), r, 1)
        for i in range(24):                                  # the fading sweep trail
            a = g["angle"] - i * 0.03
            col = (40, max(60, 220 - i * 7), 90)
            pygame.draw.line(s, col, (cx, cy), (cx + math.cos(a) * 270, cy + math.sin(a) * 270), 2)
        for c in g["contacts"]:
            if not c["seen"]:
                continue
            k = max(0.0, 1 - (now - c["seen"]) / 1800)
            col = (255, 80, 70) if c["enemy"] else (90, 230, 140)
            x, y = cx + math.cos(c["a"]) * c["r"], cy + math.sin(c["a"]) * c["r"]
            pygame.draw.circle(s, tuple(int(v * k + 20 * (1 - k)) for v in col), (x, y), 10)

    def jg_click_sonar(self, pos):
        g, now = self.jg, pygame.time.get_ticks()
        cx, cy = self._sonar_center()
        for c in g["contacts"]:
            if not c["seen"] or now - c["seen"] > 1800:
                continue
            x, y = cx + math.cos(c["a"]) * c["r"], cy + math.sin(c["a"]) * c["r"]
            if math.hypot(pos[0] - x, pos[1] - y) < 24:
                c["gone"] = True
                if c["enemy"]:
                    self.jg_hit("Enemy sub tagged!")
                else:
                    self.jg_miss("That was a whale. It's offended.")
                return

    # ================================================================ grocery cashier: scan the belt
    ITEMS = [("Melon", (120, 190, 90)), ("Milk", (245, 245, 250)), ("Bread", (220, 170, 100)),
             ("Eggs", (250, 235, 200)), ("Cheese", (250, 210, 80)), ("Banana", (250, 220, 60)),
             ("Fish", (150, 170, 190)), ("Cereal", (220, 80, 70))]

    def jg_init_scan(self):
        self.jg["belt"], self.jg["next"] = [], 0

    def jg_update_scan(self):
        g, now = self.jg, pygame.time.get_ticks()
        speed = 3.2 + g["score"] * 0.06
        if now >= g["next"]:
            g["belt"].append({"x": _ui().W + 40, "item": g["rng"].choice(self.ITEMS)})
            g["next"] = now + g["rng"].randint(500, 1000)
        for it in g["belt"]:
            it["x"] -= speed
        for it in [i for i in g["belt"] if i["x"] < 140]:
            g["belt"].remove(it)
            self.jg_miss(f"Missed the {it['item'][0].lower()}!")

    def jg_draw_scan(self, mouse):
        U = _ui()
        s, g = self.screen, self.jg
        self._bg((225, 238, 220), (190, 205, 185))
        scenery.grad(s, (100, 380, U.W - 100, 120), (60, 60, 66), (35, 35, 40), 10)
        for x in range(100, U.W, 40):
            pygame.draw.line(s, (80, 80, 86), (x - (self.ticks / 8) % 40, 390), (x - (self.ticks / 8) % 40, 490), 2)
        scenery.grad(s, (20, 330, 140, 180), (200, 170, 130), (160, 130, 95), 8)            # the bag
        for it in g["belt"]:
            name, col = it["item"]
            scenery.grad(s, (it["x"] - 40, 380, 80, 80), shade(col, 1.1), shade(col, 0.8), 14)
            t = U.F(14).render(name, True, (40, 40, 50))
            s.blit(t, t.get_rect(center=(it["x"], 420)))
        pygame.draw.line(s, (240, 60, 60), (mouse[0] - 20, mouse[1]), (mouse[0] + 20, mouse[1]), 3)

    def jg_click_scan(self, pos):
        for it in self.jg["belt"]:
            if abs(pos[0] - it["x"]) < 44 and 370 < pos[1] < 470:
                self.jg["belt"].remove(it)
                return self.jg_hit("BEEP!")

    # ================================================================ car salesperson: pitch
    CUSTOMERS = [("A nervous new parent", "Safety"), ("A guy having a midlife crisis", "Speed"),
                 ("A broke college student", "Price"), ("An influencer", "Style"),
                 ("A grandma who 'just wants it to work'", "Safety"), ("A street racer", "Speed"),
                 ("A coupon-clipping dad", "Price"), ("A fashion designer", "Style")]
    PITCHES = ["Safety", "Speed", "Price", "Style"]
    PITCH_LINES = {"Safety": "Ten airbags and a five-star crash rating.", "Speed": "Zero to sixty in three seconds.",
                   "Price": "Ten percent down, low weekly payments!", "Style": "Heads will TURN. Look at those lines."}

    def jg_init_pitch(self):
        self._new_customer()

    def _new_customer(self):
        g = self.jg
        g["cust"] = g["rng"].choice(self.CUSTOMERS)
        g["look"] = _random_look(g["rng"])
        g["t0"] = pygame.time.get_ticks()

    def jg_update_pitch(self):
        if pygame.time.get_ticks() - self.jg["t0"] > 5500:
            self.jg_miss("They walked off the lot.")
            self._new_customer()

    def _pitch_btns(self):
        U = _ui()
        return [pygame.Rect(U.W // 2 - 540 + i * 270, 560, 250, 80) for i in range(4)]

    def jg_draw_pitch(self, mouse):
        U = _ui()
        s, g = self.screen, self.jg
        self._bg((215, 220, 230), (175, 180, 195))
        scenery.car_side(s, "sports", (950, 470), 1.0)
        draw_character(s, g["look"], (330, 470), 0.8, ticks=self.ticks)
        card = pygame.Rect(440, 160, 480, 90)
        scenery.grad(s, card, (255, 255, 255), (235, 235, 240), 16)
        s.blit(U.F(22).render(g["cust"][0], True, (40, 40, 60)), (card.x + 20, card.y + 30))
        for i, (r, p) in enumerate(zip(self._pitch_btns(), self.PITCHES)):
            self._button(r, f"{i + 1}. {p}", (70, 58, 88), mouse, self.PITCH_LINES[p][:34])

    def _pitch(self, i):
        if self.PITCHES[i] == self.jg["cust"][1]:
            self.jg_hit("SOLD! Sign right here.")
        else:
            self.jg_miss("They're not feeling it.")
        self._new_customer()

    def jg_click_pitch(self, pos):
        for i, r in enumerate(self._pitch_btns()):
            if r.collidepoint(pos):
                return self._pitch(i)

    def jg_key_pitch(self, e):
        if pygame.K_1 <= e.key <= pygame.K_4:
            self._pitch(e.key - pygame.K_1)

    # ================================================================ pube barber: trim to the stencil
    def jg_init_trim(self):
        self.jg["quality"] = 0.0
        self._new_client()

    def _inside(self, shape, x, y):
        """Is (x, y) (relative to the patch centre, scaled to about -1..1) inside the stencil?"""
        if shape == "heart":
            x, y = x / 0.9, -y / 0.9 + 0.2
            return (x * x + y * y - 1) ** 3 - x * x * y ** 3 < 0
        if shape == "strip":
            return abs(x) < 0.22 and abs(y) < 0.95
        return abs(y) < 0.9 and abs(x) < 0.75 * (1 - (y + 0.9) / 1.8) + 0.05      # triangle

    def _new_client(self):
        g = self.jg
        rng = g["rng"]
        g["shape"] = rng.choice(("heart", "strip", "triangle"))
        g["hairs"] = []
        for _ in range(420):
            x, y = rng.uniform(-1.3, 1.3), rng.uniform(-1.1, 1.1)
            g["hairs"].append([x, y, self._inside(g["shape"], x, y), True])
        g["cut_in"] = 0
        g["outline"] = []
        for i in range(0, 360, 6):                            # dotted stencil outline, found once per client
            for r in [k / 100 for k in range(5, 140, 2)]:
                x, y = math.cos(math.radians(i)) * r, math.sin(math.radians(i)) * r
                if not self._inside(g["shape"], x, y):
                    g["outline"].append((x, y))
                    break

    def jg_update_trim(self):
        g = self.jg
        if not pygame.mouse.get_pressed()[0]:
            return
        mx, my = pygame.mouse.get_pos()
        cx, cy, sc = 640, 380, 200
        for h in g["hairs"]:
            if h[3] and math.hypot(cx + h[0] * sc - mx, cy + h[1] * sc - my) < 18:
                h[3] = False
                if h[2]:
                    g["cut_in"] += 1
        outside = [h for h in g["hairs"] if not h[2]]
        left = sum(1 for h in outside if h[3])
        if left <= len(outside) * 0.05:
            inside_total = max(1, sum(1 for h in g["hairs"] if h[2]))
            q = max(0.0, 1 - 3 * g["cut_in"] / inside_total)
            g["quality"] += q
            g["score"] += 1
            self.jg_flash(f"{g['shape'].title()} done! Quality {int(q * 100)}%", q > 0.5)
            self._new_client()

    def jg_draw_trim(self, mouse):
        s, g = self.screen, self.jg
        self._bg((240, 232, 236), (210, 200, 206))
        cx, cy, sc = 640, 380, 200
        pygame.draw.ellipse(s, (215, 170, 140), (cx - 300, cy - 260, 600, 520))
        for h in g["hairs"]:
            if h[3]:
                pygame.draw.circle(s, (70, 45, 30), (cx + h[0] * sc, cy + h[1] * sc), 6)
        for x, y in g["outline"]:
            pygame.draw.circle(s, (240, 60, 120), (cx + x * sc, cy + y * sc), 3)
        pygame.draw.circle(s, (80, 80, 90), mouse, 18, 2)


def _register():
    """Create the update_/draw_/click_/key_ scene methods for every job game."""
    for game in GAMES:
        scene = f"job_{game}"
        setattr(JobGamesMixin, f"update_{scene}", lambda self: self.jg_tick())
        setattr(JobGamesMixin, f"draw_{scene}", lambda self, mouse: self.jg_draw(mouse))
        setattr(JobGamesMixin, f"click_{scene}", lambda self, pos: self.jg_click(pos))
        setattr(JobGamesMixin, f"key_{scene}", lambda self, e: self.jg_key(e))


_register()
