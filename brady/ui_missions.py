"""Extra deployment missions, so each of a deployment's 3 missions is a different activity.

Soldier: convoy escort, hostage rescue. Pilot: bombing run, bomber intercept (in ui_war). Navy pilot: sea strike,
carrier landing. Submarine: minefield stealth run, hunting the Black Snake. Warship / sailor: anti-air defense,
shore bombardment. Cartoon violence only: everything vanishes in a POOF. Mixed into ui.App.
"""
from __future__ import annotations

import math
import random

import pygame

from . import military, scenery
from .art import draw_character
from .model import BODY_COLORS, HAIR_COLORS, Character
from .ui_war import MISSION_SECONDS, RAIDER


def _ui():
    from . import ui
    return ui


def _hint(s, text):
    U = _ui()
    h = U.F(14, False).render(text, True, U.TEXT)
    r = h.get_rect(center=(U.W // 2, U.H - 12))
    scenery.alpha_rect(s, (0, 0, 0, 150), r.inflate(20, 6), 8)
    s.blit(h, r)


def _crosshair(s, pos, col=(30, 30, 30)):
    mx, my = pos
    pygame.draw.circle(s, col, (mx, my), 14, 2)
    pygame.draw.line(s, col, (mx - 20, my), (mx + 20, my), 2)
    pygame.draw.line(s, col, (mx, my - 20), (mx, my + 20), 2)


def _keys():
    k = pygame.key.get_pressed()
    dx = (k[pygame.K_d] or k[pygame.K_RIGHT]) - (k[pygame.K_a] or k[pygame.K_LEFT])
    dy = (k[pygame.K_s] or k[pygame.K_DOWN]) - (k[pygame.K_w] or k[pygame.K_UP])
    fire = k[pygame.K_SPACE] or pygame.mouse.get_pressed()[0]
    return dx, dy, fire


class MissionsMixin:
    # ================================================================ shared bits
    def _ground_bg(self):
        U = _ui()
        s = self.screen
        scenery.grad(s, (0, 0, U.W, U.H), (170, 150, 105), (120, 105, 70))
        rng = random.Random(3)
        for _ in range(60):
            scenery.alpha_ellipse(s, (90, 80, 55, 40), (rng.randint(0, U.W), rng.randint(0, U.H), 80, 30))

    def _raiders_shoot(self, m, now, rng, tx, ty, every=(1400, 2400), speed=6):
        for e in m["enemies"]:
            if now >= e.get("next_shot", 0):
                ang = math.atan2(ty - e["y"], tx - e["x"]) + rng.uniform(-0.15, 0.15)
                m["enemy_shots"].append([e["x"], e["y"] - 30, math.cos(ang) * speed, math.sin(ang) * speed])
                e["next_shot"] = now + rng.randint(*every)

    def _move_shots(self, m):
        U = _ui()
        for sh in m["shots"] + m["enemy_shots"]:
            sh[0] += sh[2]
            sh[1] += sh[3]
        m["shots"] = [s for s in m["shots"] if -40 < s[0] < U.W + 40 and -40 < s[1] < U.H + 40]
        m["enemy_shots"] = [s for s in m["enemy_shots"] if -40 < s[0] < U.W + 40 and -40 < s[1] < U.H + 40]

    def _shots_hit_raiders(self, m, now, count=True):
        for sh in list(m["shots"]):
            for e in list(m["enemies"]):
                if math.hypot(sh[0] - e["x"], sh[1] - (e["y"] - 30)) < 30:
                    e["hp"] -= 1
                    if sh in m["shots"]:
                        m["shots"].remove(sh)
                    if e["hp"] <= 0:
                        m["enemies"].remove(e)
                        m["kills"] += 1 if count else 0
                        m["puffs"].append((e["x"], e["y"] - 30, now))
                    break

    def _player_hit(self, m, now, px, py, radius, dmg):
        for sh in list(m["enemy_shots"]):
            if math.hypot(sh[0] - px, sh[1] - py) < radius:
                m["enemy_shots"].remove(sh)
                m["hp"] -= dmg
                m["hurt_until"] = now + 250

    def _soldier(self, x, y):
        gs = self.gs
        draw_character(self.screen, gs.character, (x, y), 0.42, ticks=self.ticks, uniform="soldier",
                       medals=gs.medals, fat=gs.fat_level, muscle=gs.muscle_level, rank=military.insignia(gs))

    def _draw_shots(self, m):
        s = self.screen
        for sh in m["enemy_shots"]:
            pygame.draw.circle(s, (230, 70, 40), (sh[0], sh[1]), 5)
        for sh in m["shots"]:
            pygame.draw.line(s, (255, 230, 120), (sh[0], sh[1]), (sh[0] - sh[2], sh[1] - sh[3]), 4)

    # ================================================================ soldier: convoy escort
    def init_convoy(self):
        U = _ui()
        m = self.m
        m["truck"] = {"x": 140.0, "hp": 100.0}
        m["x"], m["y"] = 300, U.H - 160

    def update_convoy(self):
        U = _ui()
        if self._mission_over():
            return
        m, now, rng = self.m, pygame.time.get_ticks(), self.m["rng"]
        dx, dy, fire = _keys()
        m["x"] = max(40, min(U.W - 40, m["x"] + dx * 5))
        m["y"] = max(320, min(U.H - 40, m["y"] + dy * 5))
        if fire:
            self.fire()
        tr = m["truck"]
        tr["x"] = min(U.W - 120, tr["x"] + 0.28)
        if now >= m["next_enemy"] and len(m["enemies"]) < 8:
            side = rng.random()
            x, y = ((rng.randint(80, U.W - 80), 110) if side < 0.5 else
                    ((-30 if side < 0.75 else U.W + 30), rng.randint(300, 460)))
            m["enemies"].append({"x": x, "y": y, "hp": 2, "next_shot": now + rng.randint(1200, 2400)})
            m["next_enemy"] = now + rng.randint(700, 1300)
        for e in m["enemies"]:
            tx, ty = tr["x"], 520
            d = math.hypot(tx - e["x"], ty - e["y"])
            if d > 60:
                e["x"] += (tx - e["x"]) / d * 1.1
                e["y"] += (ty - e["y"]) / d * 1.1
            else:
                tr["hp"] -= 0.09                     # sabotaging the truck
        self._raiders_shoot(m, now, rng, m["x"], m["y"] - 40, (1800, 3000))
        self._move_shots(m)
        self._shots_hit_raiders(m, now)
        self._player_hit(m, now, m["x"], m["y"] - 40, 28, 10)
        m["perf_mult"] = max(0.0, tr["hp"]) / 100
        if tr["hp"] <= 0:
            m["puffs"].append((tr["x"], 500, now))
            m["done"] = True
            self.gs.say("The supply truck was destroyed. The convoy failed.")

    def draw_convoy(self, mouse):
        U = _ui()
        s, m = self.screen, self.m
        self._ground_bg()
        scenery.grad(s, (0, 470, U.W, 110), (120, 110, 90), (95, 86, 70))
        for x in range(0, U.W, 80):
            pygame.draw.rect(s, (200, 190, 150), (x, 522, 40, 5), border_radius=2)
        tr = m["truck"]
        tx = tr["x"]
        scenery.alpha_ellipse(s, (0, 0, 0, 70), (tx - 90, 540, 190, 24))
        scenery.grad(s, (tx - 80, 470, 110, 70), (100, 115, 70), (70, 82, 48), 8)          # cargo bed
        scenery.grad(s, (tx + 30, 486, 56, 54), (110, 125, 78), (78, 90, 54), 8)           # cab
        pygame.draw.rect(s, (150, 200, 230), (tx + 50, 494, 28, 18), border_radius=4)
        for wx in (tx - 56, tx - 10, tx + 60):
            pygame.draw.circle(s, (30, 30, 32), (wx, 542), 15)
            pygame.draw.circle(s, (120, 120, 126), (wx, 542), 6)
        bar = pygame.Rect(tx - 60, 452, 120, 8)
        scenery.alpha_rect(s, (0, 0, 0, 120), bar, 4)
        scenery.grad(s, (bar.x, bar.y, bar.w * max(0, tr["hp"]) / 100, 8), (240, 200, 70), (200, 150, 40), 4)
        for e in m["enemies"]:
            draw_character(s, RAIDER, (e["x"], e["y"]), 0.34, ticks=self.ticks)
        self._draw_shots(m)
        self._puffs()
        self._soldier(m["x"], m["y"])
        _crosshair(s, mouse)
        self._mission_hud("")
        _hint(s, "WASD move · aim with the mouse, click / hold to fire · don't let Raiders reach the truck")

    def click_convoy(self, pos):
        self.fire(pos)

    def key_convoy(self, e):
        pass

    # ================================================================ soldier: hostage rescue
    def init_rescue(self):
        U = _ui()
        m, rng = self.m, self.m["rng"]
        m["x"], m["y"] = 160, U.H - 70
        spots = [(260, 180), (520, 150), (800, 190), (1050, 160), (680, 300), (380, 320)]
        rng.shuffle(spots)
        skins, hairs = list(BODY_COLORS), [h for h in HAIR_COLORS if h != "Gray"]
        m["hostages"] = [{"x": x, "y": y, "state": "held",
                          "look": Character(rng.choice(("penis", "vagina")), "Hostage", rng.choice(skins),
                                            rng.choice(hairs))} for x, y in spots[:4]]
        m["enemies"] = [{"x": x + rng.randint(-60, 60), "y": y + 60, "hp": 2, "next_shot": rng.randint(1500, 3000)}
                        for x, y in spots[:4]]

    def update_rescue(self):
        U = _ui()
        if self._mission_over():
            return
        m, now, rng = self.m, pygame.time.get_ticks(), self.m["rng"]
        dx, dy, fire = _keys()
        m["x"] = max(40, min(U.W - 40, m["x"] + dx * 5))
        m["y"] = max(150, min(U.H - 40, m["y"] + dy * 5))
        if fire:
            self.fire()
        if now >= m["next_enemy"] and len(m["enemies"]) < 6:
            m["enemies"].append({"x": rng.choice((-30, U.W + 30)), "y": rng.randint(150, 420), "hp": 2,
                                 "next_shot": now + 1500})
            m["next_enemy"] = now + rng.randint(2500, 4000)
        for e in m["enemies"]:
            d = math.hypot(m["x"] - e["x"], m["y"] - e["y"])
            if d > 220:
                e["x"] += (m["x"] - e["x"]) / d * 0.8
                e["y"] += (m["y"] - e["y"]) / d * 0.8
        self._raiders_shoot(m, now, rng, m["x"], m["y"] - 40, (1600, 2800))
        self._move_shots(m)
        self._shots_hit_raiders(m, now, count=False)
        self._player_hit(m, now, m["x"], m["y"] - 40, 28, 10)
        following = [h for h in m["hostages"] if h["state"] == "follow"]
        for h in m["hostages"]:
            if h["state"] == "held" and math.hypot(h["x"] - m["x"], h["y"] - m["y"]) < 55:
                h["state"] = "follow"
                m["puffs"].append((h["x"], h["y"] - 60, now))
                following.append(h)
        lead = (m["x"], m["y"])
        for i, h in enumerate(following):          # they trail behind you in a little line
            tx, ty = lead[0] - 30, lead[1] + 6
            h["x"] += (tx - h["x"]) * 0.12
            h["y"] += (ty - h["y"]) * 0.12
            lead = (h["x"], h["y"])
        if math.hypot(m["x"] - 120, m["y"] - (U.H - 80)) < 110 and following:
            for h in following:
                h["state"] = "safe"
            m["kills"] += len(following)
            if m["kills"] >= 4:
                m["done"] = True

    def draw_rescue(self, mouse):
        U = _ui()
        s, m = self.screen, self.m
        self._ground_bg()
        for x, y in ((260, 230), (520, 200), (800, 240), (1050, 210), (680, 350), (380, 370)):   # ruined walls
            scenery.grad(s, (x - 60, y, 120, 30), (165, 150, 120), (130, 118, 92), 6)
        hx, hy = 120, U.H - 80                     # the helicopter at the landing zone
        scenery.alpha_ellipse(s, (255, 255, 255, 60), (hx - 110, hy - 40, 220, 80))
        scenery.grad(s, (hx - 60, hy - 70, 120, 50), (90, 105, 70), (60, 72, 48), 20)
        pygame.draw.rect(s, (70, 80, 55), (hx + 40, hy - 56, 80, 12), border_radius=5)
        pygame.draw.ellipse(s, (150, 200, 230), (hx - 52, hy - 64, 36, 24))
        blade = (self.ticks / 40) % 2
        pygame.draw.line(s, (40, 40, 44), (hx - 90 + blade * 20, hy - 76), (hx + 90 - blade * 20, hy - 76), 4)
        t = U.F(14).render("LZ", True, (255, 255, 255))
        s.blit(t, t.get_rect(center=(hx, hy - 10)))
        for h in m["hostages"]:
            if h["state"] != "safe":
                draw_character(s, h["look"], (h["x"], h["y"]), 0.32, mood=20 if h["state"] == "held" else 70,
                               ticks=self.ticks)
                if h["state"] == "held":
                    t = U.F(12).render("HELP!", True, (255, 240, 200))
                    s.blit(t, t.get_rect(center=(h["x"], h["y"] - 100)))
        for e in m["enemies"]:
            draw_character(s, RAIDER, (e["x"], e["y"]), 0.34, ticks=self.ticks)
        self._draw_shots(m)
        self._puffs()
        self._soldier(m["x"], m["y"])
        _crosshair(s, mouse)
        self._mission_hud("")
        _hint(s, "WASD move · touch hostages to free them · lead them back to the helicopter (LZ) · click to fire")

    def click_rescue(self, pos):
        self.fire(pos)

    def key_rescue(self, e):
        pass

    # ================================================================ pilots: bombing run (land or sea)
    def init_bombing(self):
        self.m["x"], self.m["y"] = 300, 260
        self.m["flak"] = []
        self.m["bombs"] = []

    def init_seastrike(self):
        self.init_bombing()

    def _ground_y(self):
        return _ui().H - 110

    def update_bombing(self):
        U = _ui()
        if self._mission_over():
            return
        m, now, rng = self.m, pygame.time.get_ticks(), self.m["rng"]
        sea = m["kind"] == "seastrike"
        k = pygame.key.get_pressed()
        up, down = k[pygame.K_w] or k[pygame.K_UP], k[pygame.K_s] or k[pygame.K_DOWN]
        m["vy"] = (m["vy"] + (-0.8 if up else 0) + (0.8 if down else 0)) * 0.88
        m["y"] = max(100, min(self._ground_y() - 140, m["y"] + m["vy"]))
        m["dist"] += 5
        if k[pygame.K_SPACE] or pygame.mouse.get_pressed()[0]:
            self.drop_bomb()
        if now >= m["next_enemy"]:
            kind = rng.choice(("gunboat", "warship") if sea else ("tank", "bunker", "truck", "radar"))
            m["enemies"].append({"x": U.W + 120, "kind": kind, "hp": 2 if kind in ("warship", "bunker") else 1,
                                 "next_shot": now + rng.randint(600, 1400)})
            m["next_enemy"] = now + rng.randint(1100, 1900)
        gy = self._ground_y()
        for e in m["enemies"]:
            e["x"] -= 4
            if now >= e["next_shot"] and 0 < e["x"] < U.W:         # flak burst aimed near you
                m["flak"].append([m["x"] + rng.uniform(-60, 140), m["y"] + rng.uniform(-60, 60), now])
                e["next_shot"] = now + rng.randint(1300, 2300)
        m["enemies"] = [e for e in m["enemies"] if e["x"] > -150]
        for b in list(m["bombs"]):
            b[3] += 0.32
            b[0] += b[2] - 4 * 0.25
            b[1] += b[3]
            if b[1] >= gy - 10:
                m["bombs"].remove(b)
                m["puffs"].append((b[0], gy - 20, now))
                for e in list(m["enemies"]):
                    if abs(e["x"] - b[0]) < (90 if e["kind"] == "warship" else 55):
                        e["hp"] -= 1
                        if e["hp"] <= 0:
                            m["enemies"].remove(e)
                            m["kills"] += 1
                        break
        for f in list(m["flak"]):
            age = now - f[2]
            if age > 900:
                m["flak"].remove(f)
            elif 600 < age < 680 and math.hypot(f[0] - m["x"], f[1] - m["y"]) < 70:
                m["hp"] -= 12
                m["hurt_until"] = now + 250
                f[2] -= 200

    def drop_bomb(self):
        m, now = self.m, pygame.time.get_ticks()
        if now - m["last_shot"] < 450:
            return
        m["last_shot"] = now
        m["bombs"].append([m["x"] + 10, m["y"] + 22, 2.0, 1.0])

    def _draw_target(self, e, gy):
        s = self.screen
        x = e["x"]
        if e["kind"] in ("gunboat", "warship"):
            scenery.boat_side(s, e["kind"], (x, gy + 8), 0.75 if e["kind"] == "gunboat" else 0.5, enemy=True,
                              facing=-1)
        elif e["kind"] == "tank":
            scenery.grad(s, (x - 50, gy - 34, 100, 30), (150, 80, 70), (110, 55, 50), 10)
            scenery.grad(s, (x - 24, gy - 54, 50, 24), (160, 90, 80), (120, 62, 56), 10)
            pygame.draw.line(s, (90, 50, 46), (x - 20, gy - 44), (x - 70, gy - 50), 6)
            pygame.draw.rect(s, (40, 40, 42), (x - 54, gy - 10, 108, 14), border_radius=7)
        elif e["kind"] == "bunker":
            pygame.draw.ellipse(s, (150, 140, 120), (x - 60, gy - 50, 120, 90))
            pygame.draw.rect(s, (40, 36, 32), (x - 26, gy - 30, 52, 10), border_radius=4)
        elif e["kind"] == "truck":
            scenery.grad(s, (x - 50, gy - 40, 70, 34), (140, 75, 70), (105, 52, 48), 6)
            scenery.grad(s, (x - 76, gy - 32, 30, 26), (150, 80, 75), (110, 56, 52), 6)
            for wx in (x - 60, x + 6):
                pygame.draw.circle(s, (30, 30, 32), (wx, gy - 4), 10)
        else:  # radar
            pygame.draw.rect(s, (110, 110, 116), (x - 6, gy - 70, 12, 70))
            pygame.draw.ellipse(s, (170, 170, 176), (x - 40, gy - 96 + math.sin(self.ticks / 200) * 4, 80, 34))

    def draw_bombing(self, mouse):
        U = _ui()
        s, m = self.screen, self.m
        sea = m["kind"] == "seastrike"
        gy = self._ground_y()
        scenery.grad(s, (0, 0, U.W, gy), (100, 140, 200), (220, 200, 175))
        for i in range(8):
            x = (i * 260 - m["dist"] * 0.4) % (U.W + 300) - 150
            for dx, r in ((0, 30), (30, 40), (65, 26)):
                pygame.draw.circle(s, (245, 240, 245), (x + dx, 90 + (i * 83) % 200), r)
        if sea:
            scenery.grad(s, (0, gy - 20, U.W, U.H - gy + 20), (60, 130, 190), (20, 60, 110))
            for i in range(30):
                x = (i * 97 - m["dist"]) % (U.W + 40) - 20
                scenery.alpha_rect(s, (255, 255, 255, 60), (x, gy + (i * 23) % 100, 24, 3), 2)
        else:
            for i in range(10):
                x = (i * 220 - m["dist"] * 0.5) % (U.W + 440) - 220
                pygame.draw.ellipse(s, (150, 130, 95), (x, gy - 90, 440, 200))
            scenery.grad(s, (0, gy - 10, U.W, U.H - gy + 10), (170, 145, 100), (125, 105, 72))
        for e in m["enemies"]:
            self._draw_target(e, gy)
        now = pygame.time.get_ticks()
        for fx, fy, t0 in m["flak"]:
            age = now - t0
            if age < 600:
                pygame.draw.circle(s, (255, 90, 60), (fx, fy), int(10 + age / 30), 2)
            else:
                scenery.alpha_ellipse(s, (60, 60, 60, 200), (fx - 34, fy - 34, 68, 68))
        for b in m["bombs"]:
            pygame.draw.ellipse(s, (50, 54, 60), (b[0] - 10, b[1] - 5, 20, 10))
        self._puffs()
        self._jet(m["x"], m["y"] + (math.sin(self.ticks / 20) * 5 if self.ticks < m["hurt_until"] else 0),
                  pitch=max(-14, min(14, -m["vy"] * 2.2)))
        self._mission_hud("")
        _hint(s, "UP / DOWN to fly · SPACE or click drops a bomb (lead the target!) · dodge the red flak rings")

    def click_bombing(self, pos):
        self.drop_bomb()

    def key_bombing(self, e):
        pass

    update_seastrike = update_bombing
    draw_seastrike = draw_bombing
    click_seastrike = click_bombing
    key_seastrike = key_bombing

    # ================================================================ pilots: intercept starts like a dogfight
    def init_intercept(self):
        self.m["x"] = 220

    # ================================================================ navy pilot: carrier landing
    DECK_X = (930, 1130)

    def init_landing(self):
        self._new_approach()
        self.m["acc"] = []

    def _new_approach(self):
        m = self.m
        m["x"], m["y"], m["vy"] = 60.0, 160.0, 0.0
        m["dev"] = []
        m["gust"] = 0.0

    def _deck_y(self):
        return _ui().H - 150 + math.sin(pygame.time.get_ticks() / 700) * 10

    def _glide_y(self, x):
        dx0, dy0 = 60, 160
        tx, ty = self.DECK_X[0] + 20, _ui().H - 150
        return dy0 + (ty - dy0) * (x - dx0) / (tx - dx0)

    def update_landing(self):
        if self._mission_over():
            return
        m, now, rng = self.m, pygame.time.get_ticks(), self.m["rng"]
        k = pygame.key.get_pressed()
        up, down = k[pygame.K_w] or k[pygame.K_UP], k[pygame.K_s] or k[pygame.K_DOWN]
        if rng.random() < 0.03:
            m["gust"] = rng.uniform(-0.6, 0.6)
        m["gust"] *= 0.98
        m["vy"] = (m["vy"] + (-0.5 if up else 0) + (0.5 if down else 0) + m["gust"] * 0.3) * 0.9
        m["y"] += m["vy"] + 1.2                     # you sink along the slope unless you add power
        m["x"] += 3.2
        m["dist"] += 3
        m["dev"].append(abs(m["y"] - self._glide_y(m["x"])))
        deck = self._deck_y()
        sea = _ui().H - 120
        if m["x"] < self.DECK_X[0] and m["y"] > deck + 12:
            if m["x"] > self.DECK_X[0] - 60 or m["y"] > sea:     # hit the back of the ship or the water
                m["hp"] -= 25
                m["hurt_until"] = now + 400
                m["puffs"].append((m["x"], m["y"], now))
                self._fmsg_mission("RAMP STRIKE! You ejected safely. New jet, try again.")
                self._new_approach()
                return
        if self.DECK_X[0] <= m["x"] <= self.DECK_X[1]:
            if m["y"] > deck + 22:
                m["hp"] -= 25
                m["hurt_until"] = now + 400
                m["puffs"].append((m["x"], m["y"], now))
                self._fmsg_mission("Hard landing! The jet's wrecked, but you're okay. Again!")
                self._new_approach()
                return
            if abs(m["y"] - deck) < 22:
                m["kills"] += 1
                acc = max(0.0, 1 - (sum(m["dev"]) / len(m["dev"])) / 60)
                m["acc"].append(acc)
                self._fmsg_mission("TRAP! Caught the 3-wire." if acc > 0.6 else "Trap! Ugly, but you're down.")
                if m["kills"] >= 3:
                    m["perf_mult"] = 0.6 + 0.4 * sum(m["acc"]) / len(m["acc"])
                    m["done"] = True
                else:
                    self._new_approach()
                return
        if m["x"] > self.DECK_X[1]:
            self._fmsg_mission("BOLTER! Too high. Go around.")
            self._new_approach()

    def _fmsg_mission(self, text):
        self.m["msg"], self.m["msg_until"] = text, pygame.time.get_ticks() + 1800

    def _mission_msg(self):
        U = _ui()
        m = self.m
        if pygame.time.get_ticks() < m.get("msg_until", 0):
            t = U.F(26).render(m["msg"], True, (255, 255, 255))
            r = t.get_rect(center=(U.W // 2, 140))
            scenery.alpha_rect(self.screen, (0, 0, 0, 150), r.inflate(30, 14), 10)
            self.screen.blit(t, r)

    def draw_landing(self, mouse):
        U = _ui()
        s, m = self.screen, self.m
        night = self.gs.slot >= 2
        scenery.grad(s, (0, 0, U.W, U.H - 120), (40, 50, 80) if night else (90, 110, 140),
                     (90, 90, 110) if night else (170, 175, 185))
        for i in range(70):                          # storm rain
            x = (i * 97 + self.ticks * 0.4) % (U.W + 60) - 30
            y = (i * 53 + self.ticks * 1.1) % U.H
            pygame.draw.line(s, (200, 210, 230), (x, y), (x - 6, y + 16), 1)
        scenery.grad(s, (0, U.H - 120, U.W, 120), (50, 100, 150), (15, 40, 80))
        deck = self._deck_y()
        d0, d1 = self.DECK_X
        hull = [(d0 - 60, deck + 6), (d1 + 160, deck + 6), (d1 + 120, deck + 80), (d0 - 20, deck + 80)]
        pygame.draw.polygon(s, (100, 106, 116), hull)
        scenery.grad(s, (d0 - 60, deck - 8, d1 - d0 + 220, 16), (120, 124, 132), (85, 88, 96), 4)
        for x in range(d0, d1 + 140, 40):
            pygame.draw.rect(s, (240, 240, 235), (x, deck - 2, 20, 3))
        scenery.grad(s, (d1 + 40, deck - 70, 60, 62), (140, 146, 156), (100, 106, 116), 6)      # island
        for i in range(3):                           # the glide path guide lights
            pygame.draw.circle(s, (255, 200, 60), (d0 - 140 - i * 70, self._glide_y(d0 - 140 - i * 70) + 30), 3)
        # meatball: how far above/below the glide path you are
        box = pygame.Rect(U.W - 90, 150, 40, 220)
        scenery.alpha_rect(s, (0, 0, 0, 140), box.inflate(12, 12), 8)
        dev = max(-1, min(1, (m["y"] - self._glide_y(m["x"])) / 80))
        pygame.draw.rect(s, (60, 200, 90), (box.x, box.centery - 2, box.w, 4))
        pygame.draw.circle(s, (255, 170, 40), (box.centerx, box.centery + dev * 100), 12)
        t = U.F(12).render("GLIDE", True, (230, 230, 230))
        s.blit(t, t.get_rect(center=(box.centerx, box.y - 18)))
        self._puffs()
        self._jet(m["x"], m["y"], pitch=max(-10, min(12, 4 - m["vy"] * 2)))
        self._mission_hud("")
        self._mission_msg()
        _hint(s, "UP / DOWN to hold the glide path (keep the orange ball on the green line) · touch down on the deck")

    def click_landing(self, pos):
        pass

    def key_landing(self, e):
        pass

    # ================================================================ submarine: stealth run through a minefield
    def init_stealth(self):
        m = self.m
        m["x"], m["y"] = 300, 470
        m["noise"], m["traveled"], m["ping_at"], m["ping_t0"] = 0.0, 0.0, pygame.time.get_ticks() + 2500, 0
        m["mines"] = []
        m["charges"] = []

    def update_stealth(self):
        U = _ui()
        if self._mission_over():
            return
        m, now, rng = self.m, pygame.time.get_ticks(), self.m["rng"]
        dx, dy, _ = _keys()
        speed = 1.0 + (2.6 if dx > 0 else 0) - (0.9 if dx < 0 else 0)
        m["y"] = max(self.SURFACE + 90, min(U.H - 50, m["y"] + dy * 2.6))
        m["noise"] = max(0.0, min(100.0, m["noise"] + (speed - 1.0) * 1.4 + abs(dy) * 0.3 - 0.9))
        m["traveled"] += speed
        m["dist"] += speed
        m["kills"] = min(100, int(m["traveled"] / 45))
        if m["kills"] >= 100:
            m["done"] = True
        if rng.random() < 0.03 * speed:
            m["mines"].append([U.W + 40, rng.randint(self.SURFACE + 80, U.H - 60)])
        for mine in m["mines"]:
            mine[0] -= speed * 2
        m["mines"] = [mi for mi in m["mines"] if mi[0] > -40]
        for mine in list(m["mines"]):
            if abs(mine[0] - m["x"]) < 95 and abs(mine[1] - m["y"]) < 26:
                m["mines"].remove(mine)
                m["hp"] -= 30
                m["hurt_until"] = now + 400
                m["puffs"].append((mine[0], mine[1], now))
        if now >= m["ping_at"]:                       # sonar ping from the destroyer up top
            m["ping_t0"] = now
            m["ping_at"] = now + rng.randint(2600, 3800)
            if m["noise"] > 45:
                self._fmsg_mission("DETECTED! Depth charges incoming!")
                for i in range(3):
                    m["charges"].append([m["x"] + rng.uniform(-120, 160), self.SURFACE + 10, 1.6 + i * 0.2])
        for c in m["charges"]:
            c[0] -= speed * 2
            c[1] += c[2]
        for c in list(m["charges"]):
            if abs(c[0] - m["x"]) < 100 and abs(c[1] - m["y"]) < 30:
                m["charges"].remove(c)
                m["hp"] -= 15
                m["hurt_until"] = now + 300
                m["puffs"].append((c[0], c[1], now))
        m["charges"] = [c for c in m["charges"] if c[1] < U.H]

    def _underwater_bg(self):
        U = _ui()
        s, m = self.screen, self.m
        scenery.grad(s, (0, 0, U.W, self.SURFACE), (120, 170, 220), (200, 215, 225))
        scenery.grad(s, (0, self.SURFACE, U.W, U.H - self.SURFACE), (40, 110, 160), (8, 30, 60))
        for i in range(50):
            x = (i * 131 - m["dist"] * (0.5 + (i % 3) * 0.3)) % (U.W + 40) - 20
            y = self.SURFACE + 20 + (i * 71) % (U.H - self.SURFACE - 30)
            scenery.alpha_ellipse(s, (255, 255, 255, 35), (x, y, 6, 6))
        for i in range(8):
            x = (i * 220 - m["dist"] * 0.8) % (U.W + 240) - 120
            pygame.draw.ellipse(s, (30, 50, 50), (x, U.H - 30, 240, 80))
        scenery.alpha_rect(s, (255, 255, 255, 80), (0, self.SURFACE - 2, U.W, 4))

    def draw_stealth(self, mouse):
        U = _ui()
        s, m = self.screen, self.m
        now = pygame.time.get_ticks()
        self._underwater_bg()
        sx = 900 - (now / 30) % 200
        scenery.boat_side(s, "warship", (sx, self.SURFACE + 10), 0.55, enemy=True, facing=-1)
        if now - m["ping_t0"] < 1500:                 # expanding sonar ring
            r = (now - m["ping_t0"]) / 1500 * 900
            pygame.draw.circle(s, (150, 230, 255), (sx, self.SURFACE + 20), int(r), 2)
        for mx_, my_ in m["mines"]:
            pygame.draw.line(s, (60, 60, 60), (mx_, my_), (mx_, U.H), 2)
            scenery.ball(s, (70, 72, 78), (mx_, my_), 16, steps=5)
            for a in range(6):
                pygame.draw.line(s, (50, 50, 54), (mx_, my_),
                                 (mx_ + math.cos(a * 1.05) * 24, my_ + math.sin(a * 1.05) * 24), 3)
        for c in m["charges"]:
            pygame.draw.rect(s, (60, 60, 64), (c[0] - 8, c[1] - 10, 16, 20), border_radius=4)
        self._puffs()
        jig = math.sin(self.ticks / 25) * 4 if self.ticks < m["hurt_until"] else 0
        scenery.boat_side(s, "sub", (m["x"] + jig, m["y"]), 1.0)
        bar = pygame.Rect(U.W - 260, 20, 230, 18)            # noise meter
        scenery.alpha_rect(s, (0, 0, 0, 150), bar.inflate(10, 26).move(0, 6), 8)
        col = (90, 200, 110) if m["noise"] < 45 else (240, 90, 60)
        scenery.grad(s, (bar.x, bar.y + 10, bar.w * m["noise"] / 100, 10), col, col, 5)
        pygame.draw.rect(s, (255, 255, 255), (bar.x + bar.w * 0.45, bar.y + 8, 2, 14))
        nxt = max(0.0, (m["ping_at"] - now) / 1000)
        s.blit(U.F(13).render(f"NOISE · sonar ping in {nxt:.1f}s", True, (230, 230, 230)), (bar.x, bar.y - 6))
        self._mission_hud("")
        self._mission_msg()
        _hint(s, "D = full speed (noisy) · A = creep (silent) · W/S change depth · dodge the mines")

    def click_stealth(self, pos):
        pass

    def key_stealth(self, e):
        pass

    # ================================================================ submarine: hunt the Black Snake
    def init_subhunt(self):
        U = _ui()
        m = self.m
        m["x"], m["y"] = 220, 480
        m["boss"] = {"x": U.W - 260, "y": 470, "hp": 12, "t": 0.0, "next_shot": pygame.time.get_ticks() + 2500}

    def update_subhunt(self):
        U = _ui()
        if self._mission_over():
            return
        m, now, rng = self.m, pygame.time.get_ticks(), self.m["rng"]
        dx, dy, fire = _keys()
        m["x"] = max(120, min(U.W - 500, m["x"] + dx * 3.5))
        m["y"] = max(self.SURFACE + 90, min(U.H - 50, m["y"] + dy * 3))
        m["dist"] += 1.5
        if fire:
            self.torpedo()
        b = m["boss"]
        b["t"] += 0.012
        b["x"] = U.W - 300 + math.sin(b["t"] * 1.3) * 140
        b["y"] = (self.SURFACE + U.H) / 2 + 40 + math.sin(b["t"] * 2.1) * 150
        if now >= b["next_shot"]:                    # a spread of three torpedoes
            for spread in (-1.2, 0, 1.2):
                m["enemy_shots"].append([b["x"] - 110, b["y"], -5.5, spread + (m["y"] - b["y"]) / 220])
            b["next_shot"] = now + rng.randint(2200, 3200)
        for sh in m["shots"] + m["enemy_shots"]:
            sh[0] += sh[2]
            sh[1] += sh[3]
        for sh in list(m["shots"]):
            if abs(sh[0] - b["x"]) < 120 and abs(sh[1] - b["y"]) < 30:
                m["shots"].remove(sh)
                b["hp"] -= 1
                m["kills"] += 1
                m["puffs"].append((sh[0], sh[1], now))
                if b["hp"] <= 0:
                    m["done"] = True
                    self._fmsg_mission("The Black Snake is sunk!")
        for sh in list(m["enemy_shots"]):
            if abs(sh[0] - m["x"]) < 100 and abs(sh[1] - m["y"]) < 26:
                m["enemy_shots"].remove(sh)
                m["hp"] -= 14
                m["hurt_until"] = now + 300
                m["puffs"].append((sh[0], sh[1], now))
        m["shots"] = [s for s in m["shots"] if -40 < s[0] < U.W + 40 and self.SURFACE - 30 < s[1] < U.H + 20]
        m["enemy_shots"] = [s for s in m["enemy_shots"] if -40 < s[0] and self.SURFACE < s[1] < U.H + 20]

    def draw_subhunt(self, mouse):
        U = _ui()
        s, m = self.screen, self.m
        self._underwater_bg()
        b = m["boss"]
        scenery.boat_side(s, "sub", (b["x"], b["y"]), 1.15, enemy=True, facing=-1)
        t = U.F(13).render("BLACK SNAKE", True, (255, 200, 200))
        s.blit(t, t.get_rect(center=(b["x"], b["y"] - 60)))
        for sh in m["enemy_shots"]:
            pygame.draw.ellipse(s, (180, 60, 50), (sh[0] - 14, sh[1] - 4, 28, 8))
        for sh in m["shots"]:
            pygame.draw.ellipse(s, (230, 230, 220), (sh[0] - 14, sh[1] - 4, 28, 8))
        self._puffs()
        jig = math.sin(self.ticks / 25) * 4 if self.ticks < m["hurt_until"] else 0
        scenery.boat_side(s, "sub", (m["x"] + jig, m["y"]), 1.0)
        pygame.draw.circle(s, (230, 240, 255), mouse, 14, 2)
        self._mission_hud("")
        self._mission_msg()
        _hint(s, "WASD steer · aim with the mouse · click or SPACE fires torpedoes · dodge the torpedo spreads")

    def click_subhunt(self, pos):
        self.torpedo(pos)

    def key_subhunt(self, e):
        pass

    # ================================================================ warship: anti-air defense
    def init_antiair(self):
        self.m["bombs"] = []
        self.m["bursts"] = []

    def update_antiair(self):
        U = _ui()
        if self._mission_over():
            return
        m, now, rng = self.m, pygame.time.get_ticks(), self.m["rng"]
        dx, _, fire = _keys()
        m["x"] = max(220, min(U.W - 220, m["x"] + dx * 3.5))
        m["dist"] += 1
        if fire:
            self.flak()
        if now >= m["next_enemy"] and len(m["enemies"]) < 4:
            side = rng.choice((-1, 1))
            m["enemies"].append({"x": -100 if side > 0 else U.W + 100, "y": rng.randint(70, 200), "vx": side * 2.4,
                                 "vy": 0.0, "dropped": False})
            m["next_enemy"] = now + rng.randint(1300, 2200)
        for e in m["enemies"]:
            if not e["dropped"] and abs(e["x"] - m["x"]) < 260:
                e["vy"] = 2.2                         # start the dive
            if not e["dropped"] and abs(e["x"] - m["x"]) < 60:
                e["dropped"] = True
                e["vy"] = -2.5                        # pull up
                m["bombs"].append([e["x"], e["y"] + 20, e["vx"] * 0.3, 2.0])
            e["x"] += e["vx"]
            e["y"] = max(60, min(380, e["y"] + e["vy"]))
        m["enemies"] = [e for e in m["enemies"] if -160 < e["x"] < U.W + 160]
        for sh in m["shots"]:
            sh[0] += sh[2]
            sh[1] += sh[3]
        for sh in list(m["shots"]):                   # shells burst where you aimed
            if math.hypot(sh[0] - sh[4], sh[1] - sh[5]) < 22 or sh[1] < 0:
                m["shots"].remove(sh)
                m["bursts"].append((sh[0], sh[1], now))
                for e in list(m["enemies"]):
                    if math.hypot(e["x"] - sh[0], e["y"] - sh[1]) < 80:
                        m["enemies"].remove(e)
                        m["kills"] += 1
                        m["puffs"].append((e["x"], e["y"], now))
                for b in list(m["bombs"]):                 # flak can knock bombs out of the sky
                    if math.hypot(b[0] - sh[0], b[1] - sh[1]) < 60:
                        m["bombs"].remove(b)
                        m["puffs"].append((b[0], b[1], now))
        m["bursts"] = [b for b in m["bursts"] if now - b[2] < 400]
        for b in list(m["bombs"]):
            b[3] += 0.12
            b[0] += b[2]
            b[1] += b[3]
            if b[1] > m["y"] - 60:
                m["bombs"].remove(b)
                m["puffs"].append((b[0], b[1], now))
                if abs(b[0] - m["x"]) < 120:
                    m["hp"] -= 8
                    m["hurt_until"] = now + 300

    def flak(self, target=None):
        m, now = self.m, pygame.time.get_ticks()
        if now - m["last_shot"] < 230:
            return
        m["last_shot"] = now
        tx, ty = target or pygame.mouse.get_pos()
        gx, gy = m["x"] + 40, m["y"] - 120
        ang = math.atan2(ty - gy, tx - gx)
        m["shots"].append([gx, gy, math.cos(ang) * 22, math.sin(ang) * 22, tx, ty])

    def _sea_view(self):
        U = _ui()
        s, m = self.screen, self.m
        scenery.grad(s, (0, 0, U.W, self.HORIZON), (110, 150, 205), (225, 205, 180))
        scenery.grad(s, (0, self.HORIZON, U.W, U.H - self.HORIZON), (70, 140, 190), (20, 60, 110))
        for i in range(60):
            y = self.HORIZON + 6 + (i * 37) % (U.H - self.HORIZON)
            x = (i * 151 + m["dist"] * (0.3 + y / 900)) % (U.W + 40) - 20
            scenery.alpha_rect(s, (255, 255, 255, 50), (x, y, 14 + y / 30, 3), 2)

    def draw_antiair(self, mouse):
        s, m = self.screen, self.m
        now = pygame.time.get_ticks()
        self._sea_view()
        for e in m["enemies"]:
            pitch = -30 if e["vy"] > 0 else 25 if e["vy"] < 0 else 0
            scenery.jet_side(s, (e["x"], e["y"]), 0.45, "enemy", 1 if e["vx"] > 0 else -1,
                             pitch if e["vx"] > 0 else -pitch, self.ticks)
        for b in m["bombs"]:
            pygame.draw.ellipse(s, (40, 40, 44), (b[0] - 6, b[1] - 10, 12, 20))
        for sh in m["shots"]:
            pygame.draw.circle(s, (255, 230, 120), (sh[0], sh[1]), 4)
        for x, y, t0 in m["bursts"]:
            k = (now - t0) / 400
            scenery.alpha_ellipse(s, (70, 70, 70, int(200 * (1 - k))), (x - 30 - k * 20, y - 30 - k * 20,
                                                                        60 + k * 40, 60 + k * 40))
        self._puffs()
        jig = math.sin(self.ticks / 25) * 4 if self.ticks < m["hurt_until"] else 0
        scenery.boat_side(s, "warship", (m["x"] + jig, m["y"]), 0.95)
        _crosshair(s, mouse, (255, 255, 255))
        self._mission_hud("")
        _hint(s, "A / D steer · aim at the sky, click or hold to fire flak (it bursts where you aim) · dodge the bombs")

    def click_antiair(self, pos):
        self.flak(pos)

    def key_antiair(self, e):
        pass

    # ================================================================ warship: shore bombardment
    def init_shore(self):
        U = _ui()
        m, rng = self.m, self.m["rng"]
        m["x"], m["y"] = 300, U.H - 80
        pts = [(780, 260), (930, 235), (1100, 240), (840, 340), (990, 330), (1140, 345)]
        m["bunkers"] = [{"x": x, "y": y, "hp": 2, "phase": rng.uniform(0, 4000), "next_shot": 0} for x, y in pts]
        m["shells"] = []

    def _bunker_open(self, b, now):
        return ((now + b["phase"]) % 4000) < 2600

    def update_shore(self):
        U = _ui()
        if self._mission_over():
            return
        m, now, rng = self.m, pygame.time.get_ticks(), self.m["rng"]
        dx, _, fire = _keys()
        m["x"] = max(200, min(560, m["x"] + dx * 2.5))
        m["dist"] += 1
        if fire:
            self.shell_arc()
        for b in m["bunkers"]:
            if b["hp"] > 0 and self._bunker_open(b, now) and now >= b["next_shot"]:
                ang = math.atan2(m["y"] - 60 - b["y"], m["x"] - b["x"]) + rng.uniform(-0.08, 0.08)
                m["enemy_shots"].append([b["x"], b["y"], math.cos(ang) * 4, math.sin(ang) * 4])
                b["next_shot"] = now + rng.randint(2600, 3800)
        for sh in m["enemy_shots"]:
            sh[0] += sh[2]
            sh[1] += sh[3]
        m["enemy_shots"] = [s for s in m["enemy_shots"] if -20 < s[0] < U.W + 20 and s[1] < U.H + 20]
        for sh in list(m["enemy_shots"]):
            if abs(sh[0] - m["x"]) < 170 and abs(sh[1] - (m["y"] - 50)) < 50:
                m["enemy_shots"].remove(sh)
                m["hp"] -= 6
                m["hurt_until"] = now + 250
                m["puffs"].append((sh[0], sh[1], now))
        for sh in list(m["shells"]):
            t = (now - sh["t0"]) / sh["dur"]
            if t >= 1:
                m["shells"].remove(sh)
                m["puffs"].append((sh["tx"], sh["ty"], now))
                for b in m["bunkers"]:
                    if b["hp"] > 0 and math.hypot(b["x"] - sh["tx"], b["y"] - sh["ty"]) < 60:
                        if self._bunker_open(b, now):
                            b["hp"] -= 1
                            if b["hp"] <= 0:
                                m["kills"] += 1
                        break
        if m["kills"] >= len(m["bunkers"]):
            m["done"] = True

    def shell_arc(self, target=None):
        m, now = self.m, pygame.time.get_ticks()
        if now - m["last_shot"] < 380:
            return
        m["last_shot"] = now
        tx, ty = target or pygame.mouse.get_pos()
        sx, sy = m["x"] + 60, m["y"] - 120
        m["shells"].append({"sx": sx, "sy": sy, "tx": tx, "ty": ty, "t0": now,
                            "dur": 350 + math.hypot(tx - sx, ty - sy) * 0.4})

    def draw_shore(self, mouse):
        U = _ui()
        s, m = self.screen, self.m
        now = pygame.time.get_ticks()
        self._sea_view()
        island = [(640, 420), (700, 200), (820, 160), (1000, 170), (1180, 150), (1280, 180), (1280, 430)]
        pygame.draw.polygon(s, (150, 135, 105), island)
        pygame.draw.polygon(s, (110, 140, 80), [(700, 200), (820, 160), (1000, 170), (1180, 150), (1280, 180),
                                                (1280, 200), (700, 215)])
        for b in m["bunkers"]:
            if b["hp"] <= 0:
                scenery.alpha_ellipse(s, (40, 40, 40, 160), (b["x"] - 40, b["y"] - 16, 80, 32))
                continue
            pygame.draw.ellipse(s, (120, 116, 108), (b["x"] - 44, b["y"] - 30, 88, 60))
            open_ = self._bunker_open(b, now)
            pygame.draw.rect(s, (230, 120, 60) if open_ else (70, 68, 64), (b["x"] - 24, b["y"] - 10, 48, 12),
                             border_radius=4)
        for sh in m["shells"]:
            t = min(1.0, (now - sh["t0"]) / sh["dur"])
            x = sh["sx"] + (sh["tx"] - sh["sx"]) * t
            y = sh["sy"] + (sh["ty"] - sh["sy"]) * t - math.sin(t * math.pi) * 160
            pygame.draw.circle(s, (255, 230, 120), (x, y), 5)
        for sh in m["enemy_shots"]:
            pygame.draw.circle(s, (240, 90, 50), (sh[0], sh[1]), 6)
        self._puffs()
        jig = math.sin(self.ticks / 25) * 4 if self.ticks < m["hurt_until"] else 0
        scenery.boat_side(s, "warship", (m["x"] + jig, m["y"]), 0.95)
        _crosshair(s, mouse, (255, 255, 255))
        self._mission_hud("")
        _hint(s, "Click a bunker to lob a shell at it · only OPEN (orange) bunkers take damage · A / D to dodge")

    def click_shore(self, pos):
        self.shell_arc(pos)

    def key_shore(self, e):
        pass

    # ================================================================ special forces: room clearing (Delta) / ship boarding (SEAL)
    CQB_SPOTS = [(170, 330), (400, 300), (640, 330), (880, 300), (1110, 330), (520, 520), (780, 520)]

    def init_cqb(self):
        m = self.m
        m["figs"], m["room"], m["spawn_at"], m["last_click"] = [], 0, pygame.time.get_ticks() + 900, 0
        rng = m["rng"]
        skins, hairs = list(BODY_COLORS), [h for h in HAIR_COLORS if h != "Gray"]
        crew = "hardhat" if m["kind"] == "vbss" else ""
        m["civ_looks"] = [Character(rng.choice(("penis", "vagina")), "Civ", rng.choice(skins), rng.choice(hairs), crew)
                          for _ in range(6)]

    def init_vbss(self):
        self.init_cqb()

    def update_cqb(self):
        if self._mission_over():
            return
        m, now, rng = self.m, pygame.time.get_ticks(), self.m["rng"]
        speed = max(650, 1400 - m["room"] * 180)            # each room the bad guys get quicker
        live = [f for f in m["figs"] if not f["gone"]]
        if now >= m["spawn_at"] and len(live) < 3:
            used = {(f["x"], f["y"]) for f in live}
            free = [p for p in self.CQB_SPOTS if p not in used]
            if free:
                x, y = rng.choice(free)
                tango = rng.random() < 0.65
                m["figs"].append({"x": x, "y": y, "tango": tango, "t0": now, "dur": speed if tango else 1700,
                                  "gone": False, "look": rng.choice(m["civ_looks"])})
            m["spawn_at"] = now + rng.randint(350, 800)
        for f in live:
            if now - f["t0"] >= f["dur"]:
                f["gone"] = True
                if f["tango"]:                               # he got a shot off
                    m["hp"] -= 11
                    m["hurt_until"] = now + 250
        m["figs"] = [f for f in m["figs"] if not f["gone"] or now - f["t0"] < 3000]

    def cqb_shoot(self, pos):
        m, now = self.m, pygame.time.get_ticks()
        if now - m["last_click"] < 140:
            return
        m["last_click"] = now
        for f in m["figs"]:
            if not f["gone"] and abs(pos[0] - f["x"]) < 40 and f["y"] - 120 < pos[1] < f["y"] + 5:
                f["gone"] = True
                m["puffs"].append((f["x"], f["y"] - 60, now))
                if f["tango"]:
                    m["kills"] += 1
                    if m["kills"] % 5 == 0:
                        m["room"] += 1
                        self._fmsg_mission("ROOM CLEAR! Stack up on the next door...")
                else:
                    m["perf_mult"] = max(0.0, m.get("perf_mult", 1.0) - 0.2)
                    self._fmsg_mission("NO! That was a hostage. Check your targets!" if m["kind"] == "cqb"
                                       else "NO! That was ship's crew. Check your targets!")
                return

    def draw_cqb(self, mouse):
        U = _ui()
        s, m = self.screen, self.m
        now = pygame.time.get_ticks()
        vbss = m["kind"] == "vbss"
        if vbss:                                             # deck of a hijacked freighter at night
            scenery.grad(s, (0, 0, U.W, 230), (20, 30, 60), (60, 70, 100))
            scenery.grad(s, (0, 230, U.W, U.H - 230), (110, 105, 100), (70, 66, 62))
            for i, col in enumerate(((180, 60, 50), (50, 100, 160), (200, 150, 50), (70, 130, 80), (150, 60, 50))):
                scenery.grad(s, (40 + i * 250, 150, 220, 200), shade_(col, 1.1), shade_(col, 0.75), 4)
                for x in range(48 + i * 250, 250 + i * 250, 18):
                    pygame.draw.line(s, shade_(col, 0.7), (x, 156), (x, 344), 2)
            pygame.draw.rect(s, (200, 200, 205), (0, 600, U.W, 8))
        else:                                                # inside a Raider-held building
            tint = [(150, 140, 125), (130, 140, 150), (150, 130, 135), (125, 140, 125)][m["room"] % 4]
            scenery.grad(s, (0, 0, U.W, U.H), tint, shade_(tint, 0.6))
            scenery.grad(s, (0, 470, U.W, U.H - 470), shade_(tint, 0.7), shade_(tint, 0.45))
        for x, y in self.CQB_SPOTS:                         # doorways / hatches the figures pop out of
            r = pygame.Rect(x - 46, y - 140, 92, 140)
            scenery.grad(s, r, (25, 25, 30), (45, 42, 40), 6)
        for f in m["figs"]:
            if f["gone"]:
                continue
            look = RAIDER if f["tango"] else f["look"]
            draw_character(s, look, (f["x"], f["y"]), 0.42, mood=80 if f["tango"] else 15, ticks=self.ticks)
            if f["tango"]:
                left = 1 - (now - f["t0"]) / f["dur"]
                pygame.draw.rect(s, (60, 60, 64), (f["x"] + 18, f["y"] - 70, 34, 8), border_radius=3)   # rifle
                pygame.draw.circle(s, (240, 80, 60), (f["x"], f["y"] - 140), int(6 + 10 * left), 2)
            else:
                t = _ui().F(12).render("DON'T SHOOT!", True, (255, 245, 200))
                s.blit(t, t.get_rect(center=(f["x"], f["y"] - 135)))
        self._puffs()
        if not vbss:                                         # your rifle at the bottom of the screen
            pygame.draw.polygon(s, (40, 42, 46), [(U.W // 2 + 60, U.H), (mouse[0] * 0.15 + U.W // 2, U.H - 140),
                                                  (mouse[0] * 0.15 + U.W // 2 + 30, U.H - 140), (U.W // 2 + 140, U.H)])
        _crosshair(s, mouse, (255, 255, 255))
        self._mission_hud("")
        self._mission_msg()
        _hint(s, "Click the armed Raiders before they fire · NEVER shoot hostages/crew · each 5 down clears a room")

    def click_cqb(self, pos):
        self.cqb_shoot(pos)

    def key_cqb(self, e):
        pass

    update_vbss = update_cqb
    draw_vbss = draw_cqb
    click_vbss = click_cqb
    key_vbss = key_cqb

    # ================================================================ Delta: HALO jump
    ALT0 = 4000

    def init_halo(self):
        self._new_jump()

    def _new_jump(self):
        U = _ui()
        m, rng = self.m, self.m["rng"]
        m["x"], m["alt"], m["chute"], m["dz"] = rng.randint(200, U.W - 200), self.ALT0, False, rng.randint(250, U.W - 250)
        m["wind"] = rng.uniform(-0.8, 0.8)
        m["lights"] = [{"x": rng.randint(100, U.W - 100), "a": rng.uniform(0, 6), "v": rng.uniform(0.6, 1.2)}
                       for _ in range(2)]
        m["spotted_at"] = 0

    def update_halo(self):
        U = _ui()
        if self._mission_over():
            return
        m, now = self.m, pygame.time.get_ticks()
        dx, _, _ = _keys()
        if m.get("landed_until", 0) > now:
            return
        m["x"] = max(30, min(U.W - 30, m["x"] + dx * (3.5 if not m["chute"] else 2.2) + (m["wind"] if m["chute"] else 0)))
        m["alt"] -= 5 if m["chute"] else 22
        m["dist"] += 1
        py = self._halo_y()
        for L in m["lights"]:                                 # sweeping searchlights from the ground
            L["a"] += 0.012 * L["v"]
            bx = L["x"] + math.sin(L["a"]) * 400 * (U.H - 80 - py) / U.H
            if abs(bx - m["x"]) < 40 and now - m["spotted_at"] > 800 and m["alt"] < self.ALT0 * 0.8:
                m["spotted_at"] = now
                m["hp"] -= 8
                m["hurt_until"] = now + 300
                self._fmsg_mission("Spotted by a searchlight! Tracer fire!")
        if m["alt"] <= 0:
            if not m["chute"]:
                m["hp"] -= 30
                m["hurt_until"] = now + 400
                self._fmsg_mission("You pulled way too late! Rough landing.")
            elif abs(m["x"] - m["dz"]) < 70:
                m["kills"] += 1
                self._fmsg_mission("Right on the drop zone. Silent and invisible.")
            else:
                self._fmsg_mission("Off target. You'll have to hike in.")
            if m["kills"] >= 3:
                m["done"] = True
            else:
                m["landed_until"] = now + 1200
                self._new_jump()

    def _halo_y(self):
        U = _ui()
        return 120 + (1 - self.m["alt"] / self.ALT0) * (U.H - 210)

    def pull_chute(self):
        m = self.m
        if m["chute"] or m["alt"] <= 0:
            return
        m["chute"] = True
        if m["alt"] > self.ALT0 * 0.45:
            self._fmsg_mission("Chute open way too high: the wind will push you around.")
            m["wind"] *= 2.5

    def draw_halo(self, mouse):
        U = _ui()
        s, m = self.screen, self.m
        scenery.grad(s, (0, 0, U.W, U.H), (8, 10, 30), (30, 40, 60))
        for i in range(60):
            pygame.draw.circle(s, (220, 220, 240), ((i * 211) % U.W, (i * 97) % 380), 1)
        for i in range(6):                                    # clouds rushing up past you
            y = (i * 160 - m["dist"] * (6 if not m["chute"] else 2)) % (U.H + 200) - 100
            for dx, r in ((0, 40), (40, 55), (90, 36)):
                scenery.alpha_ellipse(s, (120, 130, 160, 70), ((i * 287) % U.W + dx - r, y - r * 0.6, r * 2, r * 1.2))
        gy = U.H - 80
        scenery.grad(s, (0, gy, U.W, 80), (40, 60, 40), (20, 30, 20))
        pygame.draw.circle(s, (240, 200, 60), (m["dz"], gy + 12), 26, 3)                  # IR strobe drop zone
        if (pygame.time.get_ticks() // 300) % 2:
            pygame.draw.circle(s, (255, 240, 160), (m["dz"], gy + 12), 6)
        py = self._halo_y()
        for L in m["lights"]:
            bx = L["x"] + math.sin(L["a"]) * 400
            beam = pygame.Surface((U.W, U.H), pygame.SRCALPHA)
            pygame.draw.polygon(beam, (255, 250, 200, 45), [(L["x"] - 8, gy), (L["x"] + 8, gy), (bx + 50, 0), (bx - 50, 0)])
            s.blit(beam, (0, 0))
        x = m["x"]
        if m["chute"]:
            pygame.draw.ellipse(s, (60, 70, 60), (x - 60, py - 110, 120, 50))
            for sx in (-50, 0, 50):
                pygame.draw.line(s, (150, 150, 150), (x + sx, py - 70), (x, py - 30), 1)
        draw_character(s, self.gs.character, (x, py + 40), 0.3, ticks=self.ticks, uniform="delta",
                       medals=self.gs.medals)
        # altimeter
        box = pygame.Rect(U.W - 80, 120, 30, 300)
        scenery.alpha_rect(s, (0, 0, 0, 150), box.inflate(12, 12), 8)
        ok_top = box.bottom - box.h * 0.35
        scenery.alpha_rect(s, (90, 200, 110, 120), (box.x, ok_top, box.w, box.h * 0.27), 4)
        pygame.draw.rect(s, (255, 200, 60), (box.x - 4, box.bottom - box.h * m["alt"] / self.ALT0 - 3, box.w + 8, 6))
        s.blit(U.F(12).render("ALT", True, (230, 230, 230)), (box.x, box.y - 22))
        self._mission_hud("")
        self._mission_msg()
        _hint(s, "A / D steer · SPACE pops the chute (pull in the green band on the altimeter) · avoid searchlights")

    def click_halo(self, pos):
        self.pull_chute()

    def key_halo(self, e):
        if e.key == pygame.K_SPACE:
            self.pull_chute()

    # ================================================================ special forces: night raid on a compound
    def init_hvt(self):
        U = _ui()
        m, rng = self.m, self.m["rng"]
        beach = m["kind"] == "beachraid"
        m["walls"] = [pygame.Rect(r) for r in ((300, 120, 20, 300), (300, 120, 700, 20), (980, 120, 20, 300),
                                               (300, 400, 260, 20), (720, 400, 280, 20),
                                               (420, 200, 150, 110), (720, 200, 150, 110))]
        m["rooms"] = [(495, 330), (795, 330), (640, 180)]
        rx, ry = rng.choice(m["rooms"])
        m["target"] = {"x": rx, "y": ry, "state": "hiding"}
        m["guards"] = [{"x": x, "y": y, "dir": rng.uniform(0, 6.28), "turn": rng.choice((-1, 1)) * 0.012,
                        "next_shot": 0, "alert": False}
                       for x, y in ((350, 450), (640, 300), (900, 460), (640, 520), (1100, 300), (200, 300))]
        if beach:
            m["x"], m["y"], m["lz"] = 640, U.H - 50, (640, U.H - 30)
        else:
            m["x"], m["y"], m["lz"] = 100, U.H - 90, (100, U.H - 90)

    def init_beachraid(self):
        self.init_hvt()

    def update_hvt(self):
        U = _ui()
        if self._mission_over():
            return
        m, now, rng = self.m, pygame.time.get_ticks(), self.m["rng"]
        dx, dy, fire = _keys()
        ox, oy = m["x"], m["y"]
        m["x"] = max(20, min(U.W - 20, m["x"] + dx * 3))
        if any(r.collidepoint(m["x"], m["y"]) for r in m["walls"]):
            m["x"] = ox
        m["y"] = max(60, min(U.H - 20, m["y"] + dy * 3))
        if any(r.collidepoint(m["x"], m["y"]) for r in m["walls"]):
            m["y"] = oy
        if fire:
            self.hvt_shoot()
        for g in m["guards"]:
            if not g["alert"]:
                g["dir"] += g["turn"]
            dxg, dyg = m["x"] - g["x"], m["y"] - g["y"]
            d = math.hypot(dxg, dyg)
            ang = math.atan2(dyg, dxg)
            diff = abs((ang - g["dir"] + math.pi) % math.tau - math.pi)
            if d < 230 and diff < 0.5:
                if not g["alert"]:
                    self._fmsg_mission("You've been seen!")
                g["alert"] = True
            if g["alert"]:
                g["dir"] = ang
                if now >= g["next_shot"]:
                    a = ang + rng.uniform(-0.12, 0.12)
                    m["enemy_shots"].append([g["x"], g["y"], math.cos(a) * 6, math.sin(a) * 6])
                    g["next_shot"] = now + rng.randint(800, 1300)
        self._move_shots(m)
        for sh in list(m["shots"]):
            if any(r.collidepoint(sh[0], sh[1]) for r in m["walls"]):
                m["shots"].remove(sh)
                continue
            for g in list(m["guards"]):
                if math.hypot(sh[0] - g["x"], sh[1] - g["y"]) < 22:
                    m["guards"].remove(g)
                    if sh in m["shots"]:
                        m["shots"].remove(sh)
                    m["puffs"].append((g["x"], g["y"], now))
                    break
        m["enemy_shots"] = [sh for sh in m["enemy_shots"] if not any(r.collidepoint(sh[0], sh[1]) for r in m["walls"])]
        self._player_hit(m, now, m["x"], m["y"], 20, 10)
        t = m["target"]
        if t["state"] == "hiding" and math.hypot(t["x"] - m["x"], t["y"] - m["y"]) < 40:
            t["state"] = "captured"
            m["kills"] = 1
            self._fmsg_mission("JACKPOT! Target captured alive. Get to the extraction point!")
        if t["state"] == "captured":
            t["x"] += (m["x"] - 26 - t["x"]) * 0.15
            t["y"] += (m["y"] + 10 - t["y"]) * 0.15
            if math.hypot(m["x"] - m["lz"][0], m["y"] - m["lz"][1]) < 80:
                m["kills"] = 2
                m["done"] = True

    def hvt_shoot(self, target=None):
        m, now = self.m, pygame.time.get_ticks()
        if now - m["last_shot"] < 220:
            return
        m["last_shot"] = now
        tx, ty = target or pygame.mouse.get_pos()
        a = math.atan2(ty - m["y"], tx - m["x"])
        m["shots"].append([m["x"], m["y"], math.cos(a) * 13, math.sin(a) * 13])

    def draw_hvt(self, mouse):
        U = _ui()
        s, m = self.screen, self.m
        beach = m["kind"] == "beachraid"
        scenery.grad(s, (0, 0, U.W, U.H), (60, 70, 55), (40, 48, 38))
        if beach:
            scenery.grad(s, (0, U.H - 140, U.W, 140), (170, 160, 120), (150, 140, 100))
            scenery.grad(s, (0, U.H - 50, U.W, 50), (40, 70, 110), (20, 40, 70))
        scenery.grad(s, (300, 120, 700, 300), (90, 85, 70), (70, 66, 54))                 # compound yard
        for r in m["walls"]:
            scenery.grad(s, r, (150, 140, 120), (110, 102, 88), 3)
        for g in m["guards"]:                                 # flashlight cones
            cone = pygame.Surface((U.W, U.H), pygame.SRCALPHA)
            pts = [(g["x"], g["y"])] + [(g["x"] + math.cos(g["dir"] + a) * 230, g["y"] + math.sin(g["dir"] + a) * 230)
                                        for a in (-0.5, 0, 0.5)]
            pygame.draw.polygon(cone, (255, 250, 200, 70 if not g["alert"] else 110), pts)
            s.blit(cone, (0, 0))
            draw_character(s, RAIDER, (g["x"], g["y"] + 30), 0.26, ticks=self.ticks)
        lz = m["lz"]
        if beach:
            scenery.boat_side(s, "gunboat", (lz[0], lz[1] + 10), 0.6)
        else:
            pygame.draw.circle(s, (240, 220, 90), lz, 40, 3)
            t = U.F(14).render("HELO", True, (240, 220, 90))
            s.blit(t, t.get_rect(center=lz))
        t = m["target"]
        if t["state"] == "captured" or math.hypot(t["x"] - m["x"], t["y"] - m["y"]) < 260:
            draw_character(s, Character("penis", "HVT", "Tan", "Gray", "goldchain"), (t["x"], t["y"] + 30), 0.26,
                           mood=10, ticks=self.ticks)
        self._draw_shots(m)
        self._puffs()
        uni = "seal" if beach else "delta"
        draw_character(s, self.gs.character, (m["x"], m["y"] + 30), 0.28, ticks=self.ticks, uniform=uni,
                       medals=self.gs.medals)
        nvg = pygame.Surface((U.W, U.H), pygame.SRCALPHA)     # night vision tint
        nvg.fill((40, 255, 90, 38))
        s.blit(nvg, (0, 0))
        _crosshair(s, mouse, (200, 255, 200))
        self._mission_hud("")
        self._mission_msg()
        _hint(s, "WASD move · mouse aim, click to fire · stay out of flashlights · find & grab the TARGET, then extract")

    def click_hvt(self, pos):
        self.hvt_shoot(pos)

    def key_hvt(self, e):
        pass

    update_beachraid = update_hvt
    draw_beachraid = draw_hvt
    click_beachraid = click_hvt
    key_beachraid = key_hvt

    # ================================================================ SEALs: combat swimmers with limpet mines
    def init_limpet(self):
        m = self.m
        m["x"], m["y"] = 80, 520
        m["hulls"] = [{"x": x, "mined": False, "prog": 0.0} for x in (380, 720, 1060)]
        m["boat_x"], m["boat_v"] = 600.0, 2.0

    def update_limpet(self):
        U = _ui()
        if self._mission_over():
            return
        m, now = self.m, pygame.time.get_ticks()
        dx, dy, hold = _keys()
        m["x"] = max(30, min(U.W - 30, m["x"] + dx * 3))
        m["y"] = max(self.SURFACE + 45, min(U.H - 40, m["y"] + dy * 3))
        m["dist"] += 0.5
        m["boat_x"] += m["boat_v"]
        if not 150 < m["boat_x"] < U.W - 150:
            m["boat_v"] *= -1
        depth = (m["y"] - self.SURFACE)
        half = depth * 0.35
        if abs(m["x"] - m["boat_x"]) < half and depth < 380:          # inside the searchlight cone
            m["hp"] -= 0.5
            m["hurt_until"] = now + 100
            if now - m.get("msg_until", 0) > 0:
                self._fmsg_mission("SPOTTED! Get out of the light!")
        for h in m["hulls"]:
            near = abs(m["x"] - h["x"]) < 90 and m["y"] < self.SURFACE + 110 and not h["mined"]
            if near and hold:
                h["prog"] = min(1.0, h["prog"] + 1 / 90)
                if h["prog"] >= 1:
                    h["mined"] = True
                    m["kills"] += 1
                    self._fmsg_mission(f"Mine {m['kills']} set. Timer running...")
                    if m["kills"] >= 3:
                        m["done"] = True
                        for hh in m["hulls"]:
                            m["puffs"].append((hh["x"], self.SURFACE, now + 600))

    def draw_limpet(self, mouse):
        U = _ui()
        s, m = self.screen, self.m
        self._underwater_bg()
        for h in m["hulls"]:                                   # ships at anchor, seen from below
            pygame.draw.ellipse(s, (30, 32, 36), (h["x"] - 150, self.SURFACE - 40, 300, 110))
            if h["mined"]:
                pygame.draw.circle(s, (240, 80, 60) if (pygame.time.get_ticks() // 250) % 2 else (80, 30, 30),
                                   (h["x"], self.SURFACE + 60), 8)
            elif h["prog"] > 0:
                pygame.draw.rect(s, (255, 220, 90), (h["x"] - 40, self.SURFACE + 80, 80 * h["prog"], 6))
        bx = m["boat_x"]
        scenery.boat_side(s, "gunboat", (bx, self.SURFACE - 6), 0.55, enemy=True, facing=1 if m["boat_v"] > 0 else -1)
        light = pygame.Surface((U.W, U.H), pygame.SRCALPHA)
        pygame.draw.polygon(light, (255, 250, 190, 60), [(bx, self.SURFACE), (bx - 133, self.SURFACE + 380),
                                                         (bx + 133, self.SURFACE + 380)])
        s.blit(light, (0, 0))
        self._puffs()
        diver = pygame.Surface((140, 140), pygame.SRCALPHA)
        draw_character(diver, self.gs.character, (70, 130), 0.34, ticks=self.ticks, uniform="seal", shadow=False,
                       bob=False)
        diver = pygame.transform.rotate(diver, -80)
        s.blit(diver, diver.get_rect(center=(m["x"], m["y"])))
        for i in range(2):                                     # fins
            pygame.draw.ellipse(s, (20, 22, 26), (m["x"] - 78, m["y"] - 10 + i * 12, 30, 9))
        self._mission_hud("")
        self._mission_msg()
        _hint(s, "WASD swim · stay out of the patrol boat's light · HOLD SPACE under each hull to fix a mine")

    def click_limpet(self, pos):
        pass

    def key_limpet(self, e):
        pass


def shade_(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c)
