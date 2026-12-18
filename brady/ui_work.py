"""Job mini-games: the diner kitchen, the shooting range and flight missions.

Mixed into ui.App. Each one ends by paying the shift through jobs.work(gs, performance) (or, for practice
runs, just a mood bump).
"""
from __future__ import annotations

import math
import random

import pygame

from . import jobs, scenery
from .art import draw_character, shade


def _ui():
    from . import ui
    return ui


MENU = ["Burger", "Fries", "Shake", "Salad", "Hot dog", "Pickles"]
MENU_COLORS = [(190, 110, 60), (240, 200, 80), (240, 170, 200), (110, 180, 90), (200, 90, 70), (120, 170, 80)]
KITCHEN_SECONDS = 60
RANGE_SECONDS = 45
FLIGHT_SECONDS = 45
CUSTOMERS = ["Granny Muffin", "Officer Woody", "Jaz", "Mayor Johnson", "Rocco", "Mandy", "Brick", "Tad",
             "a tourist", "a Ballers fan", "a hungover student", "Vee"]


def draw_food(s, item, center, size):
    x, y = center
    r = size / 2
    if item == "Burger":
        pygame.draw.ellipse(s, (215, 160, 80), (x - r, y - r * 0.8, 2 * r, r * 0.9))
        pygame.draw.rect(s, (110, 180, 80), (x - r, y - r * 0.05, 2 * r, r * 0.2), border_radius=3)
        pygame.draw.rect(s, (120, 70, 40), (x - r * 0.95, y + r * 0.1, 1.9 * r, r * 0.35), border_radius=6)
        pygame.draw.ellipse(s, (215, 160, 80), (x - r, y + r * 0.35, 2 * r, r * 0.5))
    elif item == "Fries":
        for i in range(6):
            pygame.draw.rect(s, (245, 205, 80), (x - r * 0.6 + i * r * 0.22, y - r * 0.9 + (i % 2) * 6, r * 0.16, r))
        pygame.draw.polygon(s, (210, 40, 50), [(x - r * 0.75, y - r * 0.1), (x + r * 0.75, y - r * 0.1),
                                               (x + r * 0.55, y + r), (x - r * 0.55, y + r)])
    elif item == "Shake":
        pygame.draw.polygon(s, (240, 170, 200), [(x - r * 0.55, y - r * 0.4), (x + r * 0.55, y - r * 0.4),
                                                 (x + r * 0.4, y + r), (x - r * 0.4, y + r)])
        pygame.draw.circle(s, (250, 245, 245), (x, y - r * 0.5), r * 0.5)
        pygame.draw.circle(s, (200, 30, 50), (x, y - r * 1.0), r * 0.16)
        pygame.draw.line(s, (60, 150, 220), (x + r * 0.2, y - r * 0.9), (x + r * 0.5, y - r * 1.4), 4)
    elif item == "Salad":
        pygame.draw.ellipse(s, (240, 240, 240), (x - r, y - r * 0.2, 2 * r, r * 1.1))
        for i in range(9):
            a = i / 9 * math.tau
            pygame.draw.circle(s, (90, 170, 80) if i % 3 else (220, 60, 60), (x + math.cos(a) * r * 0.5, y + math.sin(a) * r * 0.2), r * 0.3)
    elif item == "Hot dog":
        pygame.draw.ellipse(s, (215, 160, 80), (x - r, y - r * 0.35, 2 * r, r * 0.8))
        pygame.draw.ellipse(s, (190, 80, 60), (x - r * 1.1, y - r * 0.2, 2.2 * r, r * 0.45))
        pygame.draw.lines(s, (245, 210, 60), False, [(x - r * 0.8 + i * r * 0.4, y - r * 0.05 + (i % 2) * 5) for i in range(5)], 3)
    else:  # pickles
        for dx in (-0.35, 0.35):
            pygame.draw.ellipse(s, (110, 160, 70), (x + dx * r - r * 0.25, y - r * 0.8, r * 0.5, r * 1.6))
        pygame.draw.circle(s, (250, 240, 245), (x, y + r * 0.6), r * 0.45)


class WorkMixin:
    def start_shift(self, game):
        """Start the mini-game for your job (or a practice round when you don't work there)."""
        self.popup = None
        self.shift_t0 = pygame.time.get_ticks()
        expected = jobs.JOBS[self.gs.job].minigame if self.gs.job else ""
        if expected.startswith("daily:"):
            from .civic import duty_today
            expected = duty_today(self.gs, expected[6:])
        self.shift_practice = expected != game or bool(getattr(self, "academy_dept", None))
        rng = random.Random(self.gs.rng.random())
        self.mg_rng = rng
        from .ui_jobs import GAMES
        if game in GAMES:
            return self.jg_start(game)
        if game == "fishing":
            return self.start_fishing(shift=True)
        if game == "kitchen":
            self.orders, self.tray, self.served, self.missed, self.wrong, self.tips = [], [], 0, 0, 0, 0
            self.next_order = 0
            self.kitchen_msg, self.kitchen_msg_t = "", 0
        elif game == "range":
            self.targets, self.shots, self.score_pts, self.hits, self.next_target = [], 30, 0, 0, 0
            self.flashes = []
            self.cross = [_ui().W / 2, _ui().H / 2]
        elif game == "flight":
            self.plane_y, self.plane_v = 360.0, 0.0
            self.objs, self.next_obj, self.rings, self.crashes, self.dist = [], 0, 0, 0, 0.0
            self.shake_until = 0
        self.scene = game

    def shift_left(self, seconds):
        return max(0.0, seconds - (pygame.time.get_ticks() - self.shift_t0) / 1000)

    def finish_shift(self, performance, practice_msg):
        gs = self.gs
        performance = max(0.0, min(1.0, performance))
        dept = getattr(self, "academy_dept", None)
        if dept:
            from . import civic
            self.academy_dept = None
            civic.academy_done(gs, dept, performance)
        elif self.shift_practice:
            from .traits import train
            practice = {"range": ("eye", 2), "flight": ("eye", 2), "kitchen": ("speed", 1)}.get(self.scene)
            if practice:
                train(gs, *practice)
            gs.adjust(mood=4 + int(performance * 8), energy=-8)
            gs.say(practice_msg.format(pct=int(performance * 100)))
            gs.advance()
        else:
            err = jobs.work(gs, performance)
            if err:
                self.show_toast(err)
        self.scene = "world"
        self.after_action()

    def _timer_bar(self, seconds, label):
        U = _ui()
        left = self.shift_left(seconds)
        box = pygame.Rect(U.W // 2 - 200, 16, 400, 40)
        U.panel(self.screen, box, 200, 12)
        w = int((box.w - 20) * left / seconds)
        scenery.grad(self.screen, (box.x + 10, box.y + 26, w, 8), (120, 220, 140), (60, 160, 90), 4)
        t = U.F(15).render(f"{label} · {int(left)}s left", True, U.TEXT)
        self.screen.blit(t, t.get_rect(center=(box.centerx, box.y + 14)))

    # ================================================================ diner kitchen
    def update_kitchen(self):
        now = pygame.time.get_ticks()
        if self.shift_left(KITCHEN_SECONDS) <= 0:
            total = self.served + self.missed + self.wrong
            perf = min(1.0, self.served / 7) * (self.served / total if total else 0)
            msg = (f"You served {self.served} orders" + (f" and missed {self.missed}" if self.missed else "")
                   + f". Tips: ${self.tips}.")
            self.gs.money += self.tips
            self.gs.say(msg)
            return self.finish_shift(perf, "Kitchen practice: {pct}% service score.")
        if now >= self.next_order and len(self.orders) < 4:
            n = self.mg_rng.choice([1, 2, 2, 3, 3, 4])
            items = [self.mg_rng.choice(MENU) for _ in range(n)]
            self.orders.append({"who": self.mg_rng.choice(CUSTOMERS), "items": items, "t0": now, "patience": 22000})
            self.next_order = now + self.mg_rng.randint(5000, 8000)
        for o in list(self.orders):
            if now - o["t0"] > o["patience"]:
                self.orders.remove(o)
                self.missed += 1
                self._kmsg(f"{o['who']} gave up and left. Oops.")

    def _kmsg(self, text):
        self.kitchen_msg, self.kitchen_msg_t = text, pygame.time.get_ticks()

    def kitchen_add(self, i):
        if len(self.tray) < 6:
            self.tray.append(MENU[i])

    def kitchen_serve(self, idx=0):
        if not self.orders:
            return self._kmsg("No orders yet. Breathe.")
        if not self.tray:
            return self._kmsg("The tray is empty!")
        o = self.orders[min(idx, len(self.orders) - 1)]
        if sorted(self.tray) == sorted(o["items"]):
            waited = (pygame.time.get_ticks() - o["t0"]) / 1000
            tip = max(1, int(8 - waited / 3))
            self.tips += tip
            self.served += 1
            self.orders.remove(o)
            self._kmsg(f"Order up for {o['who']}! +${tip} tip")
        else:
            self.wrong += 1
            self._kmsg(f"Wrong order! {o['who']} sends it back.")
        self.tray = []

    def kitchen_buttons(self):
        U = _ui()
        btns = {}
        x0 = U.W // 2 - (len(MENU) * 150) // 2
        for i, item in enumerate(MENU):
            btns[("item", i)] = U.Button((x0 + i * 150, 600, 140, 90), "", color=(70, 60, 88))
        btns["serve"] = U.Button((U.W // 2 + 170, 470, 200, 60), "SERVE", color=(60, 150, 90))
        btns["clear"] = U.Button((U.W // 2 + 380, 470, 130, 60), "Clear", color=(170, 60, 70))
        return btns

    def draw_kitchen(self, mouse):
        U = _ui()
        s = self.screen
        for y in range(0, U.H, 40):
            for x in range(0, U.W, 40):
                pygame.draw.rect(s, (240, 240, 235) if (x // 40 + y // 40) % 2 else (50, 50, 58), (x, y, 40, 40))
        scenery.grad(s, (0, 410, U.W, 40), (220, 70, 70), (170, 40, 45))
        scenery.grad(s, (0, 445, U.W, U.H - 445), (200, 200, 205), (160, 160, 168))
        self._timer_bar(KITCHEN_SECONDS, "Line cook shift" if not self.shift_practice else "Kitchen practice")
        now = pygame.time.get_ticks()
        for i, o in enumerate(self.orders):
            r = pygame.Rect(40 + i * 300, 80, 270, 300)
            scenery.alpha_rect(s, (0, 0, 0, 60), r.move(4, 6), 8)
            pygame.draw.rect(s, (255, 252, 235), r, border_radius=8)
            s.blit(U.F(17).render(f"#{i + 1} · {o['who']}", True, (60, 40, 40)), (r.x + 12, r.y + 10))
            for j, item in enumerate(o["items"]):
                draw_food(s, item, (r.x + 40, r.y + 70 + j * 52), 36)
                s.blit(U.F(17, False).render(item, True, (60, 40, 40)), (r.x + 75, r.y + 60 + j * 52))
            left = 1 - (now - o["t0"]) / o["patience"]
            col = (90, 190, 110) if left > 0.5 else (240, 190, 60) if left > 0.25 else (220, 70, 70)
            pygame.draw.rect(s, col, (r.x + 12, r.bottom - 22, int((r.w - 24) * max(0, left)), 10), border_radius=4)
        tray = pygame.Rect(U.W // 2 - 420, 460, 570, 90)
        scenery.grad(s, tray, (190, 160, 120), (150, 120, 85), 16)
        s.blit(U.F(14).render("TRAY", True, (90, 60, 30)), (tray.x + 12, tray.y + 6))
        for i, item in enumerate(self.tray):
            draw_food(s, item, (tray.x + 60 + i * 85, tray.centery + 6), 46)
        for k, b in self.kitchen_buttons().items():
            b.draw(s, mouse)
            if isinstance(k, tuple):
                item = MENU[k[1]]
                draw_food(s, item, (b.rect.centerx, b.rect.y + 34), 40)
                t = U.F(14).render(f"{k[1] + 1}. {item}", True, U.TEXT)
                s.blit(t, t.get_rect(center=(b.rect.centerx, b.rect.bottom - 14)))
        stats = U.F(16).render(f"Served {self.served} · Missed {self.missed} · Wrong {self.wrong} · Tips ${self.tips}", True, (40, 40, 50))
        s.blit(stats, (tray.x, 560))
        if self.kitchen_msg and now - self.kitchen_msg_t < 1800:
            m = U.F(24).render(self.kitchen_msg, True, (255, 255, 255))
            r = m.get_rect(center=(U.W // 2, 400))
            scenery.alpha_rect(s, (0, 0, 0, 160), r.inflate(30, 14), 12)
            s.blit(m, r)
        self._hint_bar("1-6 add food · ENTER serve the oldest order (or click a ticket) · Backspace clear tray")

    def _hint_bar(self, text):
        U = _ui()
        h = U.F(14, False).render(text, True, U.TEXT)
        r = h.get_rect(center=(U.W // 2, U.H - 10))
        scenery.alpha_rect(self.screen, (0, 0, 0, 150), r.inflate(20, 6), 8)
        self.screen.blit(h, r)

    def click_kitchen(self, pos):
        for i in range(len(self.orders)):
            if pygame.Rect(40 + i * 300, 80, 270, 300).collidepoint(pos):
                return self.kitchen_serve(i)
        for k, b in self.kitchen_buttons().items():
            if b.hit(pos):
                if isinstance(k, tuple):
                    self.kitchen_add(k[1])
                elif k == "serve":
                    self.kitchen_serve(0)
                else:
                    self.tray = []

    def key_kitchen(self, e):
        if pygame.K_1 <= e.key <= pygame.K_6:
            self.kitchen_add(e.key - pygame.K_1)
        elif e.key in (pygame.K_RETURN, pygame.K_SPACE):
            self.kitchen_serve(0)
        elif e.key == pygame.K_BACKSPACE:
            self.tray = []

    # ================================================================ shooting range
    def update_range(self):
        U = _ui()
        now = pygame.time.get_ticks()
        keys = pygame.key.get_pressed()
        dx = (keys[pygame.K_d] or keys[pygame.K_RIGHT]) - (keys[pygame.K_a] or keys[pygame.K_LEFT])
        dy = (keys[pygame.K_s] or keys[pygame.K_DOWN]) - (keys[pygame.K_w] or keys[pygame.K_UP])
        self.cross[0] = max(0, min(U.W, self.cross[0] + dx * 9))
        self.cross[1] = max(80, min(U.H - 60, self.cross[1] + dy * 9))
        if self.shift_left(RANGE_SECONDS) <= 0 or (self.shots <= 0 and not self.flashes):
            perf = min(1.0, self.score_pts / 160)
            self.gs.say(f"Range report: {self.hits} hits, {self.score_pts} points.")
            self.gs.exercise(3, 2)
            return self.finish_shift(perf, "Target practice: {pct}% marksmanship.")
        if now >= self.next_target:
            x = self.mg_rng.randint(140, U.W - 140)
            y = self.mg_rng.randint(200, 470)
            v = self.mg_rng.choice([0, 0, 2.5, -2.5, 4, -4])
            self.targets.append({"x": x, "y": y, "v": v, "t0": now, "life": self.mg_rng.randint(1800, 2800)})
            self.next_target = now + self.mg_rng.randint(550, 950)
        for t in list(self.targets):
            t["x"] += t["v"]
            if now - t["t0"] > t["life"]:
                self.targets.remove(t)
        self.flashes = [f for f in self.flashes if now - f[2] < 600]

    def shoot(self, pos=None):
        if self.shots <= 0:
            return
        if pos is not None:
            self.cross = [pos[0], pos[1]]
        x, y = self.cross
        self.shots -= 1
        now = pygame.time.get_ticks()
        for t in sorted(self.targets, key=lambda t: -t["t0"]):
            d = math.hypot(t["x"] - x, t["y"] - y)
            if d <= 44:
                pts = 10 if d < 10 else 7 if d < 22 else 4
                self.score_pts += pts
                self.hits += 1
                self.targets.remove(t)
                self.flashes.append((x, y, now, f"+{pts}" + (" BULLSEYE!" if pts == 10 else "")))
                return
        self.flashes.append((x, y, now, "miss"))

    def draw_range(self, mouse):
        U = _ui()
        s = self.screen
        scenery.grad(s, (0, 0, U.W, 300), (150, 200, 240), (220, 230, 220))
        for i, (hx, hw) in enumerate(((200, 500), (700, 600), (1150, 500))):
            pygame.draw.ellipse(s, (120, 150, 90) if i % 2 else (100, 135, 80), (hx - hw // 2, 200, hw, 200))
        scenery.grad(s, (0, 300, U.W, U.H - 300), (200, 180, 130), (160, 140, 95))
        for x in range(0, U.W, 120):
            pygame.draw.line(s, (170, 150, 105), (x, 300), (U.W / 2 + (x - U.W / 2) * 2.2, U.H), 2)
        now = pygame.time.get_ticks()
        for t in self.targets:
            pygame.draw.rect(s, (120, 90, 60), (t["x"] - 4, t["y"] + 40, 8, 60))
            for rad, col in ((44, (250, 250, 250)), (32, (220, 40, 50)), (22, (250, 250, 250)), (10, (220, 40, 50))):
                pygame.draw.circle(s, col, (t["x"], t["y"]), rad)
        for fx_, fy_, t0, label in self.flashes:
            k = (now - t0) / 600
            pygame.draw.circle(s, (60, 50, 40), (fx_, fy_), 5)
            col = (255, 220, 90) if label != "miss" else (240, 240, 240)
            tx = U.F(22).render(label, True, col)
            s.blit(tx, tx.get_rect(center=(fx_, fy_ - 30 - k * 30)))
        x, y = self.cross
        pygame.draw.circle(s, (20, 20, 20), (x, y), 22, 2)
        pygame.draw.line(s, (20, 20, 20), (x - 34, y), (x - 8, y), 2)
        pygame.draw.line(s, (20, 20, 20), (x + 8, y), (x + 34, y), 2)
        pygame.draw.line(s, (20, 20, 20), (x, y - 34), (x, y - 8), 2)
        pygame.draw.line(s, (20, 20, 20), (x, y + 8), (x, y + 34), 2)
        pygame.draw.circle(s, (220, 40, 50), (x, y), 3)
        gun = [(U.W / 2 + 120, U.H), (U.W / 2 + 60 + (x - U.W / 2) * 0.12, U.H - 150 + (y - U.H / 2) * 0.05),
               (U.W / 2 + 110 + (x - U.W / 2) * 0.12, U.H - 150 + (y - U.H / 2) * 0.05), (U.W / 2 + 210, U.H)]
        pygame.draw.polygon(s, (40, 42, 46), gun)
        self._timer_bar(RANGE_SECONDS, "Soldier shift: target practice" if not self.shift_practice else "Range practice")
        box = pygame.Rect(16, 16, 280, 70)
        U.panel(s, box, 200, 12)
        s.blit(U.F(18).render(f"Score {self.score_pts}  ·  Hits {self.hits}", True, (255, 220, 90)), (box.x + 14, box.y + 10))
        s.blit(U.F(16).render(f"Ammo {self.shots}", True, U.TEXT), (box.x + 14, box.y + 40))
        self._hint_bar("Move the mouse (or WASD) to aim · click or SPACE to fire · bullseye = 10 points")

    def click_range(self, pos):
        self.shoot(pos)

    def key_range(self, e):
        if e.key == pygame.K_SPACE:
            self.shoot()

    def mouse_range(self, pos):
        self.cross = [pos[0], pos[1]]

    # ================================================================ flight mission
    def update_flight(self):
        U = _ui()
        now = pygame.time.get_ticks()
        if self.shift_left(FLIGHT_SECONDS) <= 0:
            perf = min(1.0, max(0, self.rings * 10 - self.crashes * 12) / 140)
            self.gs.say(f"Flight debrief: {self.rings} rings, {self.crashes} close calls.")
            return self.finish_shift(perf, "Flight practice: {pct}% mission score.")
        keys = pygame.key.get_pressed()
        up = keys[pygame.K_w] or keys[pygame.K_UP] or keys[pygame.K_SPACE]
        down = keys[pygame.K_s] or keys[pygame.K_DOWN]
        self.plane_v += (-0.9 if up else 0) + (0.9 if down else 0)
        self.plane_v *= 0.88
        self.plane_y = max(110, min(U.H - 90, self.plane_y + self.plane_v))
        self.dist += 6
        if now >= self.next_obj:
            kind = self.mg_rng.choice(["ring", "ring", "ring", "cloud", "bird", "balloon"])
            self.objs.append({"kind": kind, "x": U.W + 80, "y": self.mg_rng.randint(140, U.H - 120), "hit": False})
            self.next_obj = now + self.mg_rng.randint(700, 1200)
        px, py = 220, self.plane_y
        for o in list(self.objs):
            o["x"] -= 7 if o["kind"] != "bird" else 9
            if o["x"] < -120:
                self.objs.remove(o)
                continue
            if o["hit"]:
                continue
            if o["kind"] == "ring" and abs(o["x"] - px) < 14:
                if abs(o["y"] - py) < 46:
                    o["hit"] = True
                    self.rings += 1
            elif o["kind"] != "ring" and math.hypot(o["x"] - px, o["y"] - py) < 50:
                o["hit"] = True
                self.crashes += 1
                self.shake_until = now + 400

    def mouse_flight(self, pos):
        pass

    def draw_flight(self, mouse):
        U = _ui()
        s = self.screen
        now = pygame.time.get_ticks()
        shake = (math.sin(now / 20) * 6) if now < self.shake_until else 0
        scenery.grad(s, (0, 0, U.W, U.H), (90, 150, 230), (200, 225, 250))
        for i in range(8):                                     # parallax clouds
            x = (i * 260 - self.dist * 0.3) % (U.W + 300) - 150
            for dx, r in ((0, 34), (30, 44), (65, 30)):
                pygame.draw.circle(s, (250, 252, 255), (x + dx, 120 + (i * 77) % 300), r)
        for i in range(12):                                    # hills
            x = (i * 180 - self.dist * 0.8) % (U.W + 360) - 180
            pygame.draw.ellipse(s, (90, 150, 80) if i % 2 else (80, 135, 70), (x, U.H - 80, 360, 160))
        for o in self.objs:
            x, y = o["x"], o["y"]
            if o["kind"] == "ring":
                col = (120, 220, 120) if o["hit"] else (255, 210, 60)
                pygame.draw.ellipse(s, col, (x - 14, y - 50, 28, 100), 7)
            elif o["kind"] == "cloud":
                for dx, dy, r in ((-20, 0, 30), (12, -10, 36), (40, 6, 28)):
                    pygame.draw.circle(s, (90, 95, 110), (x + dx, y + dy), r)
                pygame.draw.lines(s, (255, 230, 80), False, [(x, y + 20), (x - 8, y + 40), (x + 6, y + 40), (x - 4, y + 62)], 4)
            elif o["kind"] == "bird":
                flap = math.sin(now / 80) * 12
                pygame.draw.lines(s, (40, 40, 50), False, [(x - 22, y - flap), (x, y), (x + 22, y - flap)], 4)
            else:
                pygame.draw.ellipse(s, (230, 70, 90), (x - 26, y - 36, 52, 62))
                pygame.draw.line(s, (80, 80, 80), (x, y + 26), (x, y + 60), 2)
        px, py = 220, self.plane_y + shake
        tilt = max(-0.4, min(0.4, self.plane_v / 12))
        from .military import in_navy
        scenery.jet_side(s, (px, py), 0.7, "navy" if in_navy(self.gs) else "airforce", 1,
                         -math.degrees(tilt) * 1.2, self.ticks)
        self._timer_bar(FLIGHT_SECONDS, "Pilot shift: flight mission" if not self.shift_practice else "Flight practice")
        box = pygame.Rect(16, 16, 300, 70)
        U.panel(s, box, 200, 12)
        s.blit(U.F(18).render(f"Rings {self.rings}  ·  Close calls {self.crashes}", True, (255, 220, 90)),
               (box.x + 14, box.y + 12))
        s.blit(U.F(14, False).render("Fly through the gold rings!", True, U.TEXT), (box.x + 14, box.y + 42))
        self._hint_bar("Hold UP / W / SPACE to climb, DOWN / S to dive · fly through rings · dodge storms, birds & balloons")

    def click_flight(self, pos):
        pass

    def key_flight(self, e):
        pass
