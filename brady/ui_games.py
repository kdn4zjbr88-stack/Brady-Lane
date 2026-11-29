"""Full-screen mini-scenes: watching a Ballers game live, and the casino games.

Mixed into ui.App, so `self` has .screen, .gs, .ticks, show_toast(), after_action() etc.
"""
from __future__ import annotations

import math

import pygame

from . import baseball, casino, scenery
from .art import draw_character, shade
from .model import Character

PLAY_MS = 2300
BASES = None  # filled lazily from the batting background geometry


def _ui():
    from . import ui
    return ui


def _bases(ox):
    c = 550 + ox
    return {"home": (c, 640), 0: (c + 350, 470), 1: (c, 250), 2: (c - 350, 470), 3: (c, 640)}


def _path_point(ox, start, end, t):
    """Run along the base paths from base `start` to base `end` (home = -1 / 3)."""
    b = _bases(ox)
    stops = [b["home"] if start < 0 else b[start]]
    i = start
    while i < end:
        i += 1
        stops.append(b[i] if i < 3 else b[3])
    if len(stops) == 1:
        return stops[0]
    seg = min(len(stops) - 2, int(t * (len(stops) - 1)))
    local = t * (len(stops) - 1) - seg
    (x0, y0), (x1, y1) = stops[seg], stops[seg + 1]
    return x0 + (x1 - x0) * local, y0 + (y1 - y0) * local


BALLERS_LOOK = Character("penis", "Baller", "Brown", "Black", "redcap")
OPP_LOOK = Character("penis", "Visitor", "Tan", "Brown", "cap")


def _moves(play):
    """(from_base, to_base) for each runner incl. the batter (-1 = home plate); to 3 = scores."""
    k = play.kind
    before = play.bases_before
    out = []
    if k in ("single", "double", "triple", "homer"):
        n = {"single": 1, "double": 2, "triple": 3, "homer": 4}[k]
        for i in range(3):
            if before[i]:
                out.append((i, min(3, i + n)))
        out.append((-1, min(3, n - 1)))
    elif k == "walk":
        forced = 0
        while forced < 3 and before[forced]:
            forced += 1
        for i in range(3):
            if before[i]:
                out.append((i, i + 1 if i < forced else i))
        out.append((-1, 0))
    else:
        for i in range(3):
            if before[i]:
                stays = not (k == "double_play" and i == 0)
                scored = k == "groundout" and i == 2 and not play.bases_after[2] and play.runs
                out.append((i, 3 if scored else i) if stays else (i, i))
    return out


class GamesMixin:
    # ================================================================== watching baseball
    def start_watch(self, where):
        self.sim = baseball.new_watch(self.gs)
        self.watch_where = where
        self.play, self.play_t0 = None, 0
        self.watch_fast = False
        self.watch_final_until = 0
        self.popup = None
        self.scene = "watch"

    def update_watch(self):
        now = pygame.time.get_ticks()
        if self.watch_final_until:
            if now > self.watch_final_until:
                self.end_watch()
            return
        dur = PLAY_MS / (4 if self.watch_fast else 1)
        if self.play is None or now - self.play_t0 > dur:
            if self.sim.over:
                self.watch_final_until = now + 2600
                return
            self.play = self.sim.next_play(self.gs.rng)
            self.play_t0 = now

    def end_watch(self):
        if not self.sim.over:
            self.sim.sim_to_end(self.gs.rng)
        baseball.finish_watched(self.gs, self.sim, self.watch_where)
        self.scene = "world"
        self.after_action()

    def key_watch(self, e):
        if e.key == pygame.K_SPACE:
            self.watch_fast = not self.watch_fast
        elif e.key == pygame.K_s:
            self.sim.sim_to_end(self.gs.rng)
            self.play = None
            self.watch_final_until = pygame.time.get_ticks() + 2600
        elif e.key == pygame.K_ESCAPE:
            self.end_watch()

    def click_watch(self, pos):
        self.watch_fast = not self.watch_fast

    def draw_watch(self, mouse):
        U = _ui()
        s, gs, ox = self.screen, self.gs, U.OX
        s.blit(self.batting_bg("game"), (0, 0))
        sim, play = self.sim, self.play
        now = pygame.time.get_ticks()
        dur = PLAY_MS / (4 if self.watch_fast else 1)
        t = min(1.0, (now - self.play_t0) / dur) if play else 1.0
        c = 550 + ox
        batting = play.batting if play else sim.batting
        field_look = OPP_LOOK if batting == "ballers" else BALLERS_LOOK
        bat_look = BALLERS_LOOK if batting == "ballers" else OPP_LOOK
        for (x, y), sc in (((c - 420, 215), .2), ((c, 205), .2), ((c + 420, 215), .2), ((c - 150, 330), .27),
                           ((c + 150, 330), .27), ((c - 300, 440), .3), ((c + 300, 440), .3), ((c, 318), .34)):
            draw_character(s, field_look, (x, y), sc, ticks=self.ticks)
        # runners
        if play:
            rt = max(0.0, min(1.0, (t - 0.4) / 0.6))
            for a, b in _moves(play):
                if a == -1 and b == -1:
                    continue
                if rt <= 0:
                    if a >= 0:
                        draw_character(s, bat_look, _bases(ox)[a], 0.3, ticks=self.ticks)
                    continue
                if b >= 3 and rt >= 1:
                    continue                                   # crossed the plate
                pos = _path_point(ox, a, b, rt)
                draw_character(s, bat_look, pos, 0.3, ticks=self.ticks, frame=int(self.ticks / 90) % 4)
        else:
            for i, on in enumerate(sim.bases):
                if on:
                    draw_character(s, bat_look, _bases(ox)[i], 0.3, ticks=self.ticks)
        if not play or t < 0.4 or play.kind in ("strikeout", "flyout", "groundout", "double_play"):
            draw_character(s, bat_look, (c - 70, 700), 0.55, ticks=self.ticks)
        # the ball
        if play:
            if t < 0.35:
                k = t / 0.35
                x, y, r = c, 300 + (600 - 300) * k, 3 + 7 * k
            else:
                k = min(1.0, (t - 0.35) / 0.5)
                side = -1 if hash((play.batter, sim.order[play.batting])) % 2 else 1
                target = {"homer": (c + side * 120, 60), "triple": (c + side * 470, 240), "double": (c + side * 300, 230),
                          "single": (c + side * 200, 340), "flyout": (c + side * 420, 215), "groundout": (c - 150 * side, 330),
                          "double_play": (c - 150, 330)}.get(play.kind, (c, 610))
                x = c + (target[0] - c) * k
                y = 600 + (target[1] - 600) * k - math.sin(math.pi * k) * (160 if play.kind in ("homer", "flyout", "double", "triple") else 30)
                r = max(2, 10 - 7 * k)
            scenery.ball(s, (250, 250, 245), (x, y), r, light=1.0, dark=0.8, steps=4)
        # scoreboard
        self._line_score(s, sim)
        # play-by-play
        if play and t > 0.3:
            col = (255, 220, 90) if play.batting == "ballers" and play.kind in ("single", "double", "triple", "homer") else (255, 255, 255)
            tx = U.F(26).render(play.text, True, col)
            r = tx.get_rect(center=(U.W // 2, 560))
            scenery.alpha_rect(s, (0, 0, 0, 150), r.inflate(40, 20), 14)
            s.blit(tx, r)
        if self.watch_final_until:
            b, o = sim.score["ballers"], sim.score["opp"]
            msg = f"FINAL: Ballers {b}, {sim.opp} {o}"
            tx = U.F(40).render(msg, True, (255, 220, 90) if b > o else (255, 255, 255))
            r = tx.get_rect(center=(U.W // 2, 380))
            scenery.alpha_rect(s, (0, 0, 0, 170), r.inflate(50, 30), 18)
            s.blit(tx, r)
        bets = [b for b in gs.bets if b.game_day == gs.day]
        if bets:
            lines = [f"${b.amount} on {'Ballers' if b.kind == 'ballers' else sim.opp if b.kind == 'opp' else b.kind + ' 8.5'}"
                     for b in bets]
            box = pygame.Rect(U.W - 290, 130, 270, 30 + 22 * len(lines))
            U.panel(s, box, 190, 12)
            s.blit(U.F(15).render("Your bets", True, U.ACCENT), (box.x + 12, box.y + 8))
            for i, ln in enumerate(lines):
                s.blit(U.F(14, False).render(ln, True, U.TEXT), (box.x + 12, box.y + 30 + i * 22))
        where = "Live from Ballers Stadium" if self.watch_where == "stadium" else "Live on your giant TV"
        hint = U.F(15, False).render(f"{where} · SPACE fast-forward{' (ON)' if self.watch_fast else ''} · "
                                     "S skip to the end · Esc leave", True, U.TEXT)
        hr = hint.get_rect(center=(U.W // 2, U.H - 22))
        scenery.alpha_rect(s, (0, 0, 0, 130), hr.inflate(24, 10), 10)
        s.blit(hint, hr)

    def _line_score(self, s, sim):
        U = _ui()
        n = max(sim.innings, sim.inning)
        cell = 34
        w = 170 + cell * (n + 1)
        box = pygame.Rect(16, 16, w, 106)
        U.panel(s, box, 215, 12)
        head = U.F(14).render(f"{sim.half_label()} · {sim.outs} out{'s' * (sim.outs != 1)}" if not sim.over else "Final",
                              True, U.ACCENT)
        s.blit(head, (box.x + 12, box.y + 8))
        for i in range(n):
            t = U.F(13).render(str(i + 1), True, U.MUTED)
            s.blit(t, t.get_rect(center=(box.x + 170 + i * cell, box.y + 38)))
        t = U.F(13).render("R", True, U.MUTED)
        s.blit(t, t.get_rect(center=(box.x + 170 + n * cell, box.y + 38)))
        for row, (team, name) in enumerate((("opp", sim.opp.split()[-1]), ("ballers", "Ballers"))):
            y = box.y + 62 + row * 24
            s.blit(U.F(15).render(name, True, U.TEXT), (box.x + 12, y - 9))
            for i, runs in enumerate(sim.line[team]):
                t = U.F(15).render(str(runs), True, U.TEXT)
                s.blit(t, t.get_rect(center=(box.x + 170 + i * cell, y)))
            t = U.F(16).render(str(sim.score[team]), True, (255, 220, 90))
            s.blit(t, t.get_rect(center=(box.x + 170 + n * cell, y)))

    # ================================================================== casino: shared
    def start_casino(self, game):
        self.popup = None
        self.casino_played = False
        self.casino_msg = ""
        if game == "slots":
            self.slot_bet, self.reels, self.slot_spin_t0, self.slot_win = 5, ["seven", "seven", "seven"], 0, 0
        elif game == "blackjack":
            self.bj = casino.Blackjack()
        elif game == "roulette":
            self.r_bet, self.r_amount, self.r_spin_t0, self.r_result, self.r_win = "red", 10, 0, None, 0
            self.r_angle0, self.r_angle1 = 0.0, 0.0
        self.scene = game

    def leave_casino_game(self):
        if self.casino_played:
            self.gs.advance()
        self.scene = "world"
        self.after_action()

    def _casino_bg(self, felt=(25, 100, 60)):
        U = _ui()
        scenery.grad(self.screen, (0, 0, U.W, U.H), shade(felt, 1.15), shade(felt, 0.6))
        for i in range(0, U.W, 60):
            scenery.alpha_rect(self.screen, (255, 255, 255, 6), (i, 0, 30, U.H))

    def _casino_header(self, title):
        U = _ui()
        s, gs = self.screen, self.gs
        box = pygame.Rect(16, 16, U.W - 32, 56)
        U.panel(s, box, 200, 14)
        s.blit(U.F(24).render(title, True, (255, 215, 90)), (box.x + 16, box.y + 14))
        net = gs.casino_net
        info = U.F(18).render(f"Wallet ${gs.money}   ·   Tonight's net {'+' if net >= 0 else ''}{net}", True,
                              U.GOOD if net >= 0 else U.BAD)
        s.blit(info, info.get_rect(midright=(box.right - 16, box.centery)))

    def _hint(self, text):
        U = _ui()
        h = U.F(15, False).render(text, True, U.TEXT)
        r = h.get_rect(center=(U.W // 2, U.H - 22))
        scenery.alpha_rect(self.screen, (0, 0, 0, 130), r.inflate(24, 10), 10)
        self.screen.blit(h, r)

    # ================================================================== slots
    def slot_buttons(self):
        U = _ui()
        cx = U.W // 2
        return {
            "bet5": U.Button((cx - 330, 560, 150, 54), "$5 a spin", color=(70, 60, 88)),
            "bet25": U.Button((cx - 170, 560, 150, 54), "$25 a spin", color=(70, 60, 88)),
            "spin": U.Button((cx + 20, 560, 180, 54), "SPIN", color=(200, 40, 70)),
            "leave": U.Button((cx + 210, 560, 120, 54), "Leave", color=(70, 60, 88)),
        }

    def spin(self):
        if self.slot_spin_t0 and pygame.time.get_ticks() - self.slot_spin_t0 < 1900:
            return
        res = casino.spin_slots(self.gs, self.slot_bet)
        if isinstance(res, str):
            return self.show_toast(res)
        self.casino_played = True
        self.reels, self.slot_win = res
        self.slot_spin_t0 = pygame.time.get_ticks()

    def draw_slots(self, mouse):
        U = _ui()
        s = self.screen
        self._casino_bg((110, 20, 45))
        self._casino_header("Big Balls Casino · Slots")
        cx = U.W // 2
        cab = pygame.Rect(cx - 330, 110, 660, 420)
        scenery.soft_shadow(s, cab, (10, 14), 90, 24, 3)
        scenery.grad(s, cab, (230, 60, 90), (140, 20, 50), 30)
        top = pygame.Rect(cab.x + 40, cab.y + 20, cab.w - 80, 60)
        scenery.grad(s, top, (255, 220, 100), (210, 150, 40), 14)
        t = U.F(30).render("BIG BALLS JACKPOT", True, (120, 20, 40))
        s.blit(t, t.get_rect(center=top.center))
        now = pygame.time.get_ticks()
        spinning = self.slot_spin_t0 and now - self.slot_spin_t0 < 1900
        for i in range(3):
            win = pygame.Rect(cab.x + 50 + i * 195, cab.y + 110, 170, 190)
            scenery.grad(s, win, (255, 255, 250), (215, 215, 210), 14)
            stop = 900 + i * 400
            if spinning and now - self.slot_spin_t0 < stop:
                off = (now / 3) % 1
                for j in range(-1, 2):
                    sym = casino.SYMBOLS[(int(now / 70) + j + i * 3) % len(casino.SYMBOLS)]
                    draw_symbol(s, sym, (win.centerx, win.centery + (j + off) * 120), 60)
                scenery.alpha_rect(s, (255, 255, 255, 90), win, 14)
            else:
                draw_symbol(s, self.reels[i], win.center, 70)
        pygame.draw.line(s, (200, 200, 210), (cab.right + 10, cab.y + 200), (cab.right + 40, cab.y + 120), 8)
        scenery.ball(s, (220, 40, 60), (cab.right + 40, cab.y + 114), 18)
        pays = "777 x50 · eggplants x25 · peaches x20 · bells x12 · BARs x10 · cherries x8 · lemons x6 · 2 cherries x3 · cherry first x1"
        pt = U.F(13, False).render(pays, True, (255, 235, 200))
        s.blit(pt, pt.get_rect(center=(cx, cab.bottom - 40)))
        if not spinning and self.slot_spin_t0:
            msg = f"WIN ${self.slot_win}!" if self.slot_win else "No luck. Spin again?"
            col = (255, 230, 100) if self.slot_win else (255, 255, 255)
            m = U.F(34 if self.slot_win else 22).render(msg, True, col)
            s.blit(m, m.get_rect(center=(cx, cab.y + 340)))
        for k, b in self.slot_buttons().items():
            b.draw(s, mouse, selected=(k == "bet5" and self.slot_bet == 5) or (k == "bet25" and self.slot_bet == 25))
        self._hint("1 / 2 pick your bet · SPACE or click SPIN · Esc to leave")

    def click_slots(self, pos):
        for k, b in self.slot_buttons().items():
            if b.hit(pos):
                if k == "bet5":
                    self.slot_bet = 5
                elif k == "bet25":
                    self.slot_bet = 25
                elif k == "spin":
                    self.spin()
                else:
                    self.leave_casino_game()

    def key_slots(self, e):
        if e.key == pygame.K_1:
            self.slot_bet = 5
        elif e.key == pygame.K_2:
            self.slot_bet = 25
        elif e.key in (pygame.K_SPACE, pygame.K_RETURN):
            self.spin()
        elif e.key == pygame.K_ESCAPE:
            self.leave_casino_game()

    # ================================================================== blackjack
    def bj_buttons(self):
        U = _ui()
        cx, bj = U.W // 2, self.bj
        btns = {}
        if bj.state in ("betting", "done"):
            for i, amt in enumerate(casino.BJ_BETS):
                btns[("bet", amt)] = U.Button((cx - 400 + i * 130, 610, 120, 50), f"${amt}", color=(70, 60, 88))
            btns["deal"] = U.Button((cx + 10, 610, 170, 50), "Deal", color=(200, 40, 70))
        else:
            btns["hit"] = U.Button((cx - 300, 610, 140, 50), "Hit", color=(60, 140, 90))
            btns["stand"] = U.Button((cx - 150, 610, 140, 50), "Stand", color=(170, 60, 70))
            btns["double"] = U.Button((cx, 610, 160, 50), "Double", color=(70, 60, 88))
        btns["leave"] = U.Button((cx + 200, 610, 130, 50), "Leave", color=(70, 60, 88))
        return btns

    def bj_do(self, k):
        bj, gs = self.bj, self.gs
        err = None
        if isinstance(k, tuple):
            bj.bet = k[1]
        elif k == "deal":
            err = bj.deal(gs)
            if not err:
                self.casino_played = True
        elif k == "hit":
            bj.hit(gs)
        elif k == "stand":
            bj.stand(gs)
        elif k == "double":
            err = bj.double(gs)
        elif k == "leave":
            return self.leave_casino_game()
        if err:
            self.show_toast(err)

    def draw_blackjack(self, mouse):
        U = _ui()
        s, bj = self.screen, self.bj
        self._casino_bg()
        cx = U.W // 2
        table = pygame.Rect(cx - 520, 90, 1040, 500)
        pygame.draw.ellipse(s, (90, 55, 35), table.inflate(0, 200).move(0, -100))
        pygame.draw.ellipse(s, (30, 120, 70), table.inflate(-30, 170).move(0, -100))
        self._casino_header("Big Balls Casino · Blackjack")
        from .npcs import NPC_BY_KEY
        draw_character(s, NPC_BY_KEY["lucky"].look, (cx, 230), 0.5, ticks=self.ticks)
        hide = bj.state == "playing"
        for i, card in enumerate(bj.dealer):
            draw_card(s, card, (cx - 60 * len(bj.dealer) / 2 + i * 70, 250), hidden=hide and i == 1)
        for i, card in enumerate(bj.player):
            draw_card(s, card, (cx - 60 * len(bj.player) / 2 + i * 70, 420))
        if bj.dealer:
            dv = "?" if hide else str(casino.hand_value(bj.dealer))
            s.blit(U.F(18).render(f"Lucky: {dv}", True, (255, 255, 255)), (cx + 230, 290))
            s.blit(U.F(18).render(f"You: {casino.hand_value(bj.player)}", True, (255, 255, 255)), (cx + 230, 460))
        s.blit(U.F(18).render(f"Bet: ${bj.bet}", True, (255, 220, 90)), (cx - 400, 460))
        if bj.result:
            m = U.F(30).render(bj.result + (f"  +${bj.payout}" if bj.payout else ""), True, (255, 230, 100))
            r = m.get_rect(center=(cx, 570))
            scenery.alpha_rect(s, (0, 0, 0, 140), r.inflate(30, 14), 12)
            s.blit(m, r)
        for k, b in self.bj_buttons().items():
            b.draw(s, mouse, selected=isinstance(k, tuple) and k[1] == bj.bet)
        self._hint("1-3 bet · D deal · H hit · S stand · X double · Esc leave")

    def click_blackjack(self, pos):
        for k, b in self.bj_buttons().items():
            if b.hit(pos):
                return self.bj_do(k)

    def key_blackjack(self, e):
        bj = self.bj
        keys = {pygame.K_d: "deal", pygame.K_h: "hit", pygame.K_s: "stand", pygame.K_x: "double",
                pygame.K_ESCAPE: "leave"}
        if pygame.K_1 <= e.key <= pygame.K_3 and bj.state != "playing":
            return self.bj_do(("bet", casino.BJ_BETS[e.key - pygame.K_1]))
        k = keys.get(e.key)
        if k == "deal" and bj.state == "playing":
            return
        if k in ("hit", "stand", "double") and bj.state != "playing":
            return
        if k:
            self.bj_do(k)

    # ================================================================== roulette
    def r_buttons(self):
        U = _ui()
        btns = {}
        x0 = U.W // 2 + 40
        for i, (key, (label, pays, _)) in enumerate(casino.ROULETTE_BETS.items()):
            btns[("bet", key)] = U.Button((x0 + (i % 2) * 190, 130 + (i // 2) * 64, 180, 54), label,
                                          f"pays {pays} to 1", color=(170, 40, 50) if key == "red" else
                                          (30, 30, 36) if key == "black" else (30, 130, 70) if key == "zero" else (70, 60, 88))
        for i, amt in enumerate(casino.ROULETTE_AMOUNTS):
            btns[("amt", amt)] = U.Button((x0 + i * 126, 400, 116, 50), f"${amt}", color=(70, 60, 88))
        btns["spin"] = U.Button((x0, 470, 250, 56), "SPIN", color=(200, 40, 70))
        btns["leave"] = U.Button((x0 + 262, 470, 118, 56), "Leave", color=(70, 60, 88))
        return btns

    def r_spin(self):
        if self.r_spin_t0 and pygame.time.get_ticks() - self.r_spin_t0 < 3200:
            return
        res = casino.spin_roulette(self.gs, self.r_bet, self.r_amount)
        if isinstance(res, str):
            return self.show_toast(res)
        self.casino_played = True
        self.r_result, self.r_win = res
        idx = casino.WHEEL.index(self.r_result)
        self.r_angle0 = self.r_angle1 % math.tau
        target = -math.pi / 2 - (idx + 0.5) * math.tau / len(casino.WHEEL)
        self.r_angle1 = target + math.tau * (4 + math.ceil((self.r_angle0 - target) / math.tau))
        self.r_spin_t0 = pygame.time.get_ticks()

    def draw_roulette(self, mouse):
        U = _ui()
        s = self.screen
        self._casino_bg()
        self._casino_header("Big Balls Casino · Roulette")
        now = pygame.time.get_ticks()
        k = min(1.0, (now - self.r_spin_t0) / 3200) if self.r_spin_t0 else 1.0
        ang = self.r_angle0 + (self.r_angle1 - self.r_angle0) * (1 - (1 - k) ** 3)
        c, R = (U.W // 2 - 260, 360), 230
        pygame.draw.circle(s, (90, 55, 35), c, R + 26)
        pygame.draw.circle(s, (60, 36, 22), c, R + 8)
        n = len(casino.WHEEL)
        for i, num in enumerate(casino.WHEEL):
            a0 = ang + i * math.tau / n
            a1 = a0 + math.tau / n
            col = {"green": (30, 140, 70), "red": (190, 30, 40), "black": (22, 22, 26)}[casino.color_of(num)]
            pygame.draw.polygon(s, col, [c, (c[0] + math.cos(a0) * R, c[1] + math.sin(a0) * R),
                                         (c[0] + math.cos(a1) * R, c[1] + math.sin(a1) * R)])
            am = (a0 + a1) / 2
            t = U.F(13).render(str(num), True, (255, 255, 255))
            s.blit(t, t.get_rect(center=(c[0] + math.cos(am) * (R - 20), c[1] + math.sin(am) * (R - 20))))
        pygame.draw.circle(s, (120, 80, 45), c, R - 50)
        scenery.ball(s, (220, 190, 100), c, 30, steps=6)
        if k < 1:
            ba = -ang * 1.3 + now / 120
            br = R - 8 - 30 * k
            bx, by = c[0] + math.cos(ba) * br, c[1] + math.sin(ba) * br
        else:
            bx, by = c[0], c[1] - (R - 38)
        scenery.ball(s, (250, 250, 250), (bx, by), 9, steps=4)
        pygame.draw.polygon(s, (255, 220, 90), [(c[0] - 10, c[1] - R - 30), (c[0] + 10, c[1] - R - 30), (c[0], c[1] - R - 12)])
        if k >= 1 and self.r_result is not None:
            col = casino.color_of(self.r_result)
            msg = f"{self.r_result} {col.upper()}  ·  " + (f"YOU WIN ${self.r_win}!" if self.r_win else "No win")
            m = U.F(28).render(msg, True, (255, 230, 100) if self.r_win else (255, 255, 255))
            r = m.get_rect(center=(c[0], c[1] + R + 60))
            scenery.alpha_rect(s, (0, 0, 0, 140), r.inflate(30, 14), 12)
            s.blit(m, r)
        for key, b in self.r_buttons().items():
            sel = (isinstance(key, tuple) and ((key[0] == "bet" and key[1] == self.r_bet) or
                                               (key[0] == "amt" and key[1] == self.r_amount)))
            b.draw(s, mouse, selected=sel)
        label = casino.ROULETTE_BETS[self.r_bet][0]
        s.blit(U.F(18).render(f"Your bet: ${self.r_amount} on {label}", True, (255, 220, 90)), (U.W // 2 + 40, 545))
        self._hint("Pick a bet and an amount · SPACE or click SPIN · Esc to leave")

    def click_roulette(self, pos):
        for key, b in self.r_buttons().items():
            if not b.hit(pos):
                continue
            if key == "spin":
                self.r_spin()
            elif key == "leave":
                self.leave_casino_game()
            elif key[0] == "bet":
                self.r_bet = key[1]
            else:
                self.r_amount = key[1]

    def key_roulette(self, e):
        if e.key in (pygame.K_SPACE, pygame.K_RETURN):
            self.r_spin()
        elif e.key == pygame.K_ESCAPE:
            self.leave_casino_game()


# ---- drawing helpers ---------------------------------------------------------------------
SUIT_COLORS = {"hearts": (200, 30, 40), "diamonds": (200, 30, 40), "clubs": (25, 25, 30), "spades": (25, 25, 30)}


def draw_suit(s, suit, center, size):
    x, y = center
    col = SUIT_COLORS[suit]
    r = size / 4
    if suit == "hearts":
        pygame.draw.circle(s, col, (x - r, y - r / 2), r)
        pygame.draw.circle(s, col, (x + r, y - r / 2), r)
        pygame.draw.polygon(s, col, [(x - 2 * r, y - r / 3), (x + 2 * r, y - r / 3), (x, y + 1.8 * r)])
    elif suit == "diamonds":
        pygame.draw.polygon(s, col, [(x, y - 2 * r), (x + 1.4 * r, y), (x, y + 2 * r), (x - 1.4 * r, y)])
    elif suit == "clubs":
        for dx, dy in ((0, -r), (-r, r / 3), (r, r / 3)):
            pygame.draw.circle(s, col, (x + dx, y + dy), r * 0.9)
        pygame.draw.polygon(s, col, [(x, y), (x - r * 0.6, y + 2 * r), (x + r * 0.6, y + 2 * r)])
    else:
        pygame.draw.circle(s, col, (x - r * 0.9, y + r / 3), r * 0.95)
        pygame.draw.circle(s, col, (x + r * 0.9, y + r / 3), r * 0.95)
        pygame.draw.polygon(s, col, [(x - 1.9 * r, y + r / 6), (x + 1.9 * r, y + r / 6), (x, y - 2 * r)])
        pygame.draw.polygon(s, col, [(x, y), (x - r * 0.6, y + 2 * r), (x + r * 0.6, y + 2 * r)])


def draw_card(s, card, topleft, hidden=False):
    U = _ui()
    r = pygame.Rect(topleft[0], topleft[1], 62, 90)
    scenery.alpha_rect(s, (0, 0, 0, 80), r.move(3, 4), 8)
    if hidden:
        scenery.grad(s, r, (190, 40, 70), (120, 20, 45), 8)
        pygame.draw.rect(s, (240, 200, 90), r.inflate(-12, -12), 2, border_radius=6)
        return
    pygame.draw.rect(s, (252, 252, 248), r, border_radius=8)
    rank, suit = card
    col = SUIT_COLORS[suit]
    s.blit(U.F(18).render(rank, True, col), (r.x + 6, r.y + 4))
    draw_suit(s, suit, (r.centerx, r.centery + 8), 30)


def draw_symbol(s, name, center, size):
    U = _ui()
    x, y = center
    r = size / 2
    if name == "cherry":
        pygame.draw.line(s, (60, 130, 50), (x - r * 0.4, y), (x + r * 0.2, y - r), 4)
        pygame.draw.line(s, (60, 130, 50), (x + r * 0.4, y + r * 0.1), (x + r * 0.2, y - r), 4)
        scenery.ball(s, (210, 30, 45), (x - r * 0.4, y + r * 0.2), r * 0.42, steps=5)
        scenery.ball(s, (210, 30, 45), (x + r * 0.4, y + r * 0.3), r * 0.42, steps=5)
    elif name == "lemon":
        pygame.draw.ellipse(s, (240, 210, 50), (x - r * 0.8, y - r * 0.55, r * 1.6, r * 1.1))
        pygame.draw.circle(s, (240, 210, 50), (x - r * 0.8, y), r * 0.15)
        pygame.draw.circle(s, (240, 210, 50), (x + r * 0.8, y), r * 0.15)
        pygame.draw.ellipse(s, (255, 240, 150), (x - r * 0.45, y - r * 0.35, r * 0.5, r * 0.25))
    elif name == "bell":
        pygame.draw.polygon(s, (240, 190, 50), [(x - r * 0.8, y + r * 0.5), (x - r * 0.5, y - r * 0.5),
                                                (x + r * 0.5, y - r * 0.5), (x + r * 0.8, y + r * 0.5)])
        pygame.draw.circle(s, (240, 190, 50), (x, y - r * 0.5), r * 0.5)
        pygame.draw.rect(s, (210, 160, 40), (x - r * 0.85, y + r * 0.45, r * 1.7, r * 0.2), border_radius=4)
        pygame.draw.circle(s, (160, 110, 30), (x, y + r * 0.75), r * 0.15)
    elif name == "bar":
        rr = pygame.Rect(0, 0, r * 1.8, r * 0.8)
        rr.center = (x, y)
        pygame.draw.rect(s, (25, 25, 30), rr, border_radius=8)
        t = U.F(int(r * 0.55)).render("BAR", True, (255, 255, 255))
        s.blit(t, t.get_rect(center=rr.center))
    elif name == "peach":
        scenery.ball(s, (250, 150, 110), (x, y), r * 0.75, steps=6)
        pygame.draw.arc(s, (200, 90, 80), (x - r * 0.3, y - r * 0.7, r * 0.6, r * 1.4), -1.2, 1.2, 3)
        pygame.draw.ellipse(s, (70, 150, 60), (x + r * 0.05, y - r * 0.95, r * 0.6, r * 0.3))
    elif name == "eggplant":
        tmp = pygame.Surface((int(r * 2.2), int(r * 2.2)), pygame.SRCALPHA)
        pygame.draw.ellipse(tmp, (110, 50, 150), (r * 0.6, r * 0.3, r, r * 1.8))
        pygame.draw.ellipse(tmp, (150, 90, 190), (r * 0.75, r * 0.5, r * 0.3, r * 0.6))
        pygame.draw.polygon(tmp, (70, 150, 60), [(r * 0.7, r * 0.45), (r * 1.1, r * 0.1), (r * 1.5, r * 0.45)])
        tmp = pygame.transform.rotate(tmp, -30)
        s.blit(tmp, tmp.get_rect(center=(x, y)))
    else:  # seven
        t = U.F(int(size * 1.1)).render("7", True, (210, 30, 45))
        s.blit(t, t.get_rect(center=(x, y)))
