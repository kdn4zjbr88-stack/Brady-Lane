"""Getting drunk: liquid courage, a blurry wobbly screen, hangovers and (if you overdo it) blackouts."""
from __future__ import annotations

PER_SLOT = 14              # how fast you sober up each time slot
BLACKOUT = 100


def level_name(d: float) -> str:
    return "" if d < 15 else "Tipsy" if d < 40 else "Drunk" if d < 70 else "Wasted"


def drink(gs, amount: int, what: str) -> None:
    gs.drunk = min(110, gs.drunk + amount)
    name = level_name(gs.drunk)
    if gs.drunk >= BLACKOUT:
        _blackout(gs)
    elif name == "Drunk" and gs.drunk - amount < 40:
        gs.say(f"{what} Whoa. The room is spinning a little. You're drunk.")
    elif name == "Wasted" and gs.drunk - amount < 70:
        gs.say(f"{what} You are WASTED. Maybe switch to water?")
    else:
        gs.say(what)


def _blackout(gs) -> None:
    lost = min(gs.money, gs.rng.randint(10, 60))
    gs.money -= lost
    gs.say(f"Everything goes black... You wake up on your couch the next morning with a pounding head, "
           f"a traffic cone and ${lost} less. What happened?!")
    gs.blackout = True
    gs.advance(4 - gs.slot)
    gs.drunk = 30
    gs.hangover = True
    gs.adjust(health=-10, mood=-10, hygiene=-25, hydration=-30)


def tick(gs) -> None:
    """Called every time slot."""
    if gs.drunk > 0:
        gs.drunk = max(0.0, gs.drunk - PER_SLOT)
        gs.adjust(hydration=-3)


def new_day(gs) -> None:
    if gs.drunk >= 35 and not gs.hangover:
        gs.hangover = True
    if gs.hangover:
        gs.adjust(mood=-10, energy=-15, hydration=-10)
        gs.say("HANGOVER. Your head is pounding and the sun is personally attacking you. Drink water.")
        gs.hangover = False


def charm_bonus(gs) -> int:
    """A little liquid courage, then you just get sloppy."""
    d = gs.drunk
    return 4 if 15 <= d < 50 else -6 if d >= 75 else 0
