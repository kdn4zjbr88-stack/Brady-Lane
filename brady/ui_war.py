"""Deployments: briefings, ground combat (soldiers), dogfights (pilots) and debriefs.

Cartoon violence only: Raiders vanish in a puff of smoke when hit. Mixed into ui.App.
"""
from __future__ import annotations

import math
import random

import pygame

from . import military, scenery
from .art import draw_character
from .model import Character

MISSION_SECONDS = 60
RAIDER = Character("penis", "Raider", "Tan", "Brown", "raider")
KILL_TARGET = {"combat": 14, "dogfight": 10}


def _ui():
    from . import ui
    return ui


class WarMixin:
    # ================================================================ deployment flow
    def start_deployment(self):
        err = military.start_deployment(self.gs)
        if err:
            return self.show_toast(err)
        self.popup = None
        self.dep = {"i": 0, "phase": "brief", "outcome": "", "perf": 0.0, "medals_before": len(self.gs.medals)}
        self.scene = "deploy"

    def deploy_continue(self):
        gs, dep = self.gs, self.dep
        if dep["phase"] == "brief":
            gs.mission_name_cache = military.mission_name(gs, dep["i"])
            dep["medals_before"] = len(gs.medals)
            self.start_mission("dogfight" if gs.job == "pilot" else "combat")
            return
        # debrief -> next
        if dep["outcome"] == "kia" or gs.game_over:
            self.scene = "over"
            return
        if dep["outcome"] == "wounded" or dep["i"] + 1 >= military.MISSIONS_PER_DEPLOYMENT:
            military.end_deployment(gs)
            self.warp("town", BUILDING_OUTSIDE("base"))
            self.scene = "world"
            self.after_action()
            return
        dep["i"] += 1
        dep["phase"] = "brief"

    def mission_done(self, perf, hp):
        gs, dep = self.gs, self.dep
        perf = max(0.0, min(1.0, perf))
        gs.mission_scores.append(perf)
        dep["perf"], dep["hp"] = perf, hp
        dep["outcome"] = military.resolve_mission(gs, perf, hp)
        if dep["outcome"] != "kia":
            gs.adjust(energy=-25, hygiene=-30, fullness=-10)
            gs.exercise(4, 3)
            gs.advance(4)                          # a day in the field
        dep["new_medals"] = gs.medals[dep["medals_before"]:]
        dep["phase"] = "debrief"
        self.scene = "deploy"

    def draw_deploy(self, mouse):
        U = _ui()
        s, gs, dep = self.screen, self.gs, self.dep
        scenery.grad(s, (0, 0, U.W, U.H), (60, 70, 50), (25, 30, 22))
        for i in range(0, U.W, 80):
            scenery.alpha_rect(s, (255, 255, 255, 8), (i, 0, 40, U.H))
        box = pygame.Rect(U.W // 2 - 420, 70, 840, 520)
        U.panel(s, box, 220, 20)
        uniform = gs.job if gs.job in ("soldier", "pilot") else "soldier"
        draw_character(s, gs.character, (box.x + 150, box.bottom - 60), 1.0, gs.mood, gs.energy, ticks=self.ticks,
                       uniform=uniform, medals=gs.medals, fat=gs.fat_level, muscle=gs.muscle_level,
                       rank=military.insignia(gs))
        x = box.x + 300
        rank = military.rank_title(gs)
        if rank:
            s.blit(U.F(16).render(rank, True, (230, 200, 110)), (box.x + 40, box.y + 30))
        if dep["phase"] == "brief":
            title = f"MISSION {dep['i'] + 1} OF {military.MISSIONS_PER_DEPLOYMENT}"
            name = military.mission_name(gs, dep["i"])
            lines = [f"Objective: {name}.",
                     f"Enemy: the {military.ENEMY}.",
                     ("Take down at least 10 enemy jets. Watch your six." if gs.job == "pilot"
                      else "Take out at least 14 Raiders. Stay behind cover."),
                     "Do your duty. Freeze up out there and you may not come home.",
                     f"Health {int(gs.health)} · Energy {int(gs.energy)}" + ("  (rest before you go!)" if gs.health < 40 else "")]
            btn = "Begin mission"
        else:
            out = dep["outcome"]
            title = {"ok": "MISSION COMPLETE", "wounded": "WOUNDED IN ACTION", "kia": "KILLED IN ACTION"}[out]
            lines = [f"Performance: {int(dep['perf'] * 100)}%"]
            if dep.get("new_medals"):
                lines.append("Awarded: " + ", ".join(dep["new_medals"]))
            if out == "kia":
                lines += ["You gave everything for Genitopia.", "The whole town lines the streets for your funeral."]
                btn = "Continue"
            elif out == "wounded":
                lines += ["Medevaced home. Your deployment is over.", f"Health now {int(gs.health)}."]
                btn = "Fly home"
            else:
                last = dep["i"] + 1 >= military.MISSIONS_PER_DEPLOYMENT
                lines.append("Outstanding work, soldier." if dep["perf"] > 0.8 else "Mission accomplished." if dep["perf"] > 0.4
                             else "You survived. Barely. Your CO is not impressed.")
                btn = "Go home" if last else "Next mission"
        col = (230, 80, 80) if title.startswith("KILLED") else (255, 215, 90)
        s.blit(U.F(36).render(title, True, col), (x, box.y + 40))
        for i, ln in enumerate(lines):
            s.blit(U.F(19, False).render(ln, True, U.TEXT), (x, box.y + 110 + i * 34))
        medals = sorted(set(gs.medals))
        if medals:
            s.blit(U.F(15).render("Your medals: " + ", ".join(medals), True, U.MUTED), (x, box.bottom - 90))
        self.deploy_btn = U.Button((x, box.bottom - 60, 240, 50), btn, color=(150, 55, 70) if title.startswith("KILLED")
                                   else (80, 110, 60))
        self.deploy_btn.draw(s, mouse)

    def click_deploy(self, pos):
        if getattr(self, "deploy_btn", None) and self.deploy_btn.hit(pos):
            self.deploy_continue()

    def key_deploy(self, e):
        if e.key in (pygame.K_RETURN, pygame.K_SPACE):
            self.deploy_continue()

    # ================================================================ missions (shared)
    def start_mission(self, kind):
        U = _ui()
        self.m = {"kind": kind, "t0": pygame.time.get_ticks(), "hp": 100.0, "kills": 0, "x": U.W / 2,
                  "y": U.H - 120 if kind == "combat" else U.H / 2, "vy": 0.0, "enemies": [], "shots": [],
                  "enemy_shots": [], "puffs": [], "next_enemy": 0, "last_shot": 0, "aim": (U.W / 2, 200),
                  "rng": random.Random(self.gs.rng.random()), "hurt_until": 0, "dist": 0.0}
        if kind == "dogfight":
            self.m["x"] = 220
        self.scene = kind

    def _mission_over(self):
        m = self.m
        left = MISSION_SECONDS - (pygame.time.get_ticks() - m["t0"]) / 1000
        if left <= 0 or m["hp"] <= 0:
            perf = min(1.0, m["kills"] / KILL_TARGET[m["kind"]]) * (0.6 + 0.4 * max(0, m["hp"]) / 100)
            self.mission_done(perf, m["hp"])
            return True
        return False

    def _mission_hud(self, objective):
        U = _ui()
        s, m = self.screen, self.m
        left = max(0, MISSION_SECONDS - (pygame.time.get_ticks() - m["t0"]) / 1000)
        box = pygame.Rect(16, 16, 360, 84)
        U.panel(s, box, 210, 12)
        s.blit(U.F(16).render(self.gs.mission_name_cache, True, (255, 215, 90)), (box.x + 12, box.y + 8))
        s.blit(U.F(15).render(f"{objective}: {m['kills']}/{KILL_TARGET[m['kind']]}  ·  {int(left)}s", True, U.TEXT),
               (box.x + 12, box.y + 34))
        hp = max(0, m["hp"])
        scenery.alpha_rect(s, (255, 255, 255, 30), (box.x + 12, box.y + 60, 330, 12), 6)
        col = (90, 200, 110) if hp > 50 else (240, 190, 60) if hp > 25 else (230, 70, 70)
        if hp:
            scenery.grad(s, (box.x + 12, box.y + 60, int(330 * hp / 100), 12), col, col, 6)
        if pygame.time.get_ticks() < m["hurt_until"]:
            o = pygame.Surface((U.W, U.H), pygame.SRCALPHA)
            o.fill((200, 0, 0, 50))
            s.blit(o, (0, 0))

    def _puffs(self):
        s, now = self.screen, pygame.time.get_ticks()
        keep = []
        for x, y, t0 in self.m["puffs"]:
            k = (now - t0) / 600
            if k < 1:
                keep.append((x, y, t0))
                for dx, dy in ((-10, 0), (8, -6), (0, 8), (12, 6)):
                    scenery.alpha_ellipse(s, (230, 230, 230, int(200 * (1 - k))),
                                          (x + dx * (1 + k) - 14, y + dy * (1 + k) - 14, 28 + 20 * k, 28 + 20 * k))
                t = _ui().F(16).render("POOF!", True, (255, 255, 255))
                s.blit(t, t.get_rect(center=(x, y - 30 - k * 20)))
        self.m["puffs"] = keep

    # ================================================================ ground combat (soldier)
    COVER = [(250, 520, 140, 40), (560, 470, 160, 40), (900, 520, 140, 40), (420, 300, 120, 36), (760, 300, 120, 36)]

    def update_combat(self):
        U = _ui()
        if self._mission_over():
            return
        m, now, rng = self.m, pygame.time.get_ticks(), self.m["rng"]
        keys = pygame.key.get_pressed()
        dx = (keys[pygame.K_d] or keys[pygame.K_RIGHT]) - (keys[pygame.K_a] or keys[pygame.K_LEFT])
        dy = (keys[pygame.K_s] or keys[pygame.K_DOWN]) - (keys[pygame.K_w] or keys[pygame.K_UP])
        m["x"] = max(40, min(U.W - 40, m["x"] + dx * 5))
        m["y"] = max(380, min(U.H - 60, m["y"] + dy * 5))
        if pygame.mouse.get_pressed()[0] or keys[pygame.K_SPACE]:
            self.fire()
        if now >= m["next_enemy"] and len(m["enemies"]) < 7:
            m["enemies"].append({"x": rng.randint(80, U.W - 80), "y": rng.randint(110, 200), "hp": 2,
                                 "tx": rng.randint(80, U.W - 80), "ty": rng.randint(130, 330), "next_shot": now + 1500})
            m["next_enemy"] = now + rng.randint(900, 1600)
        for e in m["enemies"]:
            e["x"] += max(-2, min(2, (e["tx"] - e["x"]) * 0.02))
            e["y"] += max(-2, min(2, (e["ty"] - e["y"]) * 0.02))
            if now >= e["next_shot"]:
                ang = math.atan2(m["y"] - 60 - e["y"], m["x"] - e["x"]) + rng.uniform(-0.15, 0.15)
                m["enemy_shots"].append([e["x"], e["y"], math.cos(ang) * 6, math.sin(ang) * 6])
                e["next_shot"] = now + rng.randint(1400, 2400)
        for sh in m["shots"]:
            sh[0] += sh[2]
            sh[1] += sh[3]
        for sh in m["enemy_shots"]:
            sh[0] += sh[2]
            sh[1] += sh[3]
        # hits on enemies
        for sh in list(m["shots"]):
            for e in list(m["enemies"]):
                if math.hypot(sh[0] - e["x"], sh[1] - (e["y"] - 30)) < 30:
                    e["hp"] -= 1
                    if sh in m["shots"]:
                        m["shots"].remove(sh)
                    if e["hp"] <= 0:
                        m["enemies"].remove(e)
                        m["kills"] += 1
                        m["puffs"].append((e["x"], e["y"] - 30, now))
                    break
        # cover blocks enemy fire; otherwise it hurts
        for sh in list(m["enemy_shots"]):
            if any(pygame.Rect(c).collidepoint(sh[0], sh[1]) for c in self.COVER):
                m["enemy_shots"].remove(sh)
            elif math.hypot(sh[0] - m["x"], sh[1] - (m["y"] - 40)) < 28:
                m["enemy_shots"].remove(sh)
                m["hp"] -= 12
                m["hurt_until"] = now + 250
        m["shots"] = [s for s in m["shots"] if -20 < s[0] < U.W + 20 and -20 < s[1] < U.H + 20]
        m["enemy_shots"] = [s for s in m["enemy_shots"] if -20 < s[0] < U.W + 20 and -20 < s[1] < U.H + 20]

    def fire(self, target=None):
        m, now = self.m, pygame.time.get_ticks()
        if now - m["last_shot"] < 180:
            return
        m["last_shot"] = now
        if m["kind"] == "combat":
            tx, ty = target or pygame.mouse.get_pos()
            ang = math.atan2(ty - (m["y"] - 50), tx - m["x"])
            m["shots"].append([m["x"], m["y"] - 50, math.cos(ang) * 14, math.sin(ang) * 14])
        else:
            m["shots"].append([m["x"] + 70, m["y"], 18, 0])

    def draw_combat(self, mouse):
        U = _ui()
        s, m, gs = self.screen, self.m, self.gs
        scenery.grad(s, (0, 0, U.W, U.H), (170, 150, 105), (120, 105, 70))
        rng = random.Random(3)
        for _ in range(60):
            scenery.alpha_ellipse(s, (90, 80, 55, 40), (rng.randint(0, U.W), rng.randint(0, U.H), 80, 30))
        for c in self.COVER:
            r = pygame.Rect(c)
            scenery.alpha_rect(s, (0, 0, 0, 60), r.move(4, 6), 10)
            for i in range(0, r.w, 28):
                scenery.ball(s, (190, 170, 120), (r.x + 14 + i, r.centery), 16, steps=4)
        for e in m["enemies"]:
            draw_character(s, RAIDER, (e["x"], e["y"]), 0.34, ticks=self.ticks)
        for sh in m["enemy_shots"]:
            pygame.draw.circle(s, (230, 70, 40), (sh[0], sh[1]), 5)
        for sh in m["shots"]:
            pygame.draw.line(s, (255, 230, 120), (sh[0], sh[1]), (sh[0] - sh[2], sh[1] - sh[3]), 4)
        self._puffs()
        draw_character(s, gs.character, (m["x"], m["y"]), 0.42, ticks=self.ticks, uniform="soldier",
                       medals=gs.medals, fat=gs.fat_level, muscle=gs.muscle_level, rank=military.insignia(gs))
        mx, my = mouse
        pygame.draw.circle(s, (30, 30, 30), (mx, my), 14, 2)
        pygame.draw.line(s, (30, 30, 30), (mx - 20, my), (mx + 20, my), 2)
        pygame.draw.line(s, (30, 30, 30), (mx, my - 20), (mx, my + 20), 2)
        self._mission_hud("Raiders down")
        U = _ui()
        h = U.F(14, False).render("WASD move (stay near the sandbags) · aim with the mouse · click or hold to fire", True, U.TEXT)
        r = h.get_rect(center=(U.W // 2, U.H - 12))
        scenery.alpha_rect(s, (0, 0, 0, 150), r.inflate(20, 6), 8)
        s.blit(h, r)

    def click_combat(self, pos):
        self.fire(pos)

    def key_combat(self, e):
        pass

    # ================================================================ dogfight (pilot)
    def update_dogfight(self):
        U = _ui()
        if self._mission_over():
            return
        m, now, rng = self.m, pygame.time.get_ticks(), self.m["rng"]
        keys = pygame.key.get_pressed()
        up = keys[pygame.K_w] or keys[pygame.K_UP]
        down = keys[pygame.K_s] or keys[pygame.K_DOWN]
        m["vy"] = (m["vy"] + (-0.9 if up else 0) + (0.9 if down else 0)) * 0.88
        m["y"] = max(100, min(U.H - 80, m["y"] + m["vy"]))
        m["dist"] += 6
        if keys[pygame.K_SPACE] or pygame.mouse.get_pressed()[0]:
            self.fire()
        if now >= m["next_enemy"] and len(m["enemies"]) < 5:
            m["enemies"].append({"x": U.W + 60, "y": rng.randint(130, U.H - 120), "phase": rng.random() * 6,
                                 "hp": 2, "next_shot": now + rng.randint(700, 1500)})
            m["next_enemy"] = now + rng.randint(1000, 1800)
        for e in m["enemies"]:
            e["x"] -= 4
            e["y"] += math.sin(now / 400 + e["phase"]) * 2
            if now >= e["next_shot"] and e["x"] < U.W - 50:
                m["enemy_shots"].append([e["x"] - 50, e["y"], -11, (m["y"] - e["y"]) / 60])
                e["next_shot"] = now + rng.randint(1200, 2000)
        for sh in m["shots"] + m["enemy_shots"]:
            sh[0] += sh[2]
            sh[1] += sh[3]
        for sh in list(m["shots"]):
            for e in list(m["enemies"]):
                if abs(sh[0] - e["x"]) < 50 and abs(sh[1] - e["y"]) < 22:
                    e["hp"] -= 1
                    if sh in m["shots"]:
                        m["shots"].remove(sh)
                    if e["hp"] <= 0:
                        m["enemies"].remove(e)
                        m["kills"] += 1
                        m["puffs"].append((e["x"], e["y"], now))
                    break
        for sh in list(m["enemy_shots"]):
            if abs(sh[0] - m["x"]) < 60 and abs(sh[1] - m["y"]) < 22:
                m["enemy_shots"].remove(sh)
                m["hp"] -= 14
                m["hurt_until"] = now + 250
        for e in list(m["enemies"]):
            if abs(e["x"] - m["x"]) < 70 and abs(e["y"] - m["y"]) < 30:
                m["enemies"].remove(e)
                m["hp"] -= 30
                m["puffs"].append((e["x"], e["y"], now))
                m["hurt_until"] = now + 400
            elif e["x"] < -80:
                m["enemies"].remove(e)
        m["shots"] = [s for s in m["shots"] if s[0] < U.W + 40]
        m["enemy_shots"] = [s for s in m["enemy_shots"] if s[0] > -40]

    def _jet(self, x, y, enemy=False):
        s = self.screen
        body = (150, 160, 172) if not enemy else (170, 60, 60)
        wing = (125, 135, 148) if not enemy else (130, 40, 40)
        d = -1 if enemy else 1
        pts = lambda p: [(x + d * px, y + py) for px, py in p]  # noqa: E731
        pygame.draw.polygon(s, wing, pts([(-20, 0), (20, -38), (36, -38), (20, 0)]))
        pygame.draw.polygon(s, wing, pts([(-20, 0), (20, 38), (36, 38), (20, 0)]))
        pygame.draw.polygon(s, body, pts([(-80, 0), (-50, -12), (60, -9), (86, 0), (60, 9), (-50, 12)]))
        pygame.draw.polygon(s, wing, pts([(-76, -2), (-66, -28), (-54, -28), (-54, -2)]))
        pygame.draw.ellipse(s, (60, 120, 180) if not enemy else (40, 40, 50), (x + d * 34 - 16, y - 7, 32, 14))

    def draw_dogfight(self, mouse):
        U = _ui()
        s, m = self.screen, self.m
        scenery.grad(s, (0, 0, U.W, U.H), (110, 140, 200), (230, 190, 160))
        for i in range(8):
            x = (i * 260 - m["dist"] * 0.4) % (U.W + 300) - 150
            for dx, r in ((0, 34), (30, 44), (65, 30)):
                pygame.draw.circle(s, (245, 240, 245), (x + dx, 110 + (i * 83) % 330), r)
        for i in range(12):
            x = (i * 180 - m["dist"] * 0.9) % (U.W + 360) - 180
            pygame.draw.ellipse(s, (120, 110, 90) if i % 2 else (100, 95, 80), (x, U.H - 70, 360, 150))
        for e in m["enemies"]:
            self._jet(e["x"], e["y"], enemy=True)
        for sh in m["shots"]:
            pygame.draw.line(s, (255, 230, 120), (sh[0], sh[1]), (sh[0] - 16, sh[1]), 4)
        for sh in m["enemy_shots"]:
            pygame.draw.circle(s, (240, 80, 50), (sh[0], sh[1]), 5)
        self._puffs()
        self._jet(m["x"], m["y"] + (math.sin(self.ticks / 20) * 5 if self.ticks < m["hurt_until"] else 0))
        self._mission_hud("Jets downed")
        U = _ui()
        h = U.F(14, False).render("UP / DOWN (W / S) to fly · SPACE or click to fire · don't ram the red jets", True, U.TEXT)
        r = h.get_rect(center=(U.W // 2, U.H - 12))
        scenery.alpha_rect(s, (0, 0, 0, 150), r.inflate(20, 6), 8)
        s.blit(h, r)

    def click_dogfight(self, pos):
        self.fire()

    def key_dogfight(self, e):
        pass


def BUILDING_OUTSIDE(key):
    from .world import BUILDING_BY_KEY
    return BUILDING_BY_KEY[key].outside_spot
