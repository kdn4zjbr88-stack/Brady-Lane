"""Getting around (bus stops, driving your car), the grocery store, the car dealership, home cooking and the
fishing mini-game on Bayside Pier. Mixed into ui.App.
"""
from __future__ import annotations

import math
import random

import pygame

from . import actions, body, food, scenery, townsfolk, transport
from .art import draw_character, shade
from .world import BAIT_SHACK, BUILDINGS, BUS_STOPS, PIER, ROOMS

RIDE_MS = 1700
FISHING_SECONDS = 60
PER_PAGE = 7


def _ui():
    from . import ui
    return ui


class LifeMixin:
    # ================================================================ hotspots in town
    def life_spots(self):
        U = _ui()
        H = U.Hotspot
        spots = [H(f"bus:{i}", pygame.Rect(x - 50, y - 45, 100, 80), f"Bus stop: {name}")
                 for i, (x, y, name) in enumerate(BUS_STOPS)]
        spots.append(H("pier", pygame.Rect(PIER.x - 20, PIER.bottom - 120, PIER.w + 40, 120), "End of the pier"))
        spots.append(H("bait", pygame.Rect(BAIT_SHACK.x - 20, BAIT_SHACK.bottom, BAIT_SHACK.w + 40, 70),
                       "Bait & Tackle"))
        from . import upgrades
        if "pool" in self.gs.upgrades:
            spots.append(H("pool", pygame.Rect(upgrades.POOL).inflate(60, 60), "Backyard pool"))
        if "patio" in self.gs.upgrades:
            spots.append(H("swing", pygame.Rect(upgrades.SWING).inflate(70, 70), "Porch swing"))
        return spots

    # ================================================================ paged pop-ups
    def paged(self, title, options, page=0, text=""):
        """Show a long list a page at a time, with a 'More' button."""
        U = _ui()
        pages = max(1, math.ceil(len(options) / PER_PAGE))
        page %= pages
        opts = options[page * PER_PAGE:(page + 1) * PER_PAGE]
        if pages > 1:
            opts = opts + [U.Option(f"More... (page {page + 1}/{pages})", "See the rest",
                                    lambda: self.paged(title, options, page + 1, text))]
        self.popup = U.Popup(title, opts, anchor=pygame.Rect(self.me.x - 60, self.me.y - 60, 120, 120), text=text)

    # ================================================================ bus and car
    def bus_popup(self, i):
        U = _ui()
        gs = self.gs
        opts = [U.Option(f"Ride to {name}", f"${transport.BUS_FARE} fare",
                         (lambda j=j: self.take_bus(j)) if gs.money >= transport.BUS_FARE else None)
                for j, (_, _, name) in enumerate(BUS_STOPS) if j != i]
        return U.Popup(f"Bus stop: {BUS_STOPS[i][2]}", opts, text="Genitopia Transit runs all day and all night.")

    def take_bus(self, j):
        err = transport.ride_bus(self.gs, j)
        if err:
            return self.show_toast(err)
        x, y, name = BUS_STOPS[j]
        self.start_ride("bus", (x, y + 20), name)

    def drive_menu(self):
        U = _ui()
        gs = self.gs
        if self.room != "town":
            return self.show_toast("Head outside to your car first.")
        err = transport.can_drive(gs)
        if err:
            return self.show_toast(err)
        car = transport.CARS[gs.car]
        dests = [b for b in BUILDINGS if b.key != "apartments" or (gs.date and gs.date_place == "apartments")]
        dests.sort(key=lambda b: (b.key != "home", b.name))
        opts = [U.Option(b.name, f"${transport.GAS} gas", lambda b=b: self.drive_to(b)) for b in dests]
        self.paged(f"Drive your {car.name}", opts, text="Where to? (Walk away to cancel.)")

    def drive_to(self, b):
        err = transport.drive(self.gs, b.name)
        if err:
            return self.show_toast(err)
        self.start_ride("car", b.outside_spot, b.name)

    def start_ride(self, kind, pos, label):
        self.popup = None
        self.ride = {"kind": kind, "car": self.gs.car if kind == "car" else "bus", "t0": pygame.time.get_ticks(),
                     "pos": pos, "label": label}
        self.scene = "ride"

    def finish_ride(self):
        self.warp("town", self.ride["pos"])
        self.scene = "world"
        self.after_action()

    def update_ride(self):
        if pygame.time.get_ticks() - self.ride["t0"] >= RIDE_MS:
            self.finish_ride()

    def draw_ride(self, mouse):
        U = _ui()
        s, gs, r = self.screen, self.gs, self.ride
        t = (pygame.time.get_ticks() - r["t0"]) / 1000
        night = gs.slot >= 2
        scenery.grad(s, (0, 0, U.W, U.H), (40, 45, 90) if night else (130, 185, 235),
                     (90, 70, 110) if night else (230, 225, 210))
        rng = random.Random(9)
        for layer, speed, base in ((0, 120, (110, 100, 130) if night else (170, 175, 190)),
                                   (1, 380, (80, 70, 95) if night else (150, 120, 110))):
            off = (t * speed) % 2400
            x = -off
            i = 0
            while x < U.W + 200:
                w_ = 120 + (i * 37 + layer * 50) % 90
                h_ = 160 + (i * 61 + layer * 30) % 180 - layer * 60
                col = shade(base, 0.9 + ((i * 13) % 5) * 0.04)
                scenery.grad(s, (x, 470 - h_, w_, h_), shade(col, 1.08), shade(col, 0.85), 6)
                for wy in range(int(470 - h_ + 20), 450, 40):
                    for wx in range(int(x + 14), int(x + w_ - 20), 34):
                        lit = night and rng.random() < 0.5
                        pygame.draw.rect(s, (250, 215, 130) if lit else shade(col, 1.2), (wx, wy, 16, 20),
                                         border_radius=2)
                x += w_ + 30
                i += 1
        pygame.draw.rect(s, (70, 72, 78), (0, 470, U.W, 250))
        pygame.draw.rect(s, (190, 186, 178), (0, 460, U.W, 16))
        for i in range(-1, U.W // 120 + 2):
            x = i * 120 - (t * 900) % 120
            pygame.draw.rect(s, (230, 205, 100), (x, 600, 60, 8), border_radius=3)
        bob = math.sin(t * 18) * 2
        scenery.car_side(s, r["car"], (U.W // 2, 590 + bob), 1.2 if r["car"] != "bus" else 1.0, wheel_spin=t * 20)
        verb = "Next stop" if r["kind"] == "bus" else "Driving to"
        tt = U.F(30).render(f"{verb}: {r['label']}", True, (255, 255, 255))
        box = tt.get_rect(center=(U.W // 2, 90))
        U.panel(s, box.inflate(40, 24), 200, 14)
        s.blit(tt, box)
        h = U.F(14, False).render("Click or press any key to skip", True, U.TEXT)
        s.blit(h, h.get_rect(center=(U.W // 2, U.H - 24)))

    def click_ride(self, pos):
        self.finish_ride()

    def key_ride(self, e):
        self.finish_ride()

    # ================================================================ shops
    def grocery_popup(self, spot):
        U = _ui()
        gs = self.gs
        opts = []
        for g in food.GROCERIES.values():
            have = gs.pantry.get(g.key, 0)
            opts.append(U.Option(g.name, f"${g.price} · {g.blurb}" + (f" · have {have}" if have else ""),
                                 self.do(food.buy, g.key)))
        if gs.baby:
            from . import baby
            opts += [U.Option(f"Diapers x{baby.DIAPERS_PACK}", f"${baby.DIAPERS_PRICE} · you have {gs.diapers}",
                              self.do(baby.buy_diapers)),
                     U.Option(f"Baby food x{baby.BABY_FOOD_PACK}", f"${baby.BABY_FOOD_PRICE} · for toddlers · have "
                              f"{gs.baby_food}", self.do(baby.buy_baby_food))]
        return U.Popup("Meat & Two Veg market", opts + self.job_options("grocery") + self.chat_option(spot),
                       text="Cheaper than eating out: cook it at home at your fridge or kitchen.")

    def fishmonger_popup(self):
        U = _ui()
        gs = self.gs
        if not gs.fish:
            return U.Popup("Fish counter", [U.Option("Sell your catch", "Your cooler is empty. Go fishing!", None)])
        total = sum(food.FISH[f[0]].price + int(f[1]) for f in gs.fish)
        return U.Popup("Fish counter", [U.Option(f"Sell all {len(gs.fish)} fish", f"+${total}", self.do(food.sell_fish))],
                       text=self.cooler_text())

    def cooler_text(self):
        gs = self.gs
        if not gs.fish:
            return "Cooler: empty."
        parts = [f"{n}x {k}" for k, n in food.fish_summary(gs).items()]
        return f"Cooler ({len(gs.fish)}/{food.COOLER_SIZE}): " + ", ".join(parts) + f". Fish keep {food.FISH_KEEPS_DAYS} days."

    def dealer_popup(self, spot):
        U = _ui()
        gs = self.gs
        opts = []
        if gs.car:
            car = transport.CARS[gs.car]
            owed = transport.loan_left(gs)
            opts.append(U.Option(f"Sell your {car.name}", f"Worth ${car.price // 2:,}" + (f" · you still owe ${owed:,}"
                                                                                         if owed else ""),
                                 self.do(transport.sell_car)))
        for car in transport.CARS.values():
            opts.append(U.Option(f"{car.name}", f"${car.price:,} · ${car.down:,} down, ${car.weekly}/wk + ${car.insurance} ins",
                                 None if gs.car else self.do(transport.buy_car, car.key)))
        text = ("Financing: 10% down, then weekly car payments for 12 weeks, plus weekly insurance (mandatory). "
                "Miss payments and it gets towed!")
        return U.Popup("Stiff Ride Motors", opts + self.job_options("dealer") + self.chat_option(spot), text=text)

    def showcar_popup(self, key):
        U = _ui()
        gs = self.gs
        car = transport.CARS[key]
        if gs.car == key:
            return U.Popup(car.name, [U.Option("You own this one!", "Press C outside to drive", None)])
        if gs.car:
            return U.Popup(car.name, [U.Option("Sell your car first", "Talk to Slick Rick at the desk", None)])
        return U.Popup(car.name, [
            U.Option("Finance it", f"${car.down:,} down · ${car.weekly}/week for {transport.LOAN_WEEKS} weeks",
                     self.do(transport.buy_car, key)),
            U.Option("Pay cash", f"${car.price:,} · no car payments", self.do(transport.buy_car, key, True)),
        ], text=f"{car.blurb} +{car.charm} charm. Insurance ${car.insurance}/week.")

    # ================================================================ home cooking
    def kitchen_popup(self, title, pro):
        U = _ui()
        gs, A = self.gs, actions
        opts = [U.Option("Grab a snack", f"${A.SNACK_PRICE} · +20 fullness", self.do(A.snack))]
        if pro:
            from . import upgrades
            opts.append(U.Option("Cook a chef's meal", "$4 · +45 fullness", self.do(upgrades.cook)))
        names = {"kit": "Cook a healthy dinner", "pizza": "Heat up a frozen pizza", "water": "Drink bottled water",
                 "craving": "Make your craving"}
        for key, label in names.items():
            n = gs.pantry.get(key, 0)
            if n:
                opts.append(U.Option(label, f"{n} left · {food.GROCERIES[key].blurb.split(' · ', 1)[-1]}",
                                     self.do(food.cook_pantry, key, pro)))
        for species, n in list(food.fish_summary(gs).items())[:4]:
            f = food.FISH[species]
            lemon = " · with lemon & herbs" if gs.pantry.get("lemon") else ""
            opts.append(U.Option(f"Cook your {species} ({n})", f"+{f.fullness}+ fullness, +Health{lemon}",
                                 self.do(food.cook_fish, species, pro)))
        if len(opts) == 1 + pro:
            text = "Nothing to cook. Buy groceries at Meat & Two Veg or catch fish at the pier."
        else:
            text = "Cook in the evening for a proper dinner." if gs.slot != 2 else "Dinner time!"
        return U.Popup(title, opts[:9], text=text)

    # ================================================================ the pier
    def bait_popup(self):
        U = _ui()
        gs = self.gs
        opts = [U.Option("Fishing rod", f"${food.ROD_PRICE} · comes with 2 worms" if not gs.has_rod else "You have one",
                         self.do(food.buy_rod) if not gs.has_rod else None),
                U.Option(f"Bait x{food.BAIT_PACK}", f"${food.BAIT_PRICE} · you have {gs.bait}", self.do(food.buy_bait))]
        return U.Popup("Bait & Tackle", opts, text="Old Salty: \"Fish bite best off the end of the pier. Catfish love "
                                                    "the night.\"")

    def pier_popup(self):
        U = _ui()
        gs = self.gs
        err = food.can_fish(gs)
        opts = [U.Option("Go fishing", f"{gs.bait} bait · {FISHING_SECONDS}s · SPACE to hook & reel" if not err else err,
                         self.start_fishing if not err else None)]
        return U.Popup("Bayside Pier", opts + self.job_options("pier"), text=self.cooler_text())

    def start_fishing(self, shift=False):
        self.popup = None
        self.fishing = {"t0": pygame.time.get_ticks(), "state": "cast", "until": 0, "rng": random.Random(self.gs.rng.random()),
                        "caught": 0, "baits": 0, "msg": "", "msg_until": 0, "fish": None, "fy": 0.5, "fv": 0.0,
                        "zone": 0.5, "zv": 0.0, "progress": 0.3, "target": 0.5, "last": pygame.time.get_ticks(),
                        "landed": [], "shift": shift, "lbs": 0.0}
        self.scene = "fishing"
        self._cast()

    def _cast(self):
        fi, gs = self.fishing, self.gs
        if fi["shift"]:                         # Bayside Fisheries supplies the bait and keeps the catch
            fi["baits"] += 1
            fi["state"] = "wait"
            fi["until"] = pygame.time.get_ticks() + fi["rng"].randint(1200, 3500)
            return
        if gs.bait <= 0 or len(gs.fish) >= food.COOLER_SIZE:
            fi["state"] = "done"
            fi["until"] = pygame.time.get_ticks() + 1500
            self._fmsg("Out of bait!" if gs.bait <= 0 else "Your cooler is full!")
            return
        gs.bait -= 1
        fi["baits"] += 1
        fi["state"] = "wait"
        fi["until"] = pygame.time.get_ticks() + fi["rng"].randint(1500, 4500)

    def _fmsg(self, text, ms=1600):
        self.fishing["msg"], self.fishing["msg_until"] = text, pygame.time.get_ticks() + ms

    def fishing_left(self):
        return max(0.0, FISHING_SECONDS - (pygame.time.get_ticks() - self.fishing["t0"]) / 1000)

    def end_fishing(self):
        fi = self.fishing
        if fi["shift"]:
            perf = min(1.0, fi["caught"] / 6 + fi["lbs"] / 200)
            self.gs.say(f"Fishing shift: {fi['caught']} fish, {fi['lbs']:.0f} lb landed for Bayside Fisheries.")
            return self.finish_shift(perf, "Fishing practice: {pct}%.")
        food.end_trip(self.gs, fi["caught"], fi["baits"])
        self.scene = "world"
        self.after_action()

    def fishing_press(self):
        fi, now = self.fishing, pygame.time.get_ticks()
        if fi["state"] == "wait":
            self._fmsg("Too early! You yanked the hook out of the water.")
            fi["state"] = "pause"
            fi["until"] = now + 900
        elif fi["state"] == "bite":
            catch = food.roll_catch(self.gs, fi["rng"])
            if catch is None:
                junk = fi["rng"].choice(food.JUNK)
                self._fmsg(f"You reeled in... {junk}. Tossed it.")
                fi["state"] = "pause"
                fi["until"] = now + 1200
                return
            fi["fish"] = catch
            fi["state"] = "reel"
            fi["fy"], fi["fv"], fi["zone"], fi["zv"], fi["progress"] = 0.5, 0.0, 0.4, 0.0, 0.3
            fi["target"] = fi["rng"].random()
        elif fi["state"] == "done":
            self.end_fishing()

    def update_fishing(self):
        fi, now = self.fishing, pygame.time.get_ticks()
        dt = min(0.05, (now - fi["last"]) / 1000)
        fi["last"] = now
        st = fi["state"]
        if st == "done":
            if now >= fi["until"]:
                self.end_fishing()
            return
        if self.fishing_left() <= 0 and st != "reel":
            fi["state"] = "done"
            fi["until"] = now + 1200
            self._fmsg("Time to pack up.")
            return
        if st == "wait" and now >= fi["until"]:
            fi["state"] = "bite"
            fi["until"] = now + 900
        elif st == "bite" and now >= fi["until"]:
            self._fmsg("It nibbled the bait and swam off.")
            fi["state"] = "pause"
            fi["until"] = now + 800
        elif st == "pause" and now >= fi["until"]:
            self._cast()
        elif st == "reel":
            self._reel(dt)

    def _reel(self, dt):
        fi, rng = self.fishing, self.fishing["rng"]
        species, lbs = fi["fish"]
        fight = food.FISH[species].fight
        if rng.random() < 0.02 * fight:
            fi["target"] = rng.random()
        fi["fv"] += (fi["target"] - fi["fy"]) * 3.0 * fight * dt
        fi["fv"] *= 0.96
        fi["fy"] = max(0.0, min(1.0, fi["fy"] + fi["fv"] * dt * 3))
        keys = pygame.key.get_pressed()
        held = keys[pygame.K_SPACE] or keys[pygame.K_w] or keys[pygame.K_UP] or pygame.mouse.get_pressed()[0]
        fi["zv"] += (2.6 if held else -2.2) * dt
        fi["zv"] *= 0.95
        fi["zone"] = max(0.0, min(1.0, fi["zone"] + fi["zv"] * dt * 2))
        if fi["zone"] in (0.0, 1.0):
            fi["zv"] = 0.0
        half = 0.13
        inside = abs(fi["fy"] - fi["zone"]) < half
        fi["progress"] += (0.32 if inside else -0.22 * fight) * dt
        if fi["progress"] >= 1:
            if fi["shift"]:
                fi["lbs"] += lbs
                self.gs.fish_caught += 1
            else:
                food.keep(self.gs, species, lbs)
            fi["caught"] += 1
            fi["landed"].append(species)
            self._fmsg(f"Caught a {lbs} lb {species}!", 2000)
            fi["state"] = "pause"
            fi["until"] = pygame.time.get_ticks() + 1400
        elif fi["progress"] <= 0:
            self._fmsg(f"The {species} snapped free!")
            fi["state"] = "pause"
            fi["until"] = pygame.time.get_ticks() + 1000

    def draw_fishing(self, mouse):
        U = _ui()
        s, gs, fi = self.screen, self.gs, self.fishing
        now = pygame.time.get_ticks()
        night = gs.slot >= 2
        scenery.grad(s, (0, 0, U.W, 300), (30, 40, 90) if night else (120, 180, 235),
                     (90, 70, 120) if night else (240, 210, 170))
        if not night:
            scenery.ball(s, (255, 230, 150), (980, 170), 50, steps=6)
        else:
            scenery.ball(s, (235, 235, 245), (980, 120), 30, steps=5)
        scenery.grad(s, (0, 300, U.W, U.H - 300), (60, 140, 190) if not night else (30, 60, 100),
                     (20, 70, 120) if not night else (10, 25, 50))
        for i in range(40):
            x = (i * 137 + now * 0.02 * (1 + i % 3)) % (U.W + 60) - 30
            y = 320 + (i * 53) % 380
            scenery.alpha_rect(s, (255, 255, 255, 40), (x, y, 30, 3), 2)
        # the pier and you on it
        scenery.grad(s, (0, 360, 360, 50), (170, 125, 85), (130, 95, 60))
        for px in (40, 160, 280):
            pygame.draw.rect(s, (110, 80, 55), (px, 400, 18, 320))
        from .art import draw_character
        draw_character(s, gs.character, (250, 380), 0.55, gs.mood, gs.energy, ticks=self.ticks, fat=gs.fat_level,
                       muscle=gs.muscle_level, piercings=gs.piercings, tattoos=gs.tattoos,
                       pubes=body.look(gs))
        tip = (330, 170)
        pygame.draw.line(s, (90, 60, 40), (270, 300), tip, 5)
        bob_x, bob_y = 760, 330
        st = fi["state"]
        if st == "bite":
            bob_y += 8 + math.sin(now / 40) * 6
        elif st in ("wait", "pause"):
            bob_y += math.sin(now / 300) * 3
        if st != "done":
            pygame.draw.line(s, (240, 240, 240), tip, (bob_x, bob_y - 6), 1)
            pygame.draw.circle(s, (230, 60, 60), (bob_x, bob_y - 4), 9)
            pygame.draw.circle(s, (250, 250, 250), (bob_x, bob_y + 4), 9)
        if st == "bite":
            t = U.F(64).render("!", True, (255, 230, 80))
            s.blit(t, t.get_rect(center=(bob_x, bob_y - 60)))
        if st == "reel":
            self._draw_reel(s)
        # HUD
        box = pygame.Rect(16, 16, 420, 86)
        U.panel(s, box, 210, 12)
        s.blit(U.F(17).render(f"Fishing · {int(self.fishing_left())}s · " + ("work shift" if fi["shift"] else f"bait {gs.bait}"),
                              True, (255, 215, 90)),
               (box.x + 12, box.y + 10))
        s.blit(U.F(15, False).render(f"Caught {fi['caught']} · cooler {len(gs.fish)}/{food.COOLER_SIZE}", True, U.TEXT),
               (box.x + 12, box.y + 36))
        if fi["landed"]:
            s.blit(U.F(13, False).render(", ".join(fi["landed"][-5:]), True, U.MUTED), (box.x + 12, box.y + 60))
        if now < fi["msg_until"]:
            t = U.F(24).render(fi["msg"], True, (255, 255, 255))
            r = t.get_rect(center=(U.W // 2, 130))
            scenery.alpha_rect(s, (0, 0, 0, 150), r.inflate(30, 14), 10)
            s.blit(t, r)
        hint = {"wait": "Wait for the bobber to dip...", "bite": "BITE! Press SPACE / click NOW!",
                "reel": "HOLD SPACE (or mouse) to raise the green bar · keep the fish inside it",
                "pause": "Re-baiting...", "cast": "", "done": "Press SPACE to head home"}[st]
        hint += "  ·  ESC to stop fishing"
        h = U.F(15, False).render(hint, True, U.TEXT)
        r = h.get_rect(center=(U.W // 2, U.H - 18))
        scenery.alpha_rect(s, (0, 0, 0, 150), r.inflate(20, 8), 8)
        s.blit(h, r)

    def _draw_reel(self, s):
        fi = self.fishing
        bar = pygame.Rect(1080, 160, 60, 420)
        scenery.alpha_rect(s, (0, 0, 0, 120), bar.inflate(16, 16), 12)
        scenery.grad(s, bar, (40, 90, 140), (20, 50, 90), 8)
        zh = int(bar.h * 0.26)
        zy = bar.bottom - fi["zone"] * (bar.h - zh) - zh
        scenery.grad(s, (bar.x + 4, zy, bar.w - 8, zh), (120, 230, 140), (60, 170, 90), 8)
        fy = bar.bottom - fi["fy"] * (bar.h - 30) - 15
        col = food.FISH[fi["fish"][0]].color
        pygame.draw.ellipse(s, col, (bar.centerx - 18, fy - 9, 36, 18))
        pygame.draw.polygon(s, shade(col, 0.8), [(bar.centerx + 16, fy), (bar.centerx + 28, fy - 9), (bar.centerx + 28, fy + 9)])
        pygame.draw.circle(s, (20, 20, 20), (bar.centerx - 8, fy - 2), 3)
        prog = pygame.Rect(bar.right + 18, bar.y, 14, bar.h)
        scenery.alpha_rect(s, (0, 0, 0, 120), prog, 6)
        ph = int(prog.h * max(0, min(1, fi["progress"])))
        scenery.grad(s, (prog.x, prog.bottom - ph, prog.w, ph), (250, 220, 90), (230, 160, 50), 6)

    def click_fishing(self, pos):
        self.fishing_press()

    def key_fishing(self, e):
        if e.key == pygame.K_ESCAPE:
            self.end_fishing()
        elif e.key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_e):
            self.fishing_press()

    # ================================================================ town decoration
    BUS_ROUTE = [(1300, 820), (2700, 820), (2700, 1700), (2700, 2600), (2700, 3440), (1300, 3440), (1300, 2600),
                 (1300, 1700)]

    def bus_position(self):
        pts = self.BUS_ROUTE + [self.BUS_ROUTE[0]]
        segs = [math.dist(a, b) for a, b in zip(pts, pts[1:])]
        d = (self.ticks / 1000 * 160) % sum(segs)
        for (a, b), L in zip(zip(pts, pts[1:]), segs):
            if d <= L:
                t = d / L
                ang = math.degrees(math.atan2(-(b[1] - a[1]), b[0] - a[0]))
                return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t + (18 if a[1] == b[1] else 0), ang
            d -= L
        return pts[0][0], pts[0][1], 0

    def folk(self):
        if not hasattr(self, "_folk"):
            self._folk = townsfolk.make_townsfolk()
        return [(i, w) for i, w in enumerate(self._folk) if townsfolk.out_now(w, self.gs)]

    def folk_spots(self):
        U = _ui()
        out = []
        for i, w in self.folk():
            x, y = townsfolk.position(w, self.ticks)
            out.append(U.Hotspot(f"folk:{i}", pygame.Rect(x - 30, y - 30, 60, 50), w.name))
        return out

    def folk_popup(self, i):
        U = _ui()
        gs = self.gs
        w = self._folk[i]
        p = townsfolk.partner_for(w)
        tried = gs.folk_flirts.get(w.name) == gs.day

        def flirt():
            res = townsfolk.flirt(gs, w)
            if isinstance(res, str):
                return self.show_toast(res)
            if res:
                spot = pygame.Rect(self.me.x - 80, self.me.y - 80, 160, 160)
                self.popup = U.Popup(f"{w.name} wants you", [
                    U.Option("Your place", "Meet in your bedroom at home",
                             self.close_after(lambda: townsfolk.go_home_with(gs, w, "home"))),
                    U.Option("Their place", "Head to the Apartments",
                             self.close_after(lambda: townsfolk.go_home_with(gs, w, "apartments"))),
                    U.Option("Just get their number", "Adds them to your Spark matches", self.close_after(lambda: None)),
                ], anchor=spot)
            self.after_action()
        return U.Popup(f"{w.name}, {p.age} · {p.vibe}", [
            U.Option("Say hi", "A friendly local", self.do(townsfolk.greet, w)),
            U.Option("Flirt", f"Your charm: {gs.charm}" + (" · already tried today" if tried else ""),
                     flirt if not tried else None)])

    def town_folk(self, drawables, view, ox, oy):
        s = self.screen
        frame = int(self.ticks / 120) % 4
        for i, w in self.folk():
            x, y = townsfolk.position(w, self.ticks)
            if view.collidepoint(x, y):
                drawables.append((y, lambda w=w, x=x, y=y: draw_character(s, w.look, (x - ox, y - oy), 0.4,
                                                                          ticks=self.ticks, frame=frame)))

    def town_vehicles(self, drawables, view, ox, oy):
        s = self.screen
        self.town_folk(drawables, view, ox, oy)
        x, y, ang = self.bus_position()
        if view.collidepoint(x, y):
            drawables.append((y + 30, lambda: scenery.bus_top(s, (x - ox, y - oy), ang)))
        if self.gs.car:
            if "garage" in self.gs.upgrades:                    # in front of your garage
                hx, hy, ang = 631, 676, -90
            else:                                               # parked in your driveway
                hx, hy, ang = 620, 660, 0
            drawables.append((hy + 20, lambda: scenery.car_top(s, self.gs.car, (hx - ox, hy - oy), ang)))
