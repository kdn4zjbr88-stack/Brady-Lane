"""Weekly bills. Pay them from the phone. Skip them and things get shut off."""
from __future__ import annotations

from dataclasses import dataclass

LATE_FEE = 15


@dataclass
class Bill:
    key: str
    name: str
    base: int
    due_day: int
    late: bool = False
    left: int = 0          # payments left on a loan (0 = it never ends)

    def amount(self, gs) -> int:
        from .upgrades import interior_count
        extra = 6 * interior_count(gs) if self.key == "utilities" else 0
        base = self.base // 2 if self.key == "rent" and gs.living_together else self.base
        if self.key == "utilities" and "solar" in gs.upgrades:
            base, extra = base // 2, extra // 2
        if self.key == "insurance" and "garage" in gs.upgrades:
            base = int(base * 0.75)
        return base + extra + (LATE_FEE if self.late else 0)

    def overdue(self, gs) -> int:
        return max(0, gs.day - self.due_day)


def starting_bills() -> list[Bill]:
    return [Bill("rent", "Rent", 140, 7), Bill("utilities", "Power & water", 35, 7),
            Bill("phone", "Phone plan", 25, 7)]


def pay(gs, key: str) -> str | None:
    bill = next(b for b in gs.bills if b.key == key)
    amt = bill.amount(gs)
    if gs.money < amt:
        return f"You need ${amt} to pay {bill.name.lower()}."
    gs.money -= amt
    bill.due_day += 7
    bill.late = False
    if bill.left:
        bill.left -= 1
        if bill.left == 0:
            gs.bills.remove(bill)
            gs.say(f"Paid {bill.name.lower()}: ${amt}. That was the LAST one. The car is all yours!")
            gs.adjust(mood=15)
            return None
    if key == "utilities" and gs.utilities_off:
        gs.utilities_off = False
        gs.say("The power and water come back on. Hot showers, baby!")
    if key == "phone" and gs.phone_off:
        gs.phone_off = False
        gs.say("Your phone works again. 47 unread messages.")
    left = f" ({bill.left} payments to go)" if bill.left else ""
    gs.say(f"Paid {bill.name.lower()}: ${amt}. Next one due day {bill.due_day}.{left}")
    return None


def due_soon(gs) -> list[Bill]:
    return [b for b in gs.bills if b.due_day - gs.day <= 2]


def new_day(gs) -> None:
    from . import transport
    for b in list(gs.bills):
        if b.due_day - gs.day == 2:
            gs.say(f"Reminder: {b.name.lower()} (${b.amount(gs)}) is due in 2 days.")
        over = b.overdue(gs)
        if over <= 0:
            continue
        if not b.late:
            b.late = True
            gs.say(f"{b.name} is overdue! A ${LATE_FEE} late fee was added.")
        gs.adjust(mood=-5)
        if b.key == "utilities" and over >= 2 and not gs.utilities_off:
            gs.utilities_off = True
            gs.say("The power and water got shut off. No showers or cooking at home until you pay.")
        if b.key == "phone" and over >= 2 and not gs.phone_off:
            gs.phone_off = True
            gs.say("Your phone got cut off. No Spark until you pay the bill.")
        if b.key == "mortgage" and over >= 5 and gs.home_lot:
            from .bushes import foreclose
            foreclose(gs)
            continue
        if b.key == "rent" and gs.home_lot and over >= 4:          # evicted from The Bushes: back downtown
            from .bushes import foreclose
            foreclose(gs)
            continue
        if b.key == "car_loan" and over >= transport.REPO_AFTER and gs.car:
            transport.repossess(gs)
            continue
        if b.key == "insurance" and over == transport.LAPSE_AFTER:
            gs.say("Your car insurance LAPSED. No driving until you pay it.")
        if b.key == "car_loan" and over == transport.REPO_AFTER - 1:
            gs.say("Stiff Ride Motors calls: \"Make your car payment by tomorrow or we tow it.\"")
        if b.key == "rent":
            if over == 2:
                gs.say("Your landlord left a note: \"Pay rent in 2 days or you're OUT.\"")
            if over >= 4 and not gs.game_over:
                gs.game_over = True
                gs.end_reason = "Evicted! You couldn't pay rent. Genitopia is a tough town."
