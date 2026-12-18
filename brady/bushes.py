"""The Bushes: Genitopia's fancy neighborhood. Real-house money: a down payment and a mortgage, or rent with a
deposit. Your grown-up kids move in here too, so you can visit them.

Once you buy or rent here, this house is your home: its front door leads to your (upgraded) home interior, and
your old downtown place goes back to the landlord.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

DOWN_PAYMENT = 0.20
CLOSING_COSTS = 1500
MORTGAGE_WEEKS = 52          # a "30-year" mortgage, Genitopia-compressed
MORTGAGE_INTEREST = 0.35     # total interest over the loan
DEPOSIT_WEEKS = 2            # renting: deposit + first week up front
SELL_FEE = 0.08              # realtor fees when you sell
FORECLOSE_AFTER = 5          # days overdue on the mortgage before the bank takes it back
DOWNTOWN_RENT = 140


@dataclass(frozen=True)
class Lot:
    key: str
    name: str
    price: int
    rent: int                # per week
    tax: int                 # property tax + HOA per week, owners only
    rect: tuple              # where the house stands in The Bushes
    wall: tuple
    roof: tuple
    door: str                # "bottom" (north side of the street) or "top" (south side)
    blurb: str


LOTS = [
    Lot("willow", "Willow Cottage", 38000, 420, 60, (120, 160, 320, 300), (240, 225, 200), (110, 80, 70), "bottom",
        "2 bed · cozy porch · tiny yard"),
    Lot("maple", "Maple House", 52000, 520, 80, (560, 140, 360, 320), (180, 205, 225), (60, 70, 100), "bottom",
        "3 bed · big kitchen · good schools"),
    Lot("cedar", "Cedar Craftsman", 68000, 640, 95, (1040, 120, 400, 340), (200, 170, 130), (90, 60, 45), "bottom",
        "3 bed · wraparound porch · fireplace"),
    Lot("rosewood", "Rosewood Villa", 95000, 820, 130, (1560, 100, 460, 360), (245, 230, 230), (160, 80, 90), "bottom",
        "4 bed · pool deck · home theater"),
    Lot("aspen", "Aspen Townhome", 32000, 380, 55, (180, 780, 300, 280), (215, 215, 205), (70, 90, 80), "top",
        "2 bed · low upkeep · garage"),
    Lot("birch", "Birch Bungalow", 44000, 460, 70, (620, 780, 320, 290), (235, 215, 170), (120, 100, 60), "top",
        "2 bed · garden · sunroom"),
    Lot("oak", "Oakridge Colonial", 78000, 700, 110, (1080, 770, 420, 320), (250, 250, 245), (40, 60, 90), "top",
        "4 bed · columns · huge lawn"),
    Lot("summit", "Summit Mansion", 160000, 1300, 220, (1640, 760, 520, 340), (230, 225, 240), (50, 45, 70), "top",
        "6 bed · gated · three-car garage · fountain"),
]
LOT_BY_KEY = {lot.key: lot for lot in LOTS}
SIZE = (2300, 1240)
ROAD_Y = (560, 700)
BUS_STOP = (1010, 745)          # on the south sidewalk, between Birch Bungalow and Oakridge Colonial


def down_payment(lot: Lot) -> int:
    return int(lot.price * DOWN_PAYMENT)


def mortgage_weekly(lot: Lot) -> int:
    return math.ceil((lot.price - down_payment(lot)) * (1 + MORTGAGE_INTEREST) / MORTGAGE_WEEKS)


def deposit(lot: Lot) -> int:
    return lot.rent * DEPOSIT_WEEKS + lot.rent


def door_pos(lot: Lot) -> tuple[int, int]:
    x, y, w, h = lot.rect
    return (x + w // 2, y + h + 50) if lot.door == "bottom" else (x + w // 2, y - 50)


def occupant(gs, key: str) -> str:
    """'you', a grown kid's name, or '' for an empty lot."""
    if gs.home_lot == key:
        return "you"
    for kid in gs.grown:
        if kid.lot == key:
            return kid.name
    return ""


def free_lots(gs) -> list[Lot]:
    return [lot for lot in LOTS if not occupant(gs, lot.key)]


def _drop_housing_bills(gs) -> None:
    gs.bills = [b for b in gs.bills if b.key not in ("rent", "mortgage", "proptax")]


def _move_in(gs, lot: Lot, mode: str) -> None:
    gs.home_lot, gs.home_mode = lot.key, mode
    gs.adjust(mood=30)


def buy(gs, key: str) -> str | None:
    from .bills import Bill
    lot = LOT_BY_KEY[key]
    if occupant(gs, key):
        return "That house isn't for sale."
    if gs.home_mode == "own":
        return "Sell your current house first."
    need = down_payment(lot) + CLOSING_COSTS
    if gs.money < need:
        return (f"You need ${need:,} for the {int(DOWN_PAYMENT * 100)}% down payment plus closing costs "
                f"(you have ${gs.money:,}).")
    gs.money -= need
    _drop_housing_bills(gs)
    gs.bills.append(Bill("mortgage", "Mortgage", mortgage_weekly(lot), gs.day + 7, left=MORTGAGE_WEEKS))
    gs.bills.append(Bill("proptax", "Property tax & HOA", lot.tax, gs.day + 7))
    _move_in(gs, lot, "own")
    gs.say(f"You bought {lot.name} in The Bushes for ${lot.price:,}! ${need:,} at closing, then "
           f"${mortgage_weekly(lot):,}/week mortgage for {MORTGAGE_WEEKS} weeks + ${lot.tax}/week property tax & HOA. "
           "Your stuff moves with you.")
    return None


def rent(gs, key: str) -> str | None:
    from .bills import Bill
    lot = LOT_BY_KEY[key]
    if occupant(gs, key):
        return "That house is taken."
    if gs.home_mode == "own":
        return "You own a house already. Sell it first."
    need = deposit(lot)
    if gs.money < need:
        return f"You need ${need:,} up front (first week + {DEPOSIT_WEEKS}-week deposit)."
    gs.money -= need
    _drop_housing_bills(gs)
    gs.bills.append(Bill("rent", "Rent (The Bushes)", lot.rent, gs.day + 7))
    _move_in(gs, lot, "rent")
    gs.say(f"You rent {lot.name} in The Bushes: ${lot.rent}/week (paid ${need:,} up front, deposit included).")
    return None


def owed(gs) -> int:
    """Loan principal still owed (paying off early skips the future interest)."""
    b = next((b for b in gs.bills if b.key == "mortgage"), None)
    if not b or not gs.home_lot:
        return 0
    lot = LOT_BY_KEY[gs.home_lot]
    return int((lot.price - down_payment(lot)) * b.left / MORTGAGE_WEEKS)


def sale_value_of(lot: Lot) -> int:
    return int(lot.price * (1 - SELL_FEE))


def sale_value(gs) -> int:
    return sale_value_of(LOT_BY_KEY[gs.home_lot])


def move_out(gs) -> str | None:
    """Sell (if you own) or end your lease, and move back to a downtown rental."""
    from .bills import Bill
    if not gs.home_lot:
        return "You don't live in The Bushes."
    lot = LOT_BY_KEY[gs.home_lot]
    if gs.home_mode == "own":
        value, debt = sale_value(gs), owed(gs)
        if gs.money + value < debt:
            return f"The sale (${value:,}) won't cover the ${debt:,} you still owe. Save up first."
        gs.money += value - debt
        gs.say(f"You sold {lot.name} for ${value:,} after realtor fees" + (f", paid off the ${debt:,} mortgage" if debt
                                                                           else "") + f". Net: ${value - debt:,}.")
    else:
        back = lot.rent * DEPOSIT_WEEKS
        gs.money += back
        gs.say(f"You end the lease on {lot.name} and get your ${back:,} deposit back.")
    _drop_housing_bills(gs)
    gs.bills.append(Bill("rent", "Rent", DOWNTOWN_RENT, gs.day + 7))
    gs.home_lot, gs.home_mode = "", ""
    gs.say("You move back into your old downtown place.")
    return None


def foreclose(gs) -> None:
    from .bills import Bill
    lot = LOT_BY_KEY[gs.home_lot]
    _drop_housing_bills(gs)
    gs.bills.append(Bill("rent", "Rent", DOWNTOWN_RENT, gs.day + 7))
    gs.adjust(mood=-35)
    if gs.home_mode == "own":
        gs.say(f"FORECLOSURE. The bank takes {lot.name} back for missed mortgage payments. You move back downtown.")
    else:
        gs.say(f"EVICTED from {lot.name} for not paying rent (deposit kept). You move back downtown.")
    gs.home_lot, gs.home_mode = "", ""


def can_go_home_downtown(gs) -> bool:
    return not gs.home_lot
