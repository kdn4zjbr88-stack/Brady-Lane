"""Football scenes: watch a game live, and kick field goals. Mixed into ui.App."""
from __future__ import annotations

import math

import pygame

from . import football, scenery
from .art import draw_character
from .model import Character

DRIVE_MS = 2600


def _ui():
    from . import ui
    return ui


class FootballMixin:
    # ================================================================ watching
    def start_fbwatch(self, league):
        self.fb = {"league": league, "sim": football.new_sim(self.gs, league), "drive": None, "t0": 0,
                   "fast": False, "final_until": 0}
        self.popup = None
        self.scene = "fbwatch"

    def update_fbwatch(self):
        fb, now = self.fb, pygame.time.get_ticks()
        if fb["final_until"]:
            if now > fb["final_until"]:
                self.end_fbwatch()
            return
        dur = DRIVE_MS / (4 if fb["fast"] else 1)
        if fb["drive"] is None or now - fb["t0"] > dur:
            if fb["sim"].over:
                fb["final_until"] = now + 2600
                return
            fb["drive"] = fb["sim"].next_drive(self.gs.rng)
            fb["t0"] = now

    def end_fbwatch(self):
        fb, gs = self.fb, self.gs
        fb["sim"].sim_to_end(gs.rng)
        football.finish_game(gs, fb["league"], fb["sim"].score["home"], fb["sim"].score["away"], played=False)
        gs.advance()
        self.scene = "world"
        self.after_action()

    def key_fbwatch(self, e):
        fb = self.fb
        if e.key == pygame.K_SPACE:
            fb["fast"] = not fb["fast"]
        elif e.key == pygame.K_s:
            fb["sim"].sim_to_end(self.gs.rng)
            fb["drive"] = None
            fb["final_until"] = pygame.time.get_ticks() + 2600
        elif e.key == pygame.K_ESCAPE:
            self.end_fbwatch()

    def click_fbwatch(self, pos):
        self.fb["fast"] = not self.fb["fast"]

    def draw_fbwatch(self, mouse):
        U = _ui()
        s, fb = self.screen, self.fb
        sim, league = fb["sim"], fb["league"]
        team = football.TEAMS[league]
        home_c, away_c = team["colors"][1], (200, 40, 60)
        scenery.grad(s, (0, 0, U.W, U.H), (40, 45, 60), (20, 22, 30))
        for row in range(4):                                          # crowd
            for x in range(0, U.W, 10):
                c = [(240, 200, 160), (120, 80, 50), home_c, (250, 250, 250)][(x // 10 + row) % 4]
                pygame.draw.circle(s, c, (x + 5, 120 + row * 12), 4)
        field = pygame.Rect(110, 175, U.W - 220, 400)
        scenery.paint_gridiron(s, field, home=home_c, away=away_c)
        ez = field.w // 12
        yard_px = (field.w - 2 * ez) / 100

        def x_at(yard, side):            # home attacks right, away attacks left
            return field.x + ez + (yard if side == "home" else 100 - yard) * yard_px

        now = pygame.time.get_ticks()
        dr = fb["drive"]
        dur = DRIVE_MS / (4 if fb["fast"] else 1)
        t = min(1.0, (now - fb["t0"]) / dur) if dr else 1.0
        if dr:
            yard = dr.start + dr.yards * min(1.0, t / 0.8)
            bx = x_at(min(100, yard), dr.team)
            off = Character("penis", "O", "Brown", "Black", "redcap" if dr.team == "home" else "raider")
            dfn = Character("penis", "D", "Tan", "Brown", "raider" if dr.team == "home" else "redcap")
            d = 1 if dr.team == "home" else -1
            for i in range(5):
                draw_character(s, dfn, (bx + d * (40 + (i % 2) * 30), field.y + 90 + i * 60), 0.22, ticks=self.ticks)
                draw_character(s, off, (bx - d * (20 + (i % 2) * 26), field.y + 100 + i * 60), 0.22, ticks=self.ticks,
                               frame=int(self.ticks / 100) % 4)
            pygame.draw.ellipse(s, (130, 75, 40), (bx - 12, field.centery - 7, 24, 14))
            pygame.draw.line(s, (250, 250, 250), (bx - 5, field.centery), (bx + 5, field.centery), 2)
            if t > 0.35:
                col = (255, 220, 90) if dr.points and dr.team == "home" else (255, 255, 255)
                tx = U.F(24).render(dr.text, True, col)
                r = tx.get_rect(center=(U.W // 2, 620))
                scenery.alpha_rect(s, (0, 0, 0, 160), r.inflate(40, 18), 14)
                s.blit(tx, r)
        box = pygame.Rect(U.W // 2 - 330, 14, 660, 70)
        U.panel(s, box, 225, 14)
        hname, aname = team["short"], sim.opp
        q = "FINAL" if sim.over else f"Q{sim.quarter}"
        s.blit(U.F(22).render(f"{aname}  {sim.score['away']}", True, (255, 255, 255)), (box.x + 20, box.y + 20))
        hs = U.F(22).render(f"{sim.score['home']}  {hname}", True, (255, 220, 90))
        s.blit(hs, hs.get_rect(topright=(box.right - 20, box.y + 20)))
        qt = U.F(18).render(q, True, U.ACCENT)
        s.blit(qt, qt.get_rect(center=(box.centerx, box.centery)))
        if fb["final_until"]:
            h, a = sim.score["home"], sim.score["away"]
            msg = f"FINAL: {team['name']} {h}, {sim.opp} {a}"
            tx = U.F(36).render(msg, True, (255, 220, 90) if h > a else (255, 255, 255))
            r = tx.get_rect(center=(U.W // 2, 380))
            scenery.alpha_rect(s, (0, 0, 0, 190), r.inflate(50, 30), 18)
            s.blit(tx, r)
        h = U.F(14, False).render(f"{team['name']} vs {sim.opp} · SPACE fast-forward{' (ON)' if fb['fast'] else ''}"
                                  " · S skip to the end · Esc leave", True, U.TEXT)
        r = h.get_rect(center=(U.W // 2, U.H - 14))
        scenery.alpha_rect(s, (0, 0, 0, 150), r.inflate(20, 6), 8)
        s.blit(h, r)

    # ================================================================ kicking
    def start_kick(self, league=None):
        """league=None: practice. Otherwise you're kicking in today's real game."""
        self.kick = {"league": league, "dists": football.kick_distances(self.gs.rng), "i": 0, "phase": "aim",
                     "t0": pygame.time.get_ticks(), "aim": 0.0, "power": 0.0, "made": 0, "result": None, "res_t": 0}
        self.popup = None
        self.scene = "kick"

    def update_kick(self):
        k, now = self.kick, pygame.time.get_ticks()
        el = (now - k["t0"]) / 1000
        if k["phase"] == "aim":
            k["aim"] = math.sin(el * 2.6)
        elif k["phase"] == "power":
            k["power"] = abs(math.sin(el * 2.2))
        elif k["phase"] == "result" and now - k["res_t"] > 1500:
            k["i"] += 1
            if k["i"] >= len(k["dists"]):
                return self.end_kick()
            k["phase"], k["t0"] = "aim", now

    def kick_press(self):
        k, now = self.kick, pygame.time.get_ticks()
        if k["phase"] == "aim":
            k["phase"], k["t0"] = "power", now
        elif k["phase"] == "power":
            good = football.kick_result(k["aim"], k["power"], k["dists"][k["i"]])
            k["made"] += int(good)
            k["result"], k["res_t"], k["phase"] = good, now, "result"

    def end_kick(self):
        gs, k = self.gs, self.kick
        attempts = len(k["dists"])
        if k["league"]:
            home, away = football.play_result(gs, k["league"], k["made"], attempts)
            football.finish_game(gs, k["league"], home, away, played=True)
        else:
            gs.adjust(mood=3 + k["made"] * 2, energy=-8)
            gs.say(f"Kicking practice: {k['made']} of {attempts} through the uprights.")
        gs.advance()
        self.scene = "world"
        self.after_action()

    def key_kick(self, e):
        if e.key in (pygame.K_SPACE, pygame.K_RETURN):
            self.kick_press()
        elif e.key == pygame.K_ESCAPE and not self.kick["league"]:
            self.end_kick()

    def click_kick(self, pos):
        self.kick_press()

    def draw_kick(self, mouse):
        U = _ui()
        s, k, gs = self.screen, self.kick, self.gs
        now = pygame.time.get_ticks()
        scenery.grad(s, (0, 0, U.W, 260), (60, 80, 130), (150, 160, 190))
        for row in range(5):
            for x in range(0, U.W, 9):
                c = [(240, 200, 160), (120, 80, 50), (230, 80, 140), (250, 250, 250), (60, 110, 200)][(x // 9 + row * 2) % 5]
                pygame.draw.circle(s, c, (x + 4, 70 + row * 14), 4)
        scenery.grad(s, (0, 180, U.W, U.H - 180), (80, 150, 75), (60, 125, 60))
        cx = U.W // 2
        for i in range(10):                                   # yard lines in perspective
            y = 200 + i * i * 6
            pygame.draw.line(s, (240, 240, 240), (cx - 120 - i * 50, y), (cx + 120 + i * 50, y), 2)
        dist = k["dists"][min(k["i"], len(k["dists"]) - 1)]
        post_w = max(60, 150 - dist * 1.5)
        top = 120
        pygame.draw.line(s, (250, 220, 60), (cx, top + 110), (cx, top + 150), 8)
        pygame.draw.line(s, (250, 220, 60), (cx - post_w, top + 110), (cx + post_w, top + 110), 8)
        for px in (cx - post_w, cx + post_w):
            pygame.draw.line(s, (250, 220, 60), (px, top), (px, top + 110), 7)
        ball = (cx, 600)
        if k["phase"] == "result":
            p = min(1.0, (now - k["res_t"]) / 900)
            tx = cx + k["aim"] * post_w * 2.2 * p
            ty = 600 - (600 - (top + 60 if k["power"] >= 0.35 + (dist - 20) / 60 else top + 200)) * p
            r = 16 - 10 * p
            pygame.draw.ellipse(s, (130, 75, 40), (tx - r, ty - r * 0.7, 2 * r, 1.4 * r))
            msg = "IT'S GOOD!" if k["result"] else "NO GOOD!"
            t = U.F(46).render(msg, True, (255, 220, 90) if k["result"] else (240, 240, 240))
            rr = t.get_rect(center=(cx, 330))
            scenery.alpha_rect(s, (0, 0, 0, 150), rr.inflate(40, 20), 14)
            s.blit(t, rr)
        else:
            pygame.draw.ellipse(s, (130, 75, 40), (ball[0] - 16, ball[1] - 11, 32, 22))
            ang = -math.pi / 2 + k["aim"] * 0.5
            ex, ey = ball[0] + math.cos(ang) * 200, ball[1] + math.sin(ang) * 200
            pygame.draw.line(s, (255, 255, 255), ball, (ex, ey), 4)
            pygame.draw.circle(s, (255, 220, 90), (ex, ey), 8)
        draw_character(s, gs.character, (cx - 150, 690), 0.8, gs.mood, gs.energy, ticks=self.ticks,
                       fat=gs.fat_level, muscle=gs.muscle_level)
        bar = pygame.Rect(U.W - 120, 260, 40, 300)                     # power meter
        scenery.alpha_rect(s, (0, 0, 0, 120), bar.inflate(10, 10), 10)
        need = 0.35 + (dist - 20) / 60
        ny = bar.bottom - need * bar.h
        h = int(bar.h * k["power"]) if k["phase"] != "aim" else 0
        if h:
            scenery.grad(s, (bar.x, bar.bottom - h, bar.w, h), (250, 220, 80), (220, 80, 60), 6)
        pygame.draw.line(s, (255, 255, 255), (bar.x - 8, ny), (bar.right + 8, ny), 3)
        s.blit(U.F(14).render("POWER", True, U.TEXT), (bar.x - 6, bar.bottom + 10))
        box = pygame.Rect(16, 16, 380, 84)
        U.panel(s, box, 210, 12)
        title = "Practice kicks" if not k["league"] else f"{football.TEAMS[k['league']]['name']} vs {football.opponent(gs, k['league'])}"
        s.blit(U.F(17).render(title, True, (255, 215, 90)), (box.x + 12, box.y + 8))
        s.blit(U.F(16).render(f"Kick {min(k['i'] + 1, len(k['dists']))}/{len(k['dists'])} · {dist} yards · made {k['made']}",
                              True, U.TEXT), (box.x + 12, box.y + 36))
        step = {"aim": "1) SPACE to lock your aim (stop the arrow in the middle)",
                "power": "2) SPACE to lock power (above the white line)", "result": ""}[k["phase"]]
        s.blit(U.F(13, False).render(step, True, U.MUTED), (box.x + 12, box.y + 62))
