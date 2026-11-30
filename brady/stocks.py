"""The Genitopia Exchange: shares in the town's own companies, prices that rise and fall."""
from __future__ import annotations

import math

# symbol: (company, starting price, volatility per time slot, drift per slot)
STOCKS = {
    "BEAN": ("Bean's Diner", 42.0, 0.020, 0.0008),
    "VELV": ("Club Velvet", 65.0, 0.035, 0.0005),
    "SPRK": ("Spark (dating app)", 120.0, 0.050, 0.0012),
    "BALL": ("Genitopia Ballers", 30.0, 0.030, 0.0),
    "TEND": ("Genitopia Tight Ends", 55.0, 0.030, 0.0),
    "BIGB": ("Big Balls Casino", 88.0, 0.025, 0.0010),
    "WRAP": ("Wrap-It Condoms Inc", 24.0, 0.018, 0.0010),
    "SCRW": ("Screw & Nail", 18.0, 0.022, 0.0004),
    "GENH": ("Genitopia General", 150.0, 0.012, 0.0006),
}
NEWS = [
    ("BEAN", 0.15, "Bean's Diner opens a second location!"),
    ("BEAN", -0.18, "Health inspector finds a pickle in the milkshake machine at Bean's."),
    ("VELV", 0.20, "Club Velvet named 'hottest club in the county'."),
    ("VELV", -0.22, "Club Velvet fined for a foam party that got out of hand."),
    ("SPRK", 0.28, "Spark's new 'Super Like' feature goes viral."),
    ("SPRK", -0.30, "Spark data leak: everyone's bios were public. Wait, they always were."),
    ("BIGB", 0.12, "Big Balls Casino reports record profits. The house always wins."),
    ("BIGB", -0.15, "A gambler beats the casino at blackjack 40 times in a row."),
    ("WRAP", 0.16, "Wrap-It Condoms signs a deal with Genitopia General."),
    ("WRAP", -0.10, "Wrap-It recalls a batch of glow-in-the-dark condoms. They didn't glow."),
    ("SCRW", 0.14, "Everyone in Genitopia wants a hot tub. Screw & Nail sells out."),
    ("GENH", 0.08, "Genitopia General opens a new maternity wing."),
    ("GENH", -0.07, "Genitopia General's coffee machine breaks. Morale plummets."),
]


def init_market(gs) -> None:
    for sym, (_, price, _, _) in STOCKS.items():
        gs.prices[sym] = price
        gs.price_history[sym] = [price]


def _move(gs, sym: str, pct: float) -> None:
    gs.prices[sym] = max(1.0, round(gs.prices[sym] * (1 + pct), 2))


def tick(gs) -> None:
    """Every time slot: a random walk, nudged by drift and any insider tip."""
    for sym, (_, _, vol, drift) in STOCKS.items():
        bias = 0.012 if sym == gs.tip else 0.0
        _move(gs, sym, drift + bias + gs.rng.gauss(0, vol))
        hist = gs.price_history.setdefault(sym, [])
        hist.append(gs.prices[sym])
        del hist[:-40]
    if gs.slot == 3:            # overnight: the tip has played out
        gs.tip = ""
    if gs.rng.random() < 0.1:
        sym, pct, headline = gs.rng.choice(NEWS)
        _move(gs, sym, pct)
        line = f"MARKET NEWS: {headline} {sym} {'+' if pct > 0 else ''}{int(pct * 100)}%"
        gs.news.append(line)
        del gs.news[:-6]
        if gs.portfolio.get(sym):
            gs.say(line)


def team_result(gs, sym: str, won: bool) -> None:
    _move(gs, sym, 0.06 if won else -0.05)


def change_pct(gs, sym: str) -> float:
    hist = gs.price_history.get(sym, [])
    if len(hist) < 5:
        return 0.0
    prev = hist[-5]                           # about a day ago
    return (gs.prices[sym] - prev) / prev


def buy(gs, sym: str, shares: int) -> str | None:
    cost = round(gs.prices[sym] * shares, 2)
    if shares <= 0:
        return "Buy at least one share."
    if gs.money < cost:
        return f"{shares} share{'s' * (shares > 1)} of {sym} cost ${cost:.0f}. You have ${gs.money}."
    gs.money -= math.ceil(cost)
    gs.portfolio[sym] = gs.portfolio.get(sym, 0) + shares
    gs.cost_basis[sym] = gs.cost_basis.get(sym, 0) + math.ceil(cost)
    gs.say(f"Bought {shares} {sym} at ${gs.prices[sym]:.2f}.")
    return None


def sell(gs, sym: str, shares: int | None = None) -> str | None:
    owned = gs.portfolio.get(sym, 0)
    if owned <= 0:
        return f"You don't own any {sym}."
    shares = owned if shares is None else min(shares, owned)
    value = int(gs.prices[sym] * shares)
    basis = gs.cost_basis.get(sym, 0) * shares / owned
    gs.money += value
    gs.portfolio[sym] = owned - shares
    gs.cost_basis[sym] = gs.cost_basis.get(sym, 0) - basis
    profit = value - basis
    gs.adjust(mood=max(-10, min(10, int(profit / 20))))
    gs.say(f"Sold {shares} {sym} for ${value} ({'+' if profit >= 0 else '-'}${abs(profit):.0f}).")
    if not gs.portfolio[sym]:
        del gs.portfolio[sym]
        gs.cost_basis.pop(sym, None)
    return None


def give_tip(gs) -> str:
    sym = gs.rng.choice(list(STOCKS))
    gs.tip = sym
    return f"Insider tip from the trading floor: {sym} ({STOCKS[sym][0]}) is about to pop."
