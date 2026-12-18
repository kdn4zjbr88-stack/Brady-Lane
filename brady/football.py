"""Football in Genitopia: the college GU Fighting Sperm (Saturdays) and the pro Genitopia Tight Ends (Sundays)."""
from __future__ import annotations

from dataclasses import dataclass, field

TEAMS = {
    "college": {"name": "GU Fighting Sperm", "short": "Sperm", "day": "Saturday",
                "opponents": ["Scrotum State", "Labia Tech", "Pubeville A&M", "Shaft U", "Nippleton College"],
                "colors": ((235, 235, 240), (60, 110, 200))},
    "pro": {"name": "Genitopia Tight Ends", "short": "Tight Ends", "day": "Sunday",
            "opponents": ["Nippleton Nighthawks", "Cervix City Comets", "Prostate Pirates", "Clitoria Cougars",
                          "Testes Titans"],
            "colors": ((40, 40, 50), (230, 80, 140))},
}
TICKET = 15
GAME_SLOT = 1                 # games kick off in the afternoon
PRO_PAY = 250
KICKS_PER_GAME = 4


def todays_league(gs) -> str | None:
    for key, t in TEAMS.items():
        if gs.weekday == t["day"]:
            return key
    return None


def game_on(gs) -> str | None:
    """The league playing right now (afternoon of game day), if any, and not already played today."""
    lg = todays_league(gs)
    if lg and gs.slot == GAME_SLOT and gs.football_played_day != gs.day:
        return lg
    return None


def opponent(gs, league: str) -> str:
    opps = TEAMS[league]["opponents"]
    return opps[(gs.day // 7) % len(opps)]


def next_game_day(gs, league: str) -> int:
    from .model import WEEKDAYS
    target = WEEKDAYS.index(TEAMS[league]["day"])
    d = gs.day
    if (d - 1) % 7 == target and gs.slot <= GAME_SLOT and gs.football_played_day != d:
        return d
    d += 1
    while (d - 1) % 7 != target:
        d += 1
    return d


def record(gs, league: str) -> str:
    w, l = gs.football_record[league]
    return f"{w}-{l}"


# ---- a game you can watch -------------------------------------------------------------
DRIVE_ODDS = [("touchdown", 0.28), ("field goal", 0.2), ("punt", 0.37), ("turnover", 0.15)]
CALLS = {
    "touchdown": ["{t} march {y} yards. TOUCHDOWN!", "A {y}-yard bomb down the sideline... TOUCHDOWN {t}!",
                  "{t} punch it in from the 1. TOUCHDOWN!"],
    "field goal": ["{t} stall out but kick a {k}-yard field goal. It's good!", "Field goal {t}, from {k} yards."],
    "punt": ["{t} go three-and-out. Punt.", "{t} drive to midfield, then punt it away."],
    "turnover": ["INTERCEPTED! {t} throw it right to the defense.", "FUMBLE! {t} cough it up."],
}


@dataclass
class Drive:
    team: str            # "home" or "away"
    kind: str
    yards: int
    start: int           # yard line the drive starts at (0-100 toward the opponent's end zone)
    points: int
    text: str


@dataclass
class FootballSim:
    league: str
    opp: str
    drives_per_team: int = 6
    quarter: int = 1
    drive_no: int = 0
    score: dict = field(default_factory=lambda: {"home": 0, "away": 0})
    over: bool = False
    boost: float = 0.0

    @property
    def total_drives(self) -> int:
        return self.drives_per_team * 2

    def next_drive(self, rng) -> Drive:
        team = "away" if self.drive_no % 2 == 0 else "home"
        odds = list(DRIVE_ODDS)
        if team == "home" and self.boost:
            odds = [(k, p * (1 + self.boost) if k == "touchdown" else p) for k, p in odds]
        r = rng.random() * sum(p for _, p in odds)
        kind = odds[-1][0]
        for k, p in odds:
            r -= p
            if r <= 0:
                kind = k
                break
        start = rng.randint(15, 35)
        if kind == "touchdown":
            yards, pts = 100 - start, 7
        elif kind == "field goal":
            yards, pts = rng.randint(40, 60), 3
        elif kind == "punt":
            yards, pts = rng.randint(5, 35), 0
        else:
            yards, pts = rng.randint(0, 30), 0
        name = TEAMS[self.league]["short"] if team == "home" else self.opp.split()[-1]
        k = 100 - (start + yards) + 17
        text = rng.choice(CALLS[kind]).format(t=f"The {name}", y=yards, k=k)
        self.score[team] += pts
        self.drive_no += 1
        self.quarter = min(4, 1 + self.drive_no * 4 // self.total_drives)
        if self.drive_no >= self.total_drives:
            if self.score["home"] == self.score["away"]:
                self.drives_per_team += 1          # overtime
            else:
                self.over = True
        if self.drive_no > 20:
            self.score["home"] += 3                 # sudden-death FG, Genitopia rules
            self.over = True
        return Drive(team, kind, yards, start, pts, text)

    def sim_to_end(self, rng) -> None:
        while not self.over:
            self.next_drive(rng)


def new_sim(gs, league: str) -> FootballSim:
    return FootballSim(league, opponent(gs, league), boost=gs.fame / 80)


def finish_game(gs, league: str, home: int, away: int, played: bool) -> None:
    gs.football_played_day = gs.day
    rec = gs.football_record[league]
    won = home > away
    rec[0 if won else 1] += 1
    team = TEAMS[league]["name"]
    opp = opponent(gs, league)
    gs.football_last[league] = f"{'beat' if won else 'lost to'} {opp} {home}-{away}"
    gs.say(f"FINAL: {team} {home}, {opp} {away}. Record {record(gs, league)}.")
    gs.adjust(mood=10 if won else -4)
    if played:
        gs.fame = min(30, gs.fame + (3 if won else 1))
        if league == "pro":
            gs.money += PRO_PAY
            gs.say(f"Game check from the Tight Ends: ${PRO_PAY}.")
    from .casino import settle_football_bets
    settle_football_bets(gs, league, home, away)
    if league == "pro":
        from .stocks import team_result
        team_result(gs, "TEND", won)


# ---- kicking ---------------------------------------------------------------------------
def kick_result(aim: float, power: float, distance: int) -> bool:
    """aim: -1..1 (0 = dead centre); power: 0..1. Longer kicks need more power and better aim."""
    need_power = 0.35 + (distance - 20) / 60
    window = max(0.12, 0.42 - (distance - 20) / 120)
    return abs(aim) <= window and power >= need_power


def kick_distances(rng) -> list[int]:
    return sorted(rng.randint(22, 52) for _ in range(KICKS_PER_GAME))


def walk_on(gs) -> str | None:
    if gs.football_role:
        return "You're already on a team."
    if not (gs.major or gs.degrees):
        return "Coach Bubba: \"Only GU students can walk on. Enroll at the university first!\""
    from .traits import bonus
    if gs.fb_tryout_day == gs.day:
        return "Coach Bubba: \"You already tried out today. Come back tomorrow.\""
    gs.fb_tryout_day = gs.day
    if gs.rng.random() > 0.45 + bonus(gs, "athletic") * 0.8 + bonus(gs, "power") * 0.3:
        gs.say("Coach Bubba watches you kick. \"...Not yet. Work on that leg and come back tomorrow.\"")
        return None
    gs.football_role = "college"
    gs.say("You walk on to the GU Fighting Sperm as their new kicker! Games are Saturday afternoons.")
    return None


def tryout(gs) -> str | None:
    if gs.football_role == "pro":
        return "You're already a Tight End."
    from .traits import get
    need = 4 - (get(gs, "athletic") - 5) // 2           # natural athletes get noticed sooner
    if gs.fg_made < need:
        return f"Coach Bubba: \"Make {need} college field goals first. You've made {gs.fg_made}.\""
    gs.football_role = "pro"
    gs.say("You made the Genitopia Tight Ends! Pro kicker, Sunday afternoons, $250 a game.")
    gs.adjust(mood=25)
    gs.fame = min(30, gs.fame + 5)
    return None


def play_result(gs, league: str, made: int, attempts: int) -> tuple[int, int]:
    """Your kicks plus a simulated rest of the game."""
    sim = new_sim(gs, league)
    sim.sim_to_end(gs.rng)
    home, away = sim.score["home"] + made * 3, sim.score["away"]
    if home == away:
        home += 3 if made else 0
        away += 0 if made else 3
    gs.fg_made += made
    gs.adjust(energy=-15)
    gs.say(f"You went {made} for {attempts} on field goals.")
    return home, away
