"""Groceries, home cooking and fishing (catch it, keep it in your cooler, cook it for dinner)."""
from __future__ import annotations

from dataclasses import dataclass

ROD_PRICE = 35
BAIT_PRICE = 5
BAIT_PACK = 6
COOLER_SIZE = 10
FISH_KEEPS_DAYS = 3


@dataclass(frozen=True)
class Grocery:
    key: str
    name: str
    price: int
    portions: int
    blurb: str


GROCERIES = {
    "kit": Grocery("kit", "Healthy meal kit x3", 15, 3, "Cook at home · +40 fullness, +Health"),
    "pizza": Grocery("pizza", "Frozen pizzas x2", 9, 2, "Heat at home · +35 fullness · junk food"),
    "lemon": Grocery("lemon", "Lemon & herbs x2", 4, 2, "Makes a fish dinner extra tasty"),
    "water": Grocery("water", "Bottled water x4", 4, 4, "Drink at home · +Hydration"),
    "craving": Grocery("craving", "Craving fixings", 10, 1, "Pickles, ice cream, the weird stuff"),
}


@dataclass(frozen=True)
class Fish:
    name: str
    weight: int             # how common
    fullness: int
    price: int              # per fish at the market's fish counter
    fight: float            # how hard it is to reel in (1 = normal)
    lbs: tuple
    color: tuple
    dish: str


FISH = {
    "Sunfish": Fish("Sunfish", 30, 20, 5, 0.7, (0.5, 1.5), (230, 180, 80), "pan-fried sunfish"),
    "Bass": Fish("Bass", 24, 30, 9, 1.0, (1.5, 5.0), (110, 140, 80), "blackened bass"),
    "Catfish": Fish("Catfish", 18, 35, 11, 1.1, (2.0, 9.0), (130, 115, 95), "Southern fried catfish"),
    "Trout": Fish("Trout", 14, 30, 13, 1.25, (1.0, 4.0), (200, 150, 170), "lemon-butter trout"),
    "Salmon": Fish("Salmon", 8, 45, 22, 1.5, (4.0, 12.0), (230, 130, 110), "a grilled salmon fillet"),
    "Swordfish": Fish("Swordfish", 3, 60, 48, 2.0, (40.0, 120.0), (90, 120, 170), "swordfish steaks"),
}
JUNK = ["an old boot", "a soggy phone", "a tangle of seaweed", "somebody's lost bikini top"]


# ---- shopping -------------------------------------------------------------------------
def buy(gs, key: str) -> str | None:
    g = GROCERIES[key]
    if gs.money < g.price:
        return f"{g.name} costs ${g.price}."
    gs.money -= g.price
    gs.pantry[key] = gs.pantry.get(key, 0) + g.portions
    gs.say(f"You bought {g.name.lower()} at Meat & Two Veg (${g.price}).")
    return None


def buy_rod(gs) -> str | None:
    if gs.has_rod:
        return "You already have a fishing rod."
    if gs.money < ROD_PRICE:
        return f"A rod costs ${ROD_PRICE}."
    gs.money -= ROD_PRICE
    gs.has_rod = True
    gs.bait += 2
    gs.say(f"You bought a fishing rod (${ROD_PRICE}). Old Salty throws in 2 worms for free.")
    return None


def buy_bait(gs) -> str | None:
    if gs.money < BAIT_PRICE:
        return f"Bait is ${BAIT_PRICE}."
    gs.money -= BAIT_PRICE
    gs.bait += BAIT_PACK
    gs.say(f"A tub of {BAIT_PACK} wriggly worms (${BAIT_PRICE}).")
    return None


def can_fish(gs) -> str | None:
    if not gs.has_rod:
        return "You need a fishing rod. The bait shack sells them."
    if gs.bait <= 0:
        return "You're out of bait."
    if gs.energy < 10:
        return "Too tired to fish."
    if len(gs.fish) >= COOLER_SIZE:
        return "Your cooler is full. Cook or sell some fish first."
    return None


# ---- fishing --------------------------------------------------------------------------
def roll_catch(gs, rng) -> tuple[str, float] | None:
    """What bites: (species, pounds), or None for junk."""
    if rng.random() < 0.08:
        return None
    pool = dict((k, f.weight) for k, f in FISH.items())
    if gs.slot >= 2:                     # catfish love the dark, sunfish go to bed
        pool["Catfish"] *= 2
        pool["Sunfish"] //= 2
    if gs.raining:
        pool["Trout"] *= 2
    total = sum(pool.values())
    roll = rng.uniform(0, total)
    for k, w in pool.items():
        roll -= w
        if roll <= 0:
            lo, hi = FISH[k].lbs
            return k, round(rng.uniform(lo, hi), 1)
    return "Sunfish", 1.0


def keep(gs, species: str, lbs: float) -> None:
    gs.fish.append([species, lbs, gs.day])
    gs.fish_caught += 1
    gs.adjust(mood=4)
    gs.say(f"You caught a {lbs} lb {species}! Into the cooler it goes.")


def end_trip(gs, caught: int, baits_used: int) -> None:
    gs.adjust(energy=-8, mood=4)
    from .traits import train
    train(gs, "eye", 1)
    if caught:
        gs.say(f"A good day on the pier: {caught} fish. Cook them at home for dinner, or sell them.")
    elif baits_used:
        gs.say("Nothing biting today. Peaceful, though.")
    gs.advance()


def new_day(gs) -> None:
    fresh = [f for f in gs.fish if gs.day - f[2] < FISH_KEEPS_DAYS]
    spoiled = len(gs.fish) - len(fresh)
    if spoiled:
        gs.say(f"Your cooler STINKS. {spoiled} fish went bad and had to be tossed. Cook them sooner!")
    gs.fish = fresh


def sell_fish(gs) -> str | None:
    if not gs.fish:
        return "Your cooler is empty."
    total = sum(FISH[f[0]].price + int(f[1]) for f in gs.fish)
    n = len(gs.fish)
    gs.fish = []
    gs.money += total
    gs.say(f"The fish counter buys your {n} fish for ${total}. \"Fresh! Love it.\"")
    return None


# ---- cooking at home ------------------------------------------------------------------
def _kitchen_ok(gs) -> str | None:
    if gs.utilities_off:
        return "The power is off. Pay your utilities bill to cook."
    return None


def _dinner_bonus(gs) -> str:
    """Cooking in the evening is dinner, and dinner with your live-in partner is the best."""
    if gs.slot != 2:
        return ""
    from .relationships import current
    who = current(gs) if gs.living_together else None
    if who:
        gs.adjust(mood=8)
        from .relationships import bump, fulfill, quality_time
        bump(gs, 4)
        quality_time(gs)
        fulfill(gs, "dinner")
        return f" You and {who.name} eat dinner together at home. Cozy."
    gs.adjust(mood=3)
    return " Dinner at home. Very grown up."


def cook_pantry(gs, key: str, pro: bool = False) -> str | None:
    err = _kitchen_ok(gs)
    if err:
        return err
    if gs.pantry.get(key, 0) <= 0:
        return f"You don't have any {GROCERIES[key].name.split(' x')[0].lower()}. Shop at Meat & Two Veg."
    gs.pantry[key] -= 1
    bonus = 4 if pro else 0
    if key == "kit":
        dish = gs.rng.choice(["veggie stir-fry", "chicken & rice", "a big salad bowl", "turkey chili", "pasta primavera"])
        gs.adjust(fullness=40, health=4, mood=4 + bonus, hydration=5)
        gs.fat = max(0, gs.fat - 1)
        msg = f"You cook {dish} from your meal kit."
    elif key == "pizza":
        gs.adjust(fullness=35, mood=6 + bonus)
        gs.eat_junk(4)
        msg = "Frozen pizza, straight from the oven. Burnt the roof of your mouth. Worth it."
    elif key == "water":
        gs.adjust(hydration=35)
        gs.say("You chug a cold bottle of water.")
        return None
    else:  # craving fixings
        gs.adjust(fullness=20, mood=6)
        if gs.craving:
            who = "you" if gs.is_carrier else (gs.conception.partner if gs.conception else "you")
            msg = f"You whip up {gs.craving} for {who}. Craving: satisfied."
            gs.craving = None
            gs.adjust(mood=12)
        else:
            msg = "Pickles dipped in ice cream. Nobody's even pregnant. Interesting choice."
    gs.say(msg + _dinner_bonus(gs))
    gs.advance()
    return None


def cook_fish(gs, species: str, pro: bool = False) -> str | None:
    err = _kitchen_ok(gs)
    if err:
        return err
    entry = next((f for f in gs.fish if f[0] == species), None)
    if not entry:
        return f"You don't have any {species} in your cooler."
    gs.fish.remove(entry)
    f = FISH[species]
    big = min(25, int(entry[1] * 2))
    gs.adjust(fullness=f.fullness + big // 2, health=5, mood=6 + (4 if pro else 0))
    gs.fat = max(0, gs.fat - 1)
    extra = ""
    if gs.pantry.get("lemon", 0) > 0:
        gs.pantry["lemon"] -= 1
        gs.adjust(mood=6, health=2)
        extra = " A squeeze of lemon and fresh herbs: restaurant quality."
    gs.say(f"You cook the {entry[1]} lb {species} you caught: {f.dish}.{extra}" + _dinner_bonus(gs))
    gs.advance()
    return None


def fish_summary(gs) -> dict:
    out: dict = {}
    for name, lbs, day in gs.fish:
        out[name] = out.get(name, 0) + 1
    return out
