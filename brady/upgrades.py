"""House upgrades sold at Screw & Nail hardware."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Upgrade:
    key: str
    name: str
    price: int
    blurb: str


UPGRADES = {
    "bed": Upgrade("bed", "Luxury king bed", 200, "Sleep restores more health & mood"),
    "shower": Upgrade("shower", "Rain shower", 150, "Showers give a mood boost"),
    "kitchen": Upgrade("kitchen", "Chef's kitchen", 160, "Cook cheap, big meals at home"),
    "tv": Upgrade("tv", "Giant TV", 180, "Watch TV & Ballers games at home"),
    "gym": Upgrade("gym", "Home gym", 220, "Work out for permanent charm"),
    "hottub": Upgrade("hottub", "Hot tub", 300, "Huge relaxation; dates love it"),
    "nursery": Upgrade("nursery", "Dreamy nursery", 140, "Baby stays happy in the crib"),
}


# outside the house: bought at Screw & Nail too, painted onto your home in town
EXTERIOR = {
    "paint": Upgrade("paint", "Fresh paint & shutters", 250, "Pastel siding, navy shutters · +2 charm"),
    "garden": Upgrade("garden", "Garden & hedges", 180, "Hedges, shrubs, flowers · +mood every morning"),
    "fence": Upgrade("fence", "White picket fence", 220, "The American dream · +2 charm"),
    "patio": Upgrade("patio", "Patio & porch swing", 300, "Backyard swing · +relationship with your partner"),
    "solar": Upgrade("solar", "Solar panels", 900, "Utilities bill cut in half"),
    "garage": Upgrade("garage", "Garage", 1200, "Park inside · car insurance 25% cheaper"),
    "pool": Upgrade("pool", "Backyard pool", 1500, "Swim laps: +fitness, +mood"),
}
HOME_RECT = (200, 300, 360, 320)
POOL = (230, 110, 210, 120)
SWING = (480, 170, 70, 50)
GARAGE = (572, 470, 118, 150)
FENCE = [(186, 696, 130, 10), (444, 696, 130, 10), (186, 626, 10, 76), (564, 626, 10, 76)]


def get(key: str) -> Upgrade:
    return UPGRADES.get(key) or EXTERIOR[key]


def interior_count(gs) -> int:
    return sum(1 for k in gs.upgrades if k in UPGRADES)


def exterior_owned(gs) -> tuple:
    return tuple(k for k in EXTERIOR if k in gs.upgrades)


def curb_appeal(gs) -> int:
    return 2 * ("paint" in gs.upgrades) + 2 * ("fence" in gs.upgrades)


def exterior_solids(gs) -> list:
    out = []
    if "pool" in gs.upgrades:
        out.append(POOL)
    if "garage" in gs.upgrades:
        out.append(GARAGE)
    if "fence" in gs.upgrades:
        out += FENCE
    return out


def exterior_day(gs) -> None:
    if "garden" in gs.upgrades:
        gs.adjust(mood=3)
        if gs.rng.random() < 0.15:
            gs.say("Granny Muffin stops to admire your garden. \"Those hedges! Who's your topiary guy?\"")


def buy(gs, key: str) -> str | None:
    u = get(key)
    if key in gs.upgrades:
        return "You already own that."
    if gs.money < u.price:
        return f"The {u.name.lower()} costs ${u.price}."
    gs.money -= u.price
    gs.upgrades.append(key)
    gs.adjust(mood=12)
    if key in EXTERIOR:
        gs.say(f"Mandy's crew installs your {u.name.lower()}. The neighbors are SO jealous.")
    else:
        gs.say(f"Mandy delivers your {u.name.lower()}! Home sweet home. (Utilities go up a little.)")
    return None


# ---- things you can do with them at home ---------------------------------------
def cook(gs) -> str | None:
    if gs.utilities_off:
        return "The power is off. Pay your utilities bill."
    if gs.money < 4:
        return "Groceries cost $4."
    gs.money -= 4
    gs.adjust(fullness=45, mood=6, health=3)
    gs.fat = max(0, gs.fat - 1)
    dish = gs.rng.choice(["garlic pasta", "a stir-fry", "tacos from scratch", "a fancy omelette"])
    gs.say(f"You cook {dish} in your shiny kitchen. Chef's kiss.")
    if gs.craving and gs.is_carrier:
        gs.say(f"...and you whip up {gs.craving} on the side. Craving: satisfied.")
        gs.craving = None
        gs.adjust(mood=15)
    gs.advance()
    return None


def watch_tv(gs) -> str | None:
    if gs.utilities_off:
        return "The power is off. Pay your utilities bill."
    from .baseball import is_game_day
    if is_game_day(gs) and gs.slot == 2:
        gs.say("You watch the Ballers game on the big screen and yell at the umpire.")
        gs.adjust(mood=14)
    else:
        show = gs.rng.choice(["a trashy dating show", "a nature documentary about bonobos",
                              "a cooking competition", "Genitopia local news"])
        gs.say(f"You binge {show}. Brain off. Bliss.")
        gs.adjust(mood=10, energy=4)
    gs.advance()
    return None


def workout(gs) -> str | None:
    if gs.energy < 20:
        return "Too tired to work out."
    gs.adjust(energy=-18, hygiene=-20, mood=8, health=4)
    gs.fitness = min(20, gs.fitness + 2)
    gs.exercise(7, 5)
    gs.say(f"You crush a workout. Looking good! (Fitness {gs.fitness}/20 adds to charm)")
    from .traits import train
    train(gs, "power", 2)
    gs.advance()
    return None


def hot_tub(gs) -> str | None:
    if gs.utilities_off:
        return "The power is off. Pay your utilities bill."
    gs.adjust(mood=20, energy=10, hygiene=5)
    gs.say("You sink into the hot tub. Every muscle melts.")
    gs.advance()
    return None


def swim(gs) -> str | None:
    if "pool" not in gs.upgrades:
        return "You don't have a pool."
    if gs.energy < 12:
        return "Too tired to swim."
    gs.adjust(energy=-12, mood=15, hygiene=5, hydration=-5)
    gs.fitness = min(20, gs.fitness + 1)
    gs.exercise(4, 4)
    from .relationships import bump, current, quality_time
    who = current(gs) if gs.living_together else None
    extra = ""
    if who and gs.slot >= 2:
        bump(gs, 6)
        quality_time(gs)
        extra = f" {who.name} jumps in too. Moonlight swim!"
    gs.say("You swim laps in your own backyard pool. Living the dream." + extra)
    from .traits import train
    train(gs, "athletic", 2)
    train(gs, "speed", 1)
    gs.advance()
    return None


def porch_swing(gs) -> str | None:
    if "patio" not in gs.upgrades:
        return "You don't have a porch swing."
    from .relationships import bump, current, fulfill, quality_time
    who = current(gs) if gs.living_together else None
    gs.adjust(mood=8, energy=6)
    if who:
        bump(gs, 8)
        quality_time(gs)
        fulfill(gs, "talk")
        gs.say(f"You and {who.name} rock on the porch swing and watch the sky change color. Perfect.")
    else:
        gs.say("You rock on the porch swing with a cold drink. Peaceful.")
    gs.advance()
    return None
