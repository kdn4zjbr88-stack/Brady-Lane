"""Baseball, Genitopia's favourite sport: the Ballers, their schedule and the batting mini-game."""
from __future__ import annotations

from dataclasses import dataclass, field

TEAM = "Genitopia Ballers"
OPPONENTS = ["Scrotum City Sluggers", "Labia Lakes Lumberjacks", "Pubeville Pirates",
             "Shaft Falls Hammers", "Nippleton Knights", "Cervix Springs Comets"]
TICKET = 12
PRACTICE = 5


def is_game_day(gs) -> bool:
    return gs.day % 3 == 0


def next_game_day(gs) -> int:
    if is_game_day(gs) and gs.slot <= 2 and not gs.played_today:
        return gs.day
    d = gs.day + 1
    while d % 3:
        d += 1
    return d


def opponent_on(day: int) -> str:
    return OPPONENTS[(day // 3) % len(OPPONENTS)]


def opponent(gs) -> str:
    return opponent_on(gs.day)


def game_on(gs) -> bool:
    """The game is played in the evening of a game day."""
    return is_game_day(gs) and gs.slot == 2


def record(gs) -> str:
    return f"{gs.team_wins}-{gs.team_losses}"


def finish_game(gs, ballers: int, them: int, you_played: bool) -> None:
    opp = opponent(gs)
    won = ballers > them
    if won:
        gs.team_wins += 1
    else:
        gs.team_losses += 1
    gs.last_game = f"{'beat' if won else 'lost to'} the {opp} {ballers}-{them}"
    gs.played_today = True
    from .casino import settle_bets
    settle_bets(gs, ballers, them)
    from .stocks import team_result
    team_result(gs, "BALL", won)
    if you_played:
        gs.fame = min(30, gs.fame + (4 if won else 1))
        if won:
            gs.money += 50
            gs.adjust(mood=20)
            gs.say(f"WIN! The Ballers {gs.last_game}. The crowd chants your name. +$50 bonus.")
        else:
            gs.adjust(mood=-8)
            gs.say(f"The Ballers {gs.last_game}. Coach Rod: \"We'll get 'em next time.\"")
    else:
        gs.say(f"Final score: the Ballers {gs.last_game}. Season record: {record(gs)}.")


def simulate_if_missed(gs) -> None:
    """Called as the evening ends: if nobody played, the game happens without you."""
    if is_game_day(gs) and not gs.played_today:
        b, t = gs.rng.randint(1, 8), gs.rng.randint(1, 8)
        if b == t:
            b += 1
        finish_game(gs, b, t, you_played=False)


def watch_game(gs) -> str | None:
    if not game_on(gs):
        return "No game right now. Games are on the evening of every 3rd day."
    if gs.money < TICKET:
        return f"Tickets are ${TICKET}."
    if not (gs.job == "concessions"):
        gs.money -= TICKET
    b, t = gs.rng.randint(1, 8), gs.rng.randint(1, 8)
    if b == t:
        b += 1
    gs.adjust(mood=12, fullness=10)
    gs.say("You grab a hot dog and cheer from the bleachers.")
    finish_game(gs, b, t, you_played=False)
    gs.adjust(mood=10 if b > t else -4)
    gs.advance()
    return None


# ---- batting mini-game ----------------------------------------------------------
PITCHES = {"Fastball": 0.72, "Changeup": 1.15, "Curveball": 0.95}
SWEET = 0.93
WINDOW = 0.14              # how far from perfect timing you can still make contact (scaled by hand-eye)
TRYOUT_PITCHES = 8
TRYOUT_PASS = 5.0          # tryout points needed (homer 3, double 2, single 1, walk 0.5) + athleticism bonus


@dataclass
class AtBat:
    mode: str                     # "practice", "tryout" or "game"
    pitches_left: int = 10        # practice
    at_bats_left: int = 4         # game
    strikes: int = 0
    balls: int = 0
    hits: list = field(default_factory=list)   # "single", "double", "homer", "walk"
    pitch: str = "Fastball"
    is_strike: bool = True
    swung: bool = False
    result: str = ""
    timing: str = ""              # "early" / "late" / "perfect" feedback for the last swing
    outs_made: int = 0
    swing_t: float = -1.0

    @property
    def done(self) -> bool:
        return self.pitches_left <= 0 if self.mode in ("practice", "tryout") else self.at_bats_left <= 0

    def new_pitch(self, rng) -> None:
        self.pitch = rng.choice(list(PITCHES))
        self.is_strike = rng.random() < 0.72
        self.swung = False
        self.result = ""


def window(gs=None) -> float:
    if gs is None:
        return WINDOW
    from .traits import bonus
    return WINDOW * (1 + bonus(gs, "eye") * 0.9 + bonus(gs, "athletic") * 0.3)


def judge_swing(ab: AtBat, t: float, gs=None) -> str:
    """t = 0..1 is how far the pitch has travelled when you swing (1 = at the plate)."""
    from .traits import bonus
    off = t - SWEET
    ab.swing_t = t
    ab.timing = "perfect" if abs(off) < 0.03 else "early" if off < 0 else "late"
    quality = max(0.0, 1 - abs(off) / window(gs))
    if not ab.is_strike:
        quality *= 0.55
    power = bonus(gs, "power") if gs else 0.0
    if quality > 0.82 - power * 0.25:
        return "homer"
    if quality > 0.55 - power * 0.15:
        return "double"
    if quality > 0.28:
        return "single"
    if quality > 0.08:
        if gs is not None and gs.rng.random() < 0.15 + bonus(gs, "speed") * 0.4:
            ab.timing += " · beat it out!"
            return "single"                  # a dribbler you outran to first
        return "foul"
    return "miss"


def resolve(ab: AtBat, outcome: str) -> str:
    """Apply a pitch outcome ('homer', 'double', 'single', 'foul', 'miss', 'taken').

    Returns the text shown to the player.
    """
    text = {"homer": "HOME RUN!", "double": "Double!", "single": "Base hit!", "foul": "Foul ball",
            "miss": "Swing and a miss!"}.get(outcome, "")
    end_at_bat = False
    if outcome in ("homer", "double", "single"):
        ab.hits.append(outcome)
        end_at_bat = True
    elif outcome == "foul":
        ab.strikes = min(2, ab.strikes + 1)
    elif outcome == "miss":
        ab.strikes += 1
    elif outcome == "taken":
        if ab.is_strike:
            ab.strikes += 1
            text = "Called strike!"
        else:
            ab.balls += 1
            text = "Ball."
    if ab.strikes >= 3:
        text += "  Strike three, you're out!" if text else "Strikeout!"
        end_at_bat = True
        ab.outs_made += 1
    if ab.balls >= 4:
        ab.hits.append("walk")
        text = "Ball four. Take your base!"
        end_at_bat = True
    if ab.mode in ("practice", "tryout"):
        ab.pitches_left -= 1
        if end_at_bat:
            ab.strikes = ab.balls = 0
    elif end_at_bat:
        ab.at_bats_left -= 1
        ab.strikes = ab.balls = 0
    ab.result = text
    return text


def tryout_score(gs, ab: AtBat) -> float:
    from .traits import bonus
    pts = {"homer": 3, "double": 2, "single": 1, "walk": 0.5}
    return sum(pts[h] for h in ab.hits) + bonus(gs, "athletic") * 5


def can_tryout(gs) -> str | None:
    if gs.on_ballers:
        return "You're already on the Ballers!"
    if gs.tryout_day == gs.day:
        return "Coach Rod: \"One tryout a day, kid. Come back tomorrow.\""
    if gs.energy < 20:
        return "Too tired for a tryout."
    return None


def finish(gs, ab: AtBat) -> None:
    hits = ab.hits
    homers = hits.count("homer")
    gs.at_bats += len([h for h in hits if h != "walk"]) + ab.outs_made
    gs.hits_total += len([h for h in hits if h != "walk"])
    if ab.mode == "tryout":
        gs.tryout_day = gs.day
        score = tryout_score(gs, ab)
        gs.adjust(energy=-12)
        if score >= TRYOUT_PASS:
            gs.on_ballers = True
            gs.fame = min(30, gs.fame + 3)
            gs.adjust(mood=25)
            gs.say(f"Coach Rod: \"You've got it, kid. Welcome to the BALLERS!\" (Tryout score {score:.1f}) "
                   "Games are the evening of every 3rd day.")
        else:
            gs.adjust(mood=-8)
            gs.say(f"Coach Rod: \"Not today.\" (Tryout score {score:.1f}, needed {TRYOUT_PASS:.0f}.) "
                   "Practice in the batting cage and try again tomorrow.")
        gs.advance()
        return
    from .traits import train
    train(gs, "eye", 2 if ab.mode == "practice" else 1)
    if homers:
        train(gs, "power", 1)
    if ab.mode == "practice":
        gs.adjust(mood=4 + 2 * homers, energy=-10)
        gs.fame = min(30, gs.fame + (1 if homers else 0))
        gs.say(f"Batting practice: {len([h for h in hits if h != 'walk'])} hits, {homers} homers.")
        gs.advance()
        return
    runs = homers * 2 + hits.count("double") + hits.count("single") * 0.6 + hits.count("walk") * 0.3
    ballers = int(gs.rng.randint(0, 4) + runs)
    them = gs.rng.randint(1, 7)
    if ballers == them:
        ballers += 1 if runs >= 1.5 else -1
        ballers = max(0, ballers)
        if ballers == them:
            them += 1
    gs.adjust(energy=-20, hygiene=-15)
    finish_game(gs, ballers, them, you_played=True)
    gs.advance()


# ---- a full game you can watch -----------------------------------------------------
BALLERS_ROSTER = ["Big Mike Hardwick", "Sammy 'The Bat' Long", "Rod Johnson Jr.", "Peter Gripp", "Lance Throbbins",
                  "Willy Swingman", "Dick Bigsby", "Chuck Wood", "Nate Nutley"]
OPP_ROSTER = ["#2 Lopez", "#7 Fisher", "#11 Grant", "#14 Okafor", "#21 Kim", "#23 Silva", "#30 Brown",
              "#33 Novak", "#44 Reyes"]
PLAY_ODDS = [("strikeout", 0.22), ("groundout", 0.20), ("flyout", 0.19), ("walk", 0.08), ("single", 0.17),
             ("double", 0.075), ("triple", 0.015), ("homer", 0.05)]
CALLS = {
    "strikeout": ["{b} swings through strike three!", "{b} goes down looking. Ouch.", "Struck him out! {b} sits down."],
    "groundout": ["{b} grounds it to short... out at first.", "Weak grounder by {b}. Easy out."],
    "flyout": ["{b} lifts a lazy fly ball... caught.", "High fly from {b}... and it's caught at the wall!"],
    "walk": ["Ball four. {b} takes a walk.", "{b} draws a walk. Patient at-bat."],
    "single": ["{b} slaps a single into left!", "Base hit up the middle for {b}!"],
    "double": ["{b} rips one into the gap! Standing double!", "Off the wall! {b} cruises into second."],
    "triple": ["{b} races around to third! A TRIPLE!"],
    "homer": ["CRACK! {b} sends one DEEP... GONE! HOME RUN!", "{b} crushes it! That ball is in Scrotum City!"],
    "double_play": ["{b} hits into a double play! Two down on one swing."],
}


@dataclass
class Play:
    kind: str
    text: str
    runs: int
    batter: str
    bases_before: list
    bases_after: list
    batting: str            # "ballers" or "opp"


@dataclass
class GameSim:
    opp: str
    innings: int = 6
    inning: int = 1
    top: bool = True               # visitors bat in the top; the Ballers are home
    outs: int = 0
    bases: list = field(default_factory=lambda: [False, False, False])
    score: dict = field(default_factory=lambda: {"ballers": 0, "opp": 0})
    line: dict = field(default_factory=lambda: {"ballers": [], "opp": []})
    order: dict = field(default_factory=lambda: {"ballers": 0, "opp": 0})
    over: bool = False
    boost: float = 0.0             # the Ballers hit a bit better when the town's star is famous
    last_text: str = ""

    @property
    def batting(self) -> str:
        return "opp" if self.top else "ballers"

    def _pick(self, rng) -> str:
        odds = list(PLAY_ODDS)
        if self.batting == "ballers" and self.boost:
            odds = [(k, p * (1 + self.boost) if k in ("single", "double", "homer") else p) for k, p in odds]
        total = sum(p for _, p in odds)
        r = rng.random() * total
        for k, p in odds:
            r -= p
            if r <= 0:
                return k
        return odds[-1][0]

    def next_play(self, rng) -> Play:
        team = self.batting
        if len(self.line[team]) < self.inning:
            self.line[team].append(0)
        roster = BALLERS_ROSTER if team == "ballers" else OPP_ROSTER
        batter = roster[self.order[team] % len(roster)]
        self.order[team] += 1
        before = list(self.bases)
        kind = self._pick(rng)
        runs = 0
        b = self.bases
        if kind == "groundout" and b[0] and self.outs < 2 and rng.random() < 0.35:
            kind = "double_play"
        if kind in ("strikeout", "flyout"):
            self.outs += 1
        elif kind == "groundout":
            self.outs += 1
            if self.outs < 3 and b[2] and rng.random() < 0.4:      # runner scores on the grounder
                b[2], runs = False, 1
        elif kind == "double_play":
            self.outs += 2
            b[0] = False
        elif kind == "walk":
            if b[0] and b[1] and b[2]:
                runs = 1
            elif b[0] and b[1]:
                b[2] = True
            elif b[0]:
                b[1] = True
            b[0] = True
        else:
            n = {"single": 1, "double": 2, "triple": 3, "homer": 4}[kind]
            new = [False, False, False]
            for i in range(2, -1, -1):
                if b[i]:
                    if i + n >= 3:
                        runs += 1
                    else:
                        new[i + n] = True
            if n == 4:
                runs += 1
            else:
                new[n - 1] = True
            self.bases[:] = new
        self.outs = min(self.outs, 3)
        self.score[team] += runs
        self.line[team][-1] += runs
        text = rng.choice(CALLS[kind]).format(b=batter)
        if runs and kind != "homer":
            text += f" {runs} run{'s' * (runs > 1)} score{'s' * (runs == 1)}!"
        elif kind == "homer" and runs > 1:
            text += f" That's {runs} runs!"
        play = Play(kind, text, runs, batter, before, list(self.bases), team)
        self.last_text = text
        if self.outs >= 3:
            self._end_half()
        return play

    def _end_half(self) -> None:
        self.outs, self.bases = 0, [False, False, False]
        if self.top:
            if self.inning >= self.innings and self.score["ballers"] > self.score["opp"]:
                self.over = True          # home team already winning: no need for the bottom half
                return
            self.top = False
        else:
            if self.inning >= self.innings and self.score["ballers"] != self.score["opp"]:
                self.over = True
                return
            if self.inning >= 12:          # long enough. Sudden death coin flip, Genitopia rules.
                self.score["ballers"] += 1
                self.over = True
                return
            self.inning += 1
            self.top = True

    def half_label(self) -> str:
        n = self.inning
        suffix = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
        return f"{'Top' if self.top else 'Bottom'} {n}{suffix}"

    def sim_to_end(self, rng) -> None:
        while not self.over:
            self.next_play(rng)


def new_watch(gs) -> GameSim:
    return GameSim(opponent(gs), boost=gs.fame / 60)


def finish_watched(gs, sim: GameSim, where: str) -> None:
    b, t = sim.score["ballers"], sim.score["opp"]
    gs.adjust(mood=10 if b > t else -4)
    if where == "stadium":
        gs.adjust(fullness=10)
    finish_game(gs, b, t, you_played=False)
    gs.advance()
