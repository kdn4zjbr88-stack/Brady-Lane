"""Getting around Genitopia: the city bus, and cars (pricey, with loan payments and insurance)."""
from __future__ import annotations

import math
from dataclasses import dataclass

BUS_FARE = 2
GAS = 3                     # per trip
DOWN_PAYMENT = 0.10         # of the sticker price
LOAN_WEEKS = 12
LOAN_INTEREST = 0.12        # total interest over the loan
ACCIDENT_CHANCE = 0.03
DEDUCTIBLE = 75
REPO_AFTER = 3              # days overdue before the car is repossessed
LAPSE_AFTER = 2             # days overdue before your insurance lapses


@dataclass(frozen=True)
class Car:
    key: str
    name: str
    price: int
    insurance: int          # per week
    charm: int
    color: tuple
    blurb: str

    @property
    def down(self) -> int:
        return int(self.price * DOWN_PAYMENT)

    @property
    def weekly(self) -> int:
        return math.ceil((self.price - self.down) * (1 + LOAN_INTEREST) / LOAN_WEEKS)


CARS = {
    "beater": Car("beater", "Rusty Rod hatchback", 4500, 40, 1, (170, 120, 80), "Used. Smells like old fries."),
    "sedan": Car("sedan", "Genitopia Glide sedan", 12000, 65, 4, (70, 110, 170), "Sensible. Heated seats."),
    "pickup": Car("pickup", "Big Johnson pickup", 18000, 85, 6, (60, 60, 66), "Lifted. Compensating? Never."),
    "sports": Car("sports", "Stallion GT convertible", 38000, 160, 12, (215, 40, 50), "0-60 in 3 seconds. Wow."),
}


def stop_names():
    from .world import BUS_STOPS
    return [name for _, _, name in BUS_STOPS]


def ride_bus(gs, stop: int) -> str | None:
    if gs.money < BUS_FARE:
        return f"The bus fare is ${BUS_FARE}."
    gs.money -= BUS_FARE
    gs.bus_rides += 1
    from .world import BUS_STOPS
    name = BUS_STOPS[stop][2]
    gs.say(f"You hop on the Genitopia city bus (${BUS_FARE}) and ride to {name}."
           + (" Someone's eating tuna. On a bus." if gs.rng.random() < 0.15 else ""))
    return None


def _bill(gs, key):
    return next((b for b in gs.bills if b.key == key), None)


def insurance_lapsed(gs) -> bool:
    b = _bill(gs, "insurance")
    return bool(b and b.overdue(gs) >= LAPSE_AFTER)


def loan_left(gs) -> int:
    b = _bill(gs, "car_loan")
    return b.left * b.base if b else 0


def buy_car(gs, key: str, cash: bool = False) -> str | None:
    from .bills import Bill
    car = CARS[key]
    if gs.car:
        return f"You already own a {CARS[gs.car].name}. Sell it first."
    cost = car.price if cash else car.down
    if gs.money < cost:
        what = "the full price" if cash else f"the {int(DOWN_PAYMENT * 100)}% down payment"
        return f"You need ${cost:,} for {what}."
    gs.money -= cost
    gs.car = key
    if not cash:
        gs.bills.append(Bill("car_loan", "Car payment", car.weekly, gs.day + 7, left=LOAN_WEEKS))
    gs.bills.append(Bill("insurance", "Car insurance", car.insurance, gs.day + 7))
    gs.adjust(mood=25)
    how = "paid cash" if cash else f"${car.down:,} down, ${car.weekly}/week for {LOAN_WEEKS} weeks"
    gs.say(f"You drove off the lot in a {car.name}! ({how}, insurance ${car.insurance}/week.) Press C to drive.")
    return None


def sell_car(gs) -> str | None:
    if not gs.car:
        return "You don't own a car."
    car = CARS[gs.car]
    value = car.price // 2
    owed = loan_left(gs)
    if gs.money + value < owed:
        return f"You still owe ${owed:,} on the loan. The car's only worth ${value:,} now."
    gs.money += value - owed
    gs.bills = [b for b in gs.bills if b.key not in ("car_loan", "insurance")]
    gs.car = ""
    gs.say(f"Slick Rick buys back your {car.name} for ${value:,}" + (f" (minus ${owed:,} still owed on the loan)."
                                                                         if owed else "."))
    return None


DUI_LEVEL = 40            # booze.drunk at or above this is "drunk": the cops can pull you over
DUI_FINE = 500
DUI_SUSPEND_DAYS = 5
HOME_PARKING = (620, 660)


def can_drive(gs) -> str | None:
    if not gs.car:
        return "You don't own a car. Stiff Ride Motors is down by the waterfront (take the bus!)."
    if gs.license_until > gs.day:
        return f"Your license is suspended until day {gs.license_until}. Take the bus."
    if insurance_lapsed(gs):
        return "Your car insurance lapsed. Pay it on your phone before you drive."
    if gs.money < GAS:
        return f"You need ${GAS} for gas."
    return None


def drive(gs, dest_name: str) -> str | None:
    err = can_drive(gs)
    if err:
        return err
    gs.money -= GAS
    gs.car_trips += 1
    car = CARS[gs.car]
    if gs.rng.random() < ACCIDENT_CHANCE:
        pay = min(gs.money, DEDUCTIBLE)
        gs.money -= pay
        gs.adjust(mood=-8)
        gs.say(f"Fender bender on the way to {dest_name}! Insurance covers it, minus your ${DEDUCTIBLE} deductible.")
    else:
        gs.adjust(mood=2 if car.charm < 10 else 5)
        gs.say(f"You drive your {car.name} to {dest_name}." + (" Heads turn." if car.charm >= 10 else ""))
    return None


def start_drive(gs) -> str | None:
    """Turn the key: gas money, and if you're drunk a chance the cops are waiting down the road."""
    err = can_drive(gs)
    if err:
        return err
    gs.money -= GAS
    gs.car_trips += 1
    if gs.drunk >= DUI_LEVEL:
        gs.say("You probably shouldn't be driving right now...")
    return None


def dui_chance(gs) -> float:
    """Chance of being pulled over on a drive (only when you're drunk)."""
    if gs.drunk < DUI_LEVEL:
        return 0.0
    return 0.45 if gs.drunk < 70 else 0.7


def fender_bender(gs) -> None:
    pay = min(gs.money, DEDUCTIBLE)
    gs.money -= pay
    gs.adjust(mood=-8)
    gs.say(f"CRUNCH. You clipped something. Insurance covers it, minus your ${pay} deductible.")


def dui_arrest(gs) -> None:
    """Pulled over drunk: a night in jail, a fine, a suspended license, pricier insurance, a record."""
    gs.dui_count += 1
    fine = min(gs.money, DUI_FINE * gs.dui_count)
    gs.money -= fine
    days = DUI_SUSPEND_DAYS * gs.dui_count
    gs.license_until = gs.day + 1 + days
    ins = next((b for b in gs.bills if b.key == "insurance"), None)
    if ins:
        ins.base = int(ins.base * 1.5)
    gs.car_pos = None                                   # impounded, then towed home
    gs.adjust(mood=-30, hygiene=-20)
    gs.fame = max(0, gs.fame - 5)
    gs.say(f"Officer Woody pulls you over. You fail the breathalyzer. Handcuffs. Mugshot. A night in the Genitopia "
           f"PD holding cell. In the morning: ${fine} fine, license suspended {days} days, insurance up 50%."
           + (f" That's DUI number {gs.dui_count}." if gs.dui_count > 1 else ""))
    if gs.job in ("police", "swat"):
        gs.say("Chief Hardwood takes your badge. \"A cop driving drunk? You're FIRED.\"")
        gs.job, gs.shifts = None, 0
    gs.advance(4 - gs.slot)                             # the night in jail
    gs.drunk = 0
    gs.hangover = True


def repossess(gs) -> None:
    car = CARS[gs.car]
    gs.bills = [b for b in gs.bills if b.key not in ("car_loan", "insurance")]
    gs.car = ""
    gs.adjust(mood=-25)
    gs.say(f"A tow truck shows up at dawn. Your {car.name} was REPOSSESSED for missed payments. Bus it is.")
