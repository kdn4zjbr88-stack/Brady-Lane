"""Actually driving around Genitopia (your own car, the police cruiser, the fire engine), drunk-driving stops,
and police/fire patrol shifts that send you to real calls around town. Mixed into ui.App.
"""
from __future__ import annotations

import math

import pygame

from . import civic, jobs, scenery, transport
from .world import BUILDING_BY_KEY, ROADS, SIDEWALKS, TOWN_SIZE

VEHICLE_NAMES = {"cruiser": "squad car", "engine": "fire engine"}


def _ui():
    from . import ui
    return ui


class DriveMixin:
    # ================================================================ getting in and out
    def car_spot(self):
        return self.gs.car_pos or transport.HOME_PARKING

    def toggle_car(self):
        gs = self.gs
        if getattr(self, "drive", None):
            if self.drive.get("patrol"):
                return self.show_toast("You're on shift. Finish your calls first.")
            return self.park()
        if self.room != "town":
            return self.show_toast("Your car is parked outside.")
        if not gs.car:
            return self.show_toast("You don't own a car. Stiff Ride Motors is by the waterfront (or take the bus).")
        x, y = self.car_spot()
        if math.hypot(self.me.x - x, self.me.y - y) > 110:
            return self.show_toast("Walk over to your car first (it's the blinking dot on the minimap).")
        err = transport.start_drive(gs)
        if err:
            return self.show_toast(err)
        self.me.x, self.me.y = x, y
        self.start_driving(gs.car)
        if gs.rng.random() < transport.dui_chance(gs):          # a cop is waiting down the road
            self.drive["dui_at"] = pygame.time.get_ticks() + gs.rng.randint(3000, 9000)

    def start_driving(self, vehicle, patrol=False):
        self.popup = None
        angle = getattr(self, "last_heading", 0.0)
        self.drive = {"vehicle": vehicle, "angle": angle, "speed": 0.0, "patrol": patrol, "bump_until": 0,
                      "dui_at": 0}

    def park(self):
        gs = self.gs
        d = self.drive
        if d["vehicle"] == gs.car:
            gs.car_pos = (int(self.me.x), int(self.me.y))
        self.last_heading = d["angle"]
        self.drive = None
        self.me.x += math.cos(d["angle"] + math.pi / 2) * 50          # step out beside the car
        self.me.y += math.sin(d["angle"] + math.pi / 2) * 50
        self._unstick()
        self.warp_followers()

    def _unstick(self):
        """Make sure you're not standing inside a wall after getting out."""
        solids = self.solids()
        for r in range(0, 200, 20):
            for a in range(0, 360, 45):
                x = self.me.x + math.cos(math.radians(a)) * r
                y = self.me.y + math.sin(math.radians(a)) * r
                if pygame.Rect(x - 16, y - 10, 32, 20).collidelist(solids) == -1:
                    self.me.x, self.me.y = x, y
                    return

    def warp_followers(self):
        for i in range(len(self.gs.kids)):
            w = self.kid_walker(i)
            w.x, w.y = self.me.x - 40 - i * 34, self.me.y + 4
        for i, w in enumerate(self.pw):
            w.x, w.y = self.me.x + 40 + i * 34, self.me.y + 8

    # ================================================================ physics
    def update_drive(self, dt):
        gs, d = self.gs, self.drive
        now = pygame.time.get_ticks()
        if d.get("dui_at") and now >= d["dui_at"]:
            return self.pulled_over()
        k = pygame.key.get_pressed()
        throttle = (k[pygame.K_w] or k[pygame.K_UP]) - (k[pygame.K_s] or k[pygame.K_DOWN])
        steer = (k[pygame.K_d] or k[pygame.K_RIGHT]) - (k[pygame.K_a] or k[pygame.K_LEFT])
        if self.phone_open:
            throttle = steer = 0
        if gs.drunk >= transport.DUI_LEVEL:                 # drunk steering wanders
            steer += math.sin(now / 500) * min(1.0, (gs.drunk - 30) / 60)
        x, y = self.me.x, self.me.y
        on_road = any(r.collidepoint(x, y) for r in ROADS) or any(r.collidepoint(x, y) for r in SIDEWALKS)
        vmax = (480 if d["vehicle"] == "engine" else 560) if on_road else 220
        if throttle > 0:
            d["speed"] += 420 * dt
        elif throttle < 0:
            d["speed"] -= 650 * dt
        else:
            d["speed"] *= max(0.0, 1 - 1.8 * dt)
        if d["speed"] > vmax:
            d["speed"] = max(vmax, d["speed"] - 700 * dt)
        d["speed"] = max(-180.0, d["speed"])
        grip = min(1.0, abs(d["speed"]) / 140)
        d["angle"] += steer * 2.7 * grip * (1 if d["speed"] >= 0 else -1) * dt
        nx = x + math.cos(d["angle"]) * d["speed"] * dt
        ny = y + math.sin(d["angle"]) * d["speed"] * dt
        solids = self.solids()
        w, h = TOWN_SIZE

        def free(px, py):
            return 30 < px < w - 30 and 30 < py < h - 20 and pygame.Rect(px - 22, py - 18, 44, 36).collidelist(solids) == -1
        if free(nx, ny):
            self.me.x, self.me.y = nx, ny
        else:
            hit = abs(d["speed"])
            if free(nx, y):
                self.me.x = nx
            elif free(x, ny):
                self.me.y = ny
            d["speed"] *= -0.25
            if hit > 330 and now > d["bump_until"] and not d["patrol"]:
                d["bump_until"] = now + 3000
                if gs.rng.random() < 0.5:
                    transport.fender_bender(gs)
        self.me.moving = abs(d["speed"]) > 5
        for i in range(len(gs.kids)):                       # passengers ride along
            wk = self.kid_walker(i)
            wk.x, wk.y = self.me.x, self.me.y
        for wp in self.pw:
            wp.x, wp.y = self.me.x, self.me.y
        if d["patrol"]:
            self.update_patrol(dt)

    def pulled_over(self):
        gs = self.gs
        self.drive = None
        transport.dui_arrest(gs)
        self.warp("police")
        self.show_toast("Arrested for drunk driving. You spent the night in a cell.")
        self.after_action()

    # ================================================================ drawing
    def draw_vehicle(self, drawables, ox, oy):
        s, d = self.screen, self.drive
        x, y = self.me.x, self.me.y
        deg = -math.degrees(d["angle"])
        drawables.append((y + 20, lambda: scenery.car_top(s, d["vehicle"], (x - ox, y - oy), deg)))
        if d["patrol"]:                                    # lights and sirens
            on = (pygame.time.get_ticks() // 180) % 2
            for side, col in ((-1, (255, 60, 60)), (1, (70, 120, 255))):
                if on == (side > 0):
                    px = x - ox + math.cos(d["angle"] + side * math.pi / 2) * 10
                    py = y - oy + math.sin(d["angle"] + side * math.pi / 2) * 10
                    drawables.append((y + 21, lambda px=px, py=py, col=col: pygame.draw.circle(s, col, (px, py), 9)))

    def draw_drive_overlay(self):
        U = _ui()
        s = self.screen
        d = getattr(self, "drive", None)
        if not d:
            return
        mph = int(abs(d["speed"]) / 8)
        box = pygame.Rect(680, U.H - 96, 190, 58)
        U.panel(s, box, 200, 12)
        t = U.F(26).render(f"{mph} mph", True, (255, 230, 120))
        s.blit(t, t.get_rect(center=(box.centerx, box.y + 22)))
        what = VEHICLE_NAMES.get(d["vehicle"], transport.CARS[d["vehicle"]].name if d["vehicle"] in transport.CARS
                                 else "car")
        hint = "W/S gas & brake · A/D steer" + ("" if d["patrol"] else " · C to park")
        s.blit(U.F(11, False).render(f"{what} · {hint}", True, U.TEXT), (box.x + 8, box.y + 40))
        if d["patrol"]:
            self.draw_patrol_hud()

    # ================================================================ patrol shifts (police & fire)
    def start_patrol(self, dept):
        gs = self.gs
        station = BUILDING_BY_KEY["police" if dept == "police" else "fire"]
        self.warp("town", station.outside_spot)
        self.patrol = {"dept": dept, "i": 0, "good": 0, "call": None, "log": []}
        self.start_driving("cruiser" if dept == "police" else "engine", patrol=True)
        gs.say("You climb into the " + ("squad car. Radio crackles: \"Unit 12, you're on.\"" if dept == "police"
                                        else "fire engine. The tones drop. \"Engine 1, respond.\""))
        self.next_call()

    def next_call(self):
        gs, p = self.gs, self.patrol
        if p["i"] >= civic.PATROL_CALLS:
            return self.finish_patrol()
        rng = gs.rng
        calls = civic.POLICE_CALLS if p["dept"] == "police" else civic.FIRE_CALLS
        name, places, how, result = rng.choice(calls)
        key = rng.choice([k for k in places if k in BUILDING_BY_KEY])
        b = BUILDING_BY_KEY[key]
        pos = b.outside_spot
        dist = math.hypot(pos[0] - self.me.x, pos[1] - self.me.y)
        call = {"name": name, "key": key, "place": b.name, "pos": pos, "result": result, "rect": b.rect,
                "deadline": pygame.time.get_ticks() + int((dist / 300 + 25) * 1000), "fire": 100.0,
                "spray": how == "spray"}
        if not call["spray"]:
            order = list(range(len(how)))
            rng.shuffle(order)
            call["options"] = [how[i] for i in order]
            call["correct"] = order.index(0)
        p["call"] = call
        gs.say(f"DISPATCH: {name} at {b.name}! ({p['i'] + 1}/{civic.PATROL_CALLS})")

    def update_patrol(self, dt):
        p = self.patrol
        c = p and p["call"]
        if not c:
            return
        now = pygame.time.get_ticks()
        if now > c["deadline"]:
            self.popup = None
            return self.resolve_call(False, "Too slow. Another unit got there first.")
        d = math.hypot(self.me.x - c["pos"][0], self.me.y - c["pos"][1])
        if c["spray"]:
            k = pygame.key.get_pressed()
            if d < 300 and (k[pygame.K_SPACE] or pygame.mouse.get_pressed()[0]):
                c["fire"] -= 28 * dt
                c["spraying"] = True
                if c["fire"] <= 0:
                    self.resolve_call(True, c["result"])
            else:
                c["spraying"] = False
        elif d < 170 and abs(self.drive["speed"]) < 80 and not self.popup:
            U = _ui()
            self.popup = U.Popup(f"{c['name']} at {c['place']}",
                                 [U.Option(o, "", (lambda i=i: self.answer_call(i))) for i, o in enumerate(c["options"])],
                                 text="What do you do?")

    def answer_call(self, i):
        c = self.patrol["call"]
        self.popup = None
        if i == c["correct"]:
            self.resolve_call(True, c["result"])
        else:
            self.resolve_call(False, f"\"{c['options'][i]}\"... That did NOT go well. Your sergeant hears about it.")

    def resolve_call(self, ok, text):
        gs, p = self.gs, self.patrol
        p["good"] += 1 if ok else 0
        p["log"].append(ok)
        gs.say(("HANDLED: " if ok else "BOTCHED: ") + text)
        self.show_toast(("Call handled!" if ok else "Call botched.") + f" ({p['good']}/{p['i'] + 1} good)",
                        (100, 205, 140) if ok else (232, 86, 86))
        p["i"] += 1
        p["call"] = None
        self.next_call()

    def finish_patrol(self):
        gs, p = self.gs, self.patrol
        perf = p["good"] / civic.PATROL_CALLS
        self.patrol = None
        self.drive = None
        self._unstick()
        self.warp_followers()
        self.popup = None
        gs.say(f"End of shift: {p['good']} of {civic.PATROL_CALLS} calls handled well. You park the "
               + ("cruiser" if p["dept"] == "police" else "engine") + " back at the station.")
        err = jobs.work(gs, perf)
        if err:
            self.show_toast(err)
        self.after_action()

    def draw_patrol_world(self, drawables, ox, oy):
        """Flames on burning buildings, a pulsing marker at the call, the water stream."""
        s = self.screen
        p = getattr(self, "patrol", None)
        c = p and p["call"]
        if not c:
            return
        now = pygame.time.get_ticks()
        x, y = c["pos"]
        if c["spray"] and c["fire"] > 0:
            depth = pygame.Rect(c["rect"]).bottom + 5          # drawn in front of the building
            r = pygame.Rect(c["rect"]).move(-ox, -oy)
            k = c["fire"] / 100
            for i in range(7):
                fx = r.x + 30 + i * (r.w - 60) / 6
                fy = r.y + r.h * 0.35 + math.sin(now / 120 + i) * 6
                for j, col in enumerate(((255, 110, 40), (255, 180, 60), (255, 240, 170))):
                    rad = (44 - j * 12) * k
                    drawables.append((depth, lambda fx=fx, fy=fy, rad=rad, col=col: pygame.draw.ellipse(
                        s, col, (fx - rad * 0.6, fy - rad * 1.6, rad * 1.2, rad * 1.8))))
            if c.get("spraying"):
                sx, sy = self.me.x - ox, self.me.y - oy
                tx, ty = r.centerx, r.y + r.h * 0.35
                for i in range(16):
                    t = i / 15
                    drawables.append((depth + 1, lambda t=t: scenery.alpha_ellipse(
                        s, (170, 220, 255, 170), (sx + (tx - sx) * t - 8, sy + (ty - sy) * t - math.sin(t * math.pi) * 60 - 8,
                                                 16, 16))))
        rad = 40 + 12 * math.sin(now / 200)
        drawables.append((y - 60, lambda: pygame.draw.circle(s, (255, 220, 80), (x - ox, y - oy), rad, 4)))

    def draw_patrol_hud(self):
        U = _ui()
        s = self.screen
        p = self.patrol
        c = p and p["call"]
        if not c:
            return
        left = max(0, (c["deadline"] - pygame.time.get_ticks()) / 1000)
        box = pygame.Rect(U.W // 2 - 260, 74, 520, 58)
        U.panel(s, box, 215, 12)
        t1 = U.F(18).render(f"CALL {p['i'] + 1}/{civic.PATROL_CALLS}: {c['name']} at {c['place']}", True, (255, 220, 90))
        s.blit(t1, t1.get_rect(center=(box.centerx, box.y + 18)))
        how = ("Get close and HOLD SPACE / mouse to spray" if c["spray"] else "Pull up out front and stop")
        t2 = U.F(13, False).render(f"{int(left)}s · {how} · {p['good']} handled well", True, U.TEXT)
        s.blit(t2, t2.get_rect(center=(box.centerx, box.y + 42)))
        # an arrow at the edge of the screen pointing to the call
        ox, oy = self.camera()
        tx, ty = c["pos"][0] - ox, c["pos"][1] - oy
        if not (0 < tx < U.W and 0 < ty < U.H):
            cx, cy = U.W / 2, U.H / 2
            a = math.atan2(ty - cy, tx - cx)
            ex, ey = cx + math.cos(a) * 300, cy + math.sin(a) * 220
            pts = [(ex + math.cos(a) * 26, ey + math.sin(a) * 26),
                   (ex + math.cos(a + 2.5) * 18, ey + math.sin(a + 2.5) * 18),
                   (ex + math.cos(a - 2.5) * 18, ey + math.sin(a - 2.5) * 18)]
            pygame.draw.polygon(s, (255, 220, 80), pts)
