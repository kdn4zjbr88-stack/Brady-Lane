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
KILL_TARGET = {"combat": 14, "dogfight": 10, "carrier": 10, "submarine": 8, "naval": 9, "convoy": 14,
               "rescue": 4, "bombing": 10, "seastrike": 10, "intercept": 12, "landing": 3, "stealth": 100,
               "subhunt": 12, "antiair": 10, "shore": 6, "hvt": 2, "cqb": 15, "halo": 3, "vbss": 15,
               "limpet": 3, "beachraid": 2}
OBJECTIVE = {"combat": "Raiders down", "dogfight": "Jets downed", "carrier": "Jets downed", "submarine": "Ships sunk",
             "naval": "Boats sunk", "convoy": "Raiders stopped", "rescue": "Hostages rescued",
             "bombing": "Targets destroyed", "seastrike": "Ships hit", "intercept": "Points (bomber = 2)",
             "landing": "Traps", "stealth": "Distance %", "subhunt": "Hits on the Black Snake",
             "antiair": "Planes downed", "shore": "Bunkers destroyed", "hvt": "Objectives (capture, extract)",
             "cqb": "Tangos down", "halo": "Jumps on target", "vbss": "Pirates down", "limpet": "Mines placed",
             "beachraid": "Objectives (capture, extract)"}
BRIEF = {
    "combat": "Take out at least 14 Raiders. Stay behind cover.",
    "dogfight": "Take down at least 10 enemy jets. Watch your six.",
    "carrier": "Catapult off the carrier and down 10 Raider jets over the bay.",
    "submarine": "Stay deep, dodge depth charges and torpedo 8 Raider ships and subs.",
    "naval": "Steer with A/D, aim the guns with the mouse and sink 9 Raider gunboats. Their shells are slow: dodge!",
    "convoy": "Keep the supply truck alive: stop the Raiders before they reach it.",
    "rescue": "Reach the 4 hostages, then lead them back to the helicopter.",
    "bombing": "Fly low and drop bombs (SPACE) on 10 ground targets. Dodge the flak.",
    "seastrike": "Bomb 10 Raider ships from the air (SPACE). Dodge the flak.",
    "intercept": "Shoot down the bombers before they reach Genitopia. Bombers are worth 2.",
    "landing": "Land on the pitching carrier deck 3 times. Follow the glide path.",
    "stealth": "Sneak through the minefield. Go slow when the sonar pings, or they'll hear you.",
    "subhunt": "Hunt down the Raider sub 'Black Snake'. Watch for its torpedo spreads.",
    "antiair": "Dive bombers incoming! Down 10 of them. You can shoot their bombs out of the sky too.",
    "shore": "Shell the island fortress: 6 bunkers. They only take damage while their doors are open (orange).",
    "hvt": "Night raid. Night vision on. Slip past or drop the guards, grab the target ALIVE and get him to the helo.",
    "cqb": "Hostage rescue. Clear room by room: shoot the armed Raiders, NEVER the hostages.",
    "halo": "High-altitude jump. Steer through the dark, pop your chute low and land on the drop zone. 3 jumps.",
    "vbss": "Board the hijacked ship. Clear the decks: shoot armed pirates, spare the crew in orange.",
    "limpet": "Combat swimmer. Stay out of the searchlights and fix a limpet mine to each of 3 hulls.",
    "beachraid": "Swim in, cross the beach at night, capture the target and get back to the boat.",
}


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
            self.start_mission(military.mission_kind(gs, dep["i"]))
            return
        # debrief -> next
        if dep["outcome"] == "kia" or gs.game_over:
            self.scene = "over"
            return
        if dep["outcome"] == "wounded" or dep["i"] + 1 >= military.MISSIONS_PER_DEPLOYMENT:
            military.end_deployment(gs)
            self.warp("town", BUILDING_OUTSIDE("navy" if military.in_navy(gs) else "base"))
            self.scene = "world"
            self.after_action()
            return
        dep["i"] += 1
        dep["phase"] = "brief"

    def mission_done(self, perf, hp):
        gs = self.gs
        perf = max(0.0, min(1.0, perf))
        if self.m.get("selection"):                 # SWAT selection course
            from . import civic
            civic.swat_selection_result(gs, perf)
            self.scene = "world"
            self.after_action()
            return
        if self.m.get("shift"):                     # a special forces training shift
            from . import jobs
            err = jobs.work(gs, perf)
            if err:
                self.show_toast(err)
            self.scene = "world"
            self.after_action()
            return
        if self.m.get("practice"):
            gs.adjust(mood=4 + int(perf * 8), energy=-8)
            gs.say(f"Training drill done: {int(perf * 100)}%. " + ("The Admiral nods. High praise." if perf > 0.7
                                                                  else "Keep drilling, sailor."))
            gs.advance()
            self.scene = "world"
            self.after_action()
            return
        dep = self.dep
        gs.mission_scores.append(perf)
        dep["perf"], dep["hp"] = perf, hp
        dep["outcome"] = military.resolve_mission(gs, perf, hp)
        if dep["outcome"] != "kia":
            gs.adjust(energy=-8, hygiene=-20, fullness=-4)    # tiring, but you get rest between missions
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
        uniform = military.uniform_for(gs) or "soldier"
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
                     BRIEF[military.mission_kind(gs, dep["i"])],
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
        if gs.medals:
            for i, ln in enumerate(U.wrap("Your medals: " + military.medal_summary(gs), U.F(15), 500)[:2]):
                s.blit(U.F(15).render(ln, True, U.MUTED), (x, box.bottom - 110 + i * 20))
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
    def start_mission(self, kind, practice=False, shift=False):
        U = _ui()
        self.m = {"kind": kind, "t0": pygame.time.get_ticks(), "hp": 100.0, "kills": 0, "x": U.W / 2,
                  "y": U.H - 120 if kind == "combat" else U.H / 2, "vy": 0.0, "enemies": [], "shots": [],
                  "enemy_shots": [], "puffs": [], "next_enemy": 0, "last_shot": 0, "aim": (U.W / 2, 200),
                  "rng": random.Random(self.gs.rng.random()), "hurt_until": 0, "dist": 0.0, "practice": practice,
                  "shift": shift}
        if practice:
            self.popup = None
            self.gs.mission_name_cache = "Training shift" if shift else "Training drill"
        if kind in ("dogfight", "carrier"):
            self.m["x"] = 220
        if kind == "submarine":
            self.m["x"], self.m["y"] = 260, 480
        if kind in ("naval", "antiair"):
            self.m["y"] = U.H - 90
        init = getattr(self, f"init_{kind}", None)
        if init:
            init()
        self.scene = kind

    def _mission_over(self):
        m = self.m
        left = MISSION_SECONDS - (pygame.time.get_ticks() - m["t0"]) / 1000
        if left <= 0 or m["hp"] <= 0 or m.get("done"):
            perf = min(1.0, m["kills"] / KILL_TARGET[m["kind"]]) * (0.6 + 0.4 * max(0, m["hp"]) / 100)
            perf *= m.get("perf_mult", 1.0)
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
        s.blit(U.F(15).render(f"{OBJECTIVE[m['kind']]}: {m['kills']}/{KILL_TARGET[m['kind']]}  ·  {int(left)}s", True, U.TEXT),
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
        if m["kind"] in ("combat", "convoy", "rescue"):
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
        self._mission_hud("")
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
            bomber = m["kind"] == "intercept" and rng.random() < 0.45
            m["enemies"].append({"x": U.W + 60 + (100 if bomber else 0), "y": rng.randint(150, U.H - 200 if bomber else U.H - 120),
                                 "phase": rng.random() * 6, "hp": 7 if bomber else 2, "bomber": bomber,
                                 "next_shot": now + rng.randint(700, 1500)})
            m["next_enemy"] = now + rng.randint(1000, 1800)
        for e in m["enemies"]:
            e["x"] -= 1.8 if e.get("bomber") else 4
            e["y"] += math.sin(now / 400 + e["phase"]) * (0.4 if e.get("bomber") else 2)
            if now >= e["next_shot"] and e["x"] < U.W - 50:
                m["enemy_shots"].append([e["x"] - 50, e["y"], -11, (m["y"] - e["y"]) / 60])
                e["next_shot"] = now + rng.randint(1200, 2000)
        for sh in m["shots"] + m["enemy_shots"]:
            sh[0] += sh[2]
            sh[1] += sh[3]
        for sh in list(m["shots"]):
            for e in list(m["enemies"]):
                big = e.get("bomber")
                if abs(sh[0] - e["x"]) < (120 if big else 60) and abs(sh[1] - e["y"]) < (30 if big else 22):
                    e["hp"] -= 1
                    if sh in m["shots"]:
                        m["shots"].remove(sh)
                    if e["hp"] <= 0:
                        m["enemies"].remove(e)
                        m["kills"] += 2 if big else 1
                        m["puffs"].append((e["x"], e["y"], now))
                        if big:
                            m["puffs"].append((e["x"] + 40, e["y"] + 10, now + 120))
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
            elif e["x"] < -160:
                m["enemies"].remove(e)
                if e.get("bomber"):                 # it got through to town
                    m["hp"] -= 15
                    m["hurt_until"] = now + 400
                    m["leaked"] = m.get("leaked", 0) + 1
        m["shots"] = [s for s in m["shots"] if s[0] < U.W + 40]
        m["enemy_shots"] = [s for s in m["enemy_shots"] if s[0] > -40]

    def _jet(self, x, y, enemy=False, pitch=0.0, bomber=False):
        if bomber:
            return scenery.bomber_side(self.screen, (x, y), 0.85, self.ticks)
        livery = "enemy" if enemy else ("navy" if military.in_navy(self.gs) else "airforce")
        scenery.jet_side(self.screen, (x, y), 0.66, livery, -1 if enemy else 1, pitch, self.ticks)

    def draw_dogfight(self, mouse, sea=False):
        U = _ui()
        s, m = self.screen, self.m
        scenery.grad(s, (0, 0, U.W, U.H), (110, 140, 200), (230, 190, 160) if not sea else (180, 210, 235))
        for i in range(8):
            x = (i * 260 - m["dist"] * 0.4) % (U.W + 300) - 150
            for dx, r in ((0, 34), (30, 44), (65, 30)):
                pygame.draw.circle(s, (245, 240, 245), (x + dx, 110 + (i * 83) % 330), r)
        if sea:
            scenery.grad(s, (0, U.H - 90, U.W, 90), (60, 130, 190), (25, 70, 130))
            for i in range(30):
                x = (i * 97 - m["dist"] * 1.2) % (U.W + 40) - 20
                scenery.alpha_rect(s, (255, 255, 255, 60), (x, U.H - 80 + (i * 29) % 70, 24, 3), 2)
            cx = 160 - m["dist"] * 0.9                     # the carrier you launched from, falling behind
            if cx > -400:
                scenery.boat_side(s, "warship", (cx, U.H - 70), 1.3)
        else:
            for i in range(12):
                x = (i * 180 - m["dist"] * 0.9) % (U.W + 360) - 180
                pygame.draw.ellipse(s, (120, 110, 90) if i % 2 else (100, 95, 80), (x, U.H - 70, 360, 150))
        for e in m["enemies"]:
            self._jet(e["x"], e["y"], enemy=True, pitch=math.cos(self.ticks / 400 + e["phase"]) * 4,
                      bomber=e.get("bomber", False))
        for sh in m["shots"]:
            pygame.draw.line(s, (255, 230, 120), (sh[0], sh[1]), (sh[0] - 16, sh[1]), 4)
        for sh in m["enemy_shots"]:
            pygame.draw.circle(s, (240, 80, 50), (sh[0], sh[1]), 5)
        self._puffs()
        self._jet(m["x"], m["y"] + (math.sin(self.ticks / 20) * 5 if self.ticks < m["hurt_until"] else 0),
                  pitch=max(-14, min(14, -m["vy"] * 2.2)))
        self._mission_hud("")
        U = _ui()
        tip = ("shoot the big bombers before they reach town" if m["kind"] == "intercept"
               else "don't ram the red jets")
        h = U.F(14, False).render(f"UP / DOWN (W / S) to fly · SPACE or click to fire · {tip}", True, U.TEXT)
        r = h.get_rect(center=(U.W // 2, U.H - 12))
        scenery.alpha_rect(s, (0, 0, 0, 150), r.inflate(20, 6), 8)
        s.blit(h, r)

    def click_dogfight(self, pos):
        self.fire()

    def key_dogfight(self, e):
        pass


    # ================================================================ intercept (pilot): dogfight + bombers
    def update_intercept(self):
        self.update_dogfight()

    def draw_intercept(self, mouse):
        self.draw_dogfight(mouse)

    def click_intercept(self, pos):
        self.fire()

    def key_intercept(self, e):
        pass

    # ================================================================ navy: carrier strike (navy pilot)
    def update_carrier(self):
        self.update_dogfight()

    def draw_carrier(self, mouse):
        self.draw_dogfight(mouse, sea=True)

    def click_carrier(self, pos):
        self.fire()

    def key_carrier(self, e):
        pass

    # ================================================================ navy: submarine
    SURFACE = 200

    def update_submarine(self):
        U = _ui()
        if self._mission_over():
            return
        m, now, rng = self.m, pygame.time.get_ticks(), self.m["rng"]
        keys = pygame.key.get_pressed()
        dx = (keys[pygame.K_d] or keys[pygame.K_RIGHT]) - (keys[pygame.K_a] or keys[pygame.K_LEFT])
        dy = (keys[pygame.K_s] or keys[pygame.K_DOWN]) - (keys[pygame.K_w] or keys[pygame.K_UP])
        m["x"] = max(120, min(U.W - 300, m["x"] + dx * 3.5))
        m["y"] = max(self.SURFACE + 90, min(U.H - 50, m["y"] + dy * 3))
        m["dist"] += 2
        if keys[pygame.K_SPACE] or pygame.mouse.get_pressed()[0]:
            self.torpedo()
        if now >= m["next_enemy"] and len(m["enemies"]) < 4:
            ship = rng.random() < 0.6
            m["enemies"].append({"kind": "ship" if ship else "sub", "x": U.W + 140,
                                 "y": self.SURFACE if ship else rng.randint(self.SURFACE + 120, U.H - 80),
                                 "hp": 2, "v": rng.uniform(1.2, 2.2), "next_shot": now + rng.randint(800, 1800)})
            m["next_enemy"] = now + rng.randint(1500, 2600)
        for e in m["enemies"]:
            e["x"] -= e["v"]
            if now >= e["next_shot"] and 80 < e["x"] < U.W:
                if e["kind"] == "ship":      # depth charge, sinks slowly
                    m["enemy_shots"].append([e["x"], e["y"] + 10, rng.uniform(-0.6, 0.6), 1.6])
                else:                        # enemy torpedo
                    m["enemy_shots"].append([e["x"] - 100, e["y"], -5, (m["y"] - e["y"]) / 160])
                e["next_shot"] = now + rng.randint(1500, 2600)
        for sh in m["shots"] + m["enemy_shots"]:
            sh[0] += sh[2]
            sh[1] += sh[3]
        for sh in list(m["shots"]):
            for e in list(m["enemies"]):
                if abs(sh[0] - e["x"]) < (110 if e["kind"] == "sub" else 90) and abs(sh[1] - e["y"]) < 30:
                    e["hp"] -= 1
                    if sh in m["shots"]:
                        m["shots"].remove(sh)
                    if e["hp"] <= 0:
                        m["enemies"].remove(e)
                        m["kills"] += 1
                        m["puffs"].append((e["x"], e["y"], now))
                    break
        for sh in list(m["enemy_shots"]):
            if abs(sh[0] - m["x"]) < 100 and abs(sh[1] - m["y"]) < 26:
                m["enemy_shots"].remove(sh)
                m["hp"] -= 15
                m["hurt_until"] = now + 300
                m["puffs"].append((sh[0], sh[1], now))
        m["enemies"] = [e for e in m["enemies"] if e["x"] > -200]
        m["shots"] = [s for s in m["shots"] if -40 < s[0] < U.W + 40 and self.SURFACE - 30 < s[1] < U.H + 20]
        m["enemy_shots"] = [s for s in m["enemy_shots"] if -40 < s[0] < U.W + 40 and s[1] < U.H + 20]

    def torpedo(self, target=None):
        m, now = self.m, pygame.time.get_ticks()
        if now - m["last_shot"] < 550:
            return
        m["last_shot"] = now
        tx, ty = target or pygame.mouse.get_pos()
        ang = math.atan2(ty - m["y"], tx - (m["x"] + 110))
        if math.cos(ang) < 0.2:                # torpedo tubes face forward
            ang = math.copysign(math.acos(0.2), ang)
        m["shots"].append([m["x"] + 110, m["y"], math.cos(ang) * 8, math.sin(ang) * 8])

    def draw_submarine(self, mouse):
        U = _ui()
        s, m = self.screen, self.m
        scenery.grad(s, (0, 0, U.W, self.SURFACE), (120, 170, 220), (200, 215, 225))
        scenery.grad(s, (0, self.SURFACE, U.W, U.H - self.SURFACE), (40, 110, 160), (8, 30, 60))
        for i in range(50):                     # drifting bubbles and specks
            x = (i * 131 - m["dist"] * (0.5 + (i % 3) * 0.3)) % (U.W + 40) - 20
            y = self.SURFACE + 20 + (i * 71) % (U.H - self.SURFACE - 30)
            scenery.alpha_ellipse(s, (255, 255, 255, 35), (x, y, 6, 6))
        for i in range(8):
            x = (i * 220 - m["dist"] * 0.8) % (U.W + 240) - 120
            pygame.draw.ellipse(s, (30, 50, 50), (x, U.H - 30, 240, 80))
        scenery.alpha_rect(s, (255, 255, 255, 80), (0, self.SURFACE - 2, U.W, 4))
        for e in m["enemies"]:
            if e["kind"] == "ship":
                scenery.boat_side(s, "warship", (e["x"], e["y"] + 10), 0.55, enemy=True, facing=-1)
            else:
                scenery.boat_side(s, "sub", (e["x"], e["y"]), 0.8, enemy=True, facing=-1)
        for sh in m["enemy_shots"]:
            if sh[2] == 0 or abs(sh[3]) > 1:     # depth charge barrel
                pygame.draw.rect(s, (60, 60, 64), (sh[0] - 8, sh[1] - 10, 16, 20), border_radius=4)
            else:
                pygame.draw.ellipse(s, (180, 60, 50), (sh[0] - 14, sh[1] - 4, 28, 8))
        for sh in m["shots"]:
            pygame.draw.ellipse(s, (230, 230, 220), (sh[0] - 14, sh[1] - 4, 28, 8))
            scenery.alpha_ellipse(s, (255, 255, 255, 70), (sh[0] - sh[2] * 4 - 8, sh[1] - sh[3] * 4 - 4, 10, 10))
        self._puffs()
        jig = math.sin(self.ticks / 25) * 4 if self.ticks < m["hurt_until"] else 0
        scenery.boat_side(s, "sub", (m["x"] + jig, m["y"]), 1.0)
        mx, my = mouse
        pygame.draw.circle(s, (230, 240, 255), (mx, my), 14, 2)
        self._mission_hud("")
        h = U.F(14, False).render("WASD to steer the sub · aim with the mouse · click or SPACE fires torpedoes · "
                                  "dodge the depth charges", True, U.TEXT)
        r = h.get_rect(center=(U.W // 2, U.H - 12))
        scenery.alpha_rect(s, (0, 0, 0, 150), r.inflate(20, 6), 8)
        s.blit(h, r)

    def click_submarine(self, pos):
        self.torpedo(pos)

    def key_submarine(self, e):
        pass

    # ================================================================ navy: warship gun battle
    HORIZON = 230

    def update_naval(self):
        U = _ui()
        if self._mission_over():
            return
        m, now, rng = self.m, pygame.time.get_ticks(), self.m["rng"]
        keys = pygame.key.get_pressed()
        dx = (keys[pygame.K_d] or keys[pygame.K_RIGHT]) - (keys[pygame.K_a] or keys[pygame.K_LEFT])
        m["x"] = max(220, min(U.W - 220, m["x"] + dx * 6))
        m["dist"] += 1
        if keys[pygame.K_SPACE] or pygame.mouse.get_pressed()[0]:
            self.shell()
        if now >= m["next_enemy"] and len(m["enemies"]) < 4:
            side = rng.choice((-1, 1))
            m["enemies"].append({"x": -120 if side > 0 else U.W + 120, "y": rng.randint(self.HORIZON + 30, 470),
                                 "v": side * rng.uniform(1.0, 2.4), "hp": 2, "next_shot": now + rng.randint(1800, 3000)})
            m["next_enemy"] = now + rng.randint(1300, 2200)
        for e in m["enemies"]:
            e["x"] += e["v"]
            if now >= e["next_shot"] and 0 < e["x"] < U.W:
                ang = math.atan2(m["y"] - 60 - e["y"], m["x"] - e["x"]) + rng.uniform(-0.12, 0.12)
                m["enemy_shots"].append([e["x"], e["y"] - 20, math.cos(ang) * 3.6, math.sin(ang) * 3.6])
                e["next_shot"] = now + rng.randint(2600, 3800)
        for sh in m["shots"] + m["enemy_shots"]:
            sh[0] += sh[2]
            sh[1] += sh[3]
        for sh in list(m["shots"]):
            for e in list(m["enemies"]):
                k = self._depth(e["y"])
                if abs(sh[0] - e["x"]) < 100 * k and abs(sh[1] - (e["y"] - 18 * k)) < 42 * k:
                    e["hp"] -= 1
                    if sh in m["shots"]:
                        m["shots"].remove(sh)
                    if e["hp"] <= 0:
                        m["enemies"].remove(e)
                        m["kills"] += 1
                        m["puffs"].append((e["x"], e["y"] - 20, now))
                    break
        for sh in list(m["enemy_shots"]):
            if abs(sh[0] - m["x"]) < 130 and abs(sh[1] - (m["y"] - 50)) < 45:
                m["enemy_shots"].remove(sh)
                m["hp"] -= 7
                m["hurt_until"] = now + 250
                m["puffs"].append((sh[0], sh[1], now))
        m["enemies"] = [e for e in m["enemies"] if -200 < e["x"] < U.W + 200]
        m["shots"] = [s for s in m["shots"] if -20 < s[0] < U.W + 20 and self.HORIZON - 40 < s[1] < U.H]
        m["enemy_shots"] = [s for s in m["enemy_shots"] if -20 < s[0] < U.W + 20 and s[1] < U.H + 20]

    def _depth(self, y):
        """Boats further away (higher up) are drawn smaller."""
        return 0.45 + 0.6 * (y - self.HORIZON) / 300

    def shell(self, target=None):
        m, now = self.m, pygame.time.get_ticks()
        if now - m["last_shot"] < 260:
            return
        m["last_shot"] = now
        tx, ty = target or pygame.mouse.get_pos()
        gx, gy = m["x"] + 60, m["y"] - 120
        ang = math.atan2(ty - gy, tx - gx)
        m["shots"].append([gx, gy, math.cos(ang) * 18, math.sin(ang) * 18])

    def draw_naval(self, mouse):
        U = _ui()
        s, m = self.screen, self.m
        scenery.grad(s, (0, 0, U.W, self.HORIZON), (110, 150, 205), (225, 205, 180))
        scenery.grad(s, (0, self.HORIZON, U.W, U.H - self.HORIZON), (70, 140, 190), (20, 60, 110))
        for i in range(60):
            y = self.HORIZON + 6 + (i * 37) % (U.H - self.HORIZON)
            x = (i * 151 + m["dist"] * (0.3 + y / 900)) % (U.W + 40) - 20
            scenery.alpha_rect(s, (255, 255, 255, 50), (x, y, 14 + y / 30, 3), 2)
        for e in sorted(m["enemies"], key=lambda e: e["y"]):
            scenery.boat_side(s, "gunboat", (e["x"], e["y"]), self._depth(e["y"]) * 1.4, enemy=True,
                              facing=1 if e["v"] > 0 else -1)
        for sh in m["enemy_shots"]:
            pygame.draw.circle(s, (240, 90, 50), (sh[0], sh[1]), 6)
        for sh in m["shots"]:
            pygame.draw.circle(s, (255, 230, 120), (sh[0], sh[1]), 5)
        self._puffs()
        jig = math.sin(self.ticks / 25) * 4 if self.ticks < m["hurt_until"] else 0
        scenery.boat_side(s, "warship", (m["x"] + jig, m["y"]), 0.95)
        mx, my = mouse
        pygame.draw.circle(s, (255, 255, 255), (mx, my), 14, 2)
        pygame.draw.line(s, (255, 255, 255), (mx - 20, my), (mx + 20, my), 2)
        self._mission_hud("")
        h = U.F(14, False).render("A / D to steer · aim the deck guns with the mouse · click or hold to fire",
                                  True, U.TEXT)
        r = h.get_rect(center=(U.W // 2, U.H - 12))
        scenery.alpha_rect(s, (0, 0, 0, 150), r.inflate(20, 6), 8)
        s.blit(h, r)

    def click_naval(self, pos):
        self.shell(pos)

    def key_naval(self, e):
        pass

    # ================================================================ Port Genitopia pop-ups
    def navy_popup(self, key, spot):
        U = _ui()
        gs = self.gs
        works = lambda: [o for o in self.job_options("navy") if o.label.startswith("Work")]  # noqa: E731
        if key == "navy_recruit":
            opts = self.job_options("navy")
            if military.in_navy(gs):
                orders = gs.deploy_orders_day > 0
                opts.insert(0, U.Option("REPORT FOR DEPLOYMENT" if orders else "Volunteer for deployment",
                                        f"3 missions · ${military.DEPLOY_PAY[gs.job]} + medals" if not orders
                                        else "Your ship sails now", self.start_deployment))
            info = []
            if military.in_navy(gs):
                br = military.branch(gs)
                nxt = military.next_rank(gs)
                info.append(f"Rank: {military.rank_title(gs)} ({gs.service.get(br, 0)} service pts"
                            + (f", {nxt[1]} for {nxt[0]})" if nxt else ", top rank!)"))
            else:
                info.append("Enlist as a sailor, or with any college degree become an officer: navy pilot, "
                            "submarine captain or warship captain.")
            if gs.medals:
                info.append("Medals: " + military.medal_summary(gs))
            return U.Popup("Navy recruiting office", opts + self.chat_option(spot), text="  ·  ".join(info))
        if key == "helm":
            opts = works() if gs.job in ("ship_captain", "sailor") else []
            opts.append(U.Option("Gunnery drill", "Practice the warship battle", lambda: self.start_mission("naval", True)))
            return U.Popup("Ship's helm", opts + self.chat_option(spot))
        if key == "periscope":
            opts = works() if gs.job == "sub_captain" else []
            opts.append(U.Option("Torpedo drill", "Practice the submarine battle",
                                 lambda: self.start_mission("submarine", True)))
            return U.Popup("Submarine periscope", opts)
        opts = works() if gs.job == "navy_pilot" else []
        opts.append(U.Option("Carrier strike drill", "Practice the carrier dogfight",
                             lambda: self.start_mission("carrier", True)))
        if gs.job != "navy_pilot":
            opts.append(U.Option("Flight simulator", "Free practice", lambda: self.start_shift("flight")))
        return U.Popup("Carrier jet", opts)


def BUILDING_OUTSIDE(key):
    from .world import BUILDING_BY_KEY
    return BUILDING_BY_KEY[key].outside_spot
