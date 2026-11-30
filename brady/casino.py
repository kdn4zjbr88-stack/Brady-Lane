"""Big Balls Casino: slots, blackjack, roulette and the sportsbook (bets on Ballers games)."""
from __future__ import annotations

from dataclasses import dataclass, field

# ---- slots ---------------------------------------------------------------------------
SYMBOLS = ["cherry", "lemon", "bell", "bar", "peach", "eggplant", "seven"]
WEIGHTS = [26, 22, 16, 14, 10, 8, 4]
TRIPLE_PAYS = {"seven": 50, "eggplant": 25, "peach": 20, "bell": 12, "bar": 10, "cherry": 8, "lemon": 6}
SLOT_BETS = (5, 25)


def spin_slots(gs, bet: int) -> tuple[list[str], int] | str:
    if gs.money < bet:
        return f"You need ${bet} to spin."
    gs.money -= bet
    reels = gs.rng.choices(SYMBOLS, WEIGHTS, k=3)
    win = slot_payout(reels, bet)
    gs.money += win
    gs.casino_net += win - bet
    return reels, win


def slot_payout(reels: list[str], bet: int) -> int:
    if reels[0] == reels[1] == reels[2]:
        return bet * TRIPLE_PAYS[reels[0]]
    cherries = reels.count("cherry")
    if cherries == 2:
        return bet * 3
    if reels[0] == "cherry":
        return bet
    return 0


# ---- blackjack -------------------------------------------------------------------------
RANKS = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]
SUITS = ["hearts", "diamonds", "clubs", "spades"]
BJ_BETS = (10, 25, 50)


def hand_value(hand: list[tuple[str, str]]) -> int:
    total, aces = 0, 0
    for rank, _ in hand:
        if rank == "A":
            aces += 1
            total += 11
        elif rank in ("J", "Q", "K"):
            total += 10
        else:
            total += int(rank)
    while total > 21 and aces:
        total -= 10
        aces -= 1
    return total


@dataclass
class Blackjack:
    bet: int = 10
    deck: list = field(default_factory=list)
    player: list = field(default_factory=list)
    dealer: list = field(default_factory=list)
    state: str = "betting"          # betting / playing / done
    result: str = ""
    payout: int = 0

    def _draw(self, rng):
        if not self.deck:
            self.deck = [(r, s) for r in RANKS for s in SUITS] * 4
            rng.shuffle(self.deck)
        return self.deck.pop()

    def deal(self, gs) -> str | None:
        if gs.money < self.bet:
            return f"You need ${self.bet} to play."
        gs.money -= self.bet
        self.player = [self._draw(gs.rng), self._draw(gs.rng)]
        self.dealer = [self._draw(gs.rng), self._draw(gs.rng)]
        self.state, self.result, self.payout = "playing", "", 0
        if hand_value(self.player) == 21:
            self._settle(gs, natural=True)
        return None

    def hit(self, gs) -> None:
        if self.state != "playing":
            return
        self.player.append(self._draw(gs.rng))
        if hand_value(self.player) > 21:
            self._settle(gs)
        elif hand_value(self.player) == 21:
            self.stand(gs)

    def double(self, gs) -> str | None:
        if self.state != "playing" or len(self.player) != 2:
            return "You can only double on your first two cards."
        if gs.money < self.bet:
            return "Not enough money to double."
        gs.money -= self.bet
        self.bet *= 2
        self.player.append(self._draw(gs.rng))
        if hand_value(self.player) > 21:
            self._settle(gs)
        else:
            self.stand(gs)
        self.bet //= 2
        return None

    def stand(self, gs) -> None:
        if self.state != "playing":
            return
        while hand_value(self.dealer) < 17:
            self.dealer.append(self._draw(gs.rng))
        self._settle(gs)

    def _settle(self, gs, natural=False) -> None:
        p, d = hand_value(self.player), hand_value(self.dealer)
        stake = self.bet
        if p > 21:
            self.result, self.payout = "Bust! The house takes it.", 0
        elif natural and d != 21:
            self.result, self.payout = "BLACKJACK! Pays 3 to 2.", stake + stake * 3 // 2
        elif d > 21:
            self.result, self.payout = "Dealer busts! You win.", stake * 2
        elif p > d:
            self.result, self.payout = "You win!", stake * 2
        elif p == d:
            self.result, self.payout = "Push. Bet returned.", stake
        else:
            self.result, self.payout = "Dealer wins.", 0
        gs.money += self.payout
        gs.casino_net += self.payout - stake
        self.state = "done"


# ---- roulette ----------------------------------------------------------------------------
REDS = {1, 3, 5, 7, 9, 12, 14, 16, 18, 19, 21, 23, 25, 27, 30, 32, 34, 36}
WHEEL = [0, 32, 15, 19, 4, 21, 2, 25, 17, 34, 6, 27, 13, 36, 11, 30, 8, 23, 10, 5, 24, 16, 33, 1, 20, 14, 31, 9,
         22, 18, 29, 7, 28, 12, 35, 3, 26]
ROULETTE_BETS = {  # key: (label, pays x to 1, test)
    "red": ("Red", 1, lambda n: n in REDS),
    "black": ("Black", 1, lambda n: n != 0 and n not in REDS),
    "odd": ("Odd", 1, lambda n: n % 2 == 1),
    "even": ("Even", 1, lambda n: n != 0 and n % 2 == 0),
    "low": ("1-18", 1, lambda n: 1 <= n <= 18),
    "high": ("19-36", 1, lambda n: n >= 19),
    "zero": ("Green 0", 35, lambda n: n == 0),
}
ROULETTE_AMOUNTS = (10, 25, 50)


def color_of(n: int) -> str:
    return "green" if n == 0 else "red" if n in REDS else "black"


def spin_roulette(gs, bet_key: str, amount: int) -> tuple[int, int] | str:
    if gs.money < amount:
        return f"You need ${amount} for that bet."
    gs.money -= amount
    n = gs.rng.choice(WHEEL)
    label, pays, test = ROULETTE_BETS[bet_key]
    win = amount * (pays + 1) if test(n) else 0
    gs.money += win
    gs.casino_net += win - amount
    return n, win


# ---- sportsbook ---------------------------------------------------------------------------
@dataclass
class Bet:
    kind: str          # ballers / opp / over / under
    amount: int
    payout_x: float    # total returned on a win, as a multiple of the stake
    game_day: int
    line: float = 8.5
    sport: str = "baseball"   # baseball / college / pro


SPORTS_AMOUNTS = (10, 25, 50, 100)


def sports_odds(gs) -> dict:
    """Simple lines that shift with the Ballers' record and your fame."""
    w, l = gs.team_wins, gs.team_losses
    edge = (w - l) * 0.05 + gs.fame / 100
    ballers = round(max(1.4, 2.0 - edge), 2)
    opp = round(max(1.4, 2.0 + edge * 0.8), 2)
    return {"ballers": ballers, "opp": opp, "over": 1.9, "under": 1.9}


def place_bet(gs, kind: str, amount: int) -> str | None:
    from .baseball import next_game_day, opponent_on
    if gs.money < amount:
        return f"You need ${amount} for that bet."
    day = next_game_day(gs)
    gs.money -= amount
    x = sports_odds(gs)[kind]
    gs.bets.append(Bet(kind, amount, x, day))
    label = {"ballers": "the Ballers to win", "opp": f"the {opponent_on(day)} to win",
             "over": "over 8.5 total runs", "under": "under 8.5 total runs"}[kind]
    gs.say(f"Sportsbook: ${amount} on {label} (day {day}). Pays ${int(amount * x)} if it hits.")
    return None


def settle_bets(gs, ballers: int, them: int) -> None:
    keep = []
    for b in gs.bets:
        if b.game_day != gs.day or b.sport != "baseball":
            keep.append(b)
            continue
        total = ballers + them
        won = {"ballers": ballers > them, "opp": them > ballers,
               "over": total > b.line, "under": total < b.line}[b.kind]
        if won:
            pay = int(b.amount * b.payout_x)
            gs.money += pay
            gs.casino_net += pay - b.amount
            gs.adjust(mood=10)
            gs.say(f"Your sportsbook bet hit! +${pay}.")
        else:
            gs.casino_net -= b.amount
            gs.adjust(mood=-5)
            gs.say(f"Your ${b.amount} sports bet lost. The house always wins... usually.")
    gs.bets = keep


def place_football_bet(gs, league: str, kind: str, amount: int) -> str | None:
    """kind: 'home' (Genitopia's team) or 'away'."""
    from .football import TEAMS, next_game_day, opponent
    if gs.money < amount:
        return f"You need ${amount} for that bet."
    day = next_game_day(gs, league)
    gs.money -= amount
    gs.bets.append(Bet(kind, amount, 1.9, day, sport=league))
    who = TEAMS[league]["name"] if kind == "home" else opponent(gs, league)
    gs.say(f"Sportsbook: ${amount} on {who} (day {day}). Pays ${int(amount * 1.9)} if they win.")
    return None


def settle_football_bets(gs, league: str, home: int, away: int) -> None:
    keep = []
    for b in gs.bets:
        if b.sport != league or b.game_day != gs.day:
            keep.append(b)
            continue
        won = (home > away) if b.kind == "home" else (away > home)
        if won:
            pay = int(b.amount * b.payout_x)
            gs.money += pay
            gs.casino_net += pay - b.amount
            gs.say(f"Your football bet hit! +${pay}.")
        else:
            gs.casino_net -= b.amount
            gs.say(f"Your ${b.amount} football bet lost.")
    gs.bets = keep
