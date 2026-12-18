"""Raising your kid: feeding, diapers, doctor's checkups, sickness, milestones, birthdays, babysitters, school.

Time: one game day is one month of your kid's life, so they're a toddler by their first birthday (day 12) and
a kid who walks next to you, eats real food and goes to school by age 5 (day 60). The baby is a normal
cartoon human baby/child.
"""
from __future__ import annotations

from .model import clamp

STAGES = ["newborn", "baby", "toddler", "kid", "teen"]
STAGE_AGE = [0, 3, 12, 36, 156]         # months (= days) when each stage starts
SCHOOL_AGE = 60
ADULT_AGE = 216                         # 18 years: they grow up, become a penis or a vagina and move out
CHECKUP_EVERY = [5, 6, 8, 12, 24]       # days between doctor's visits, by stage
CHECKUP_PRICE = 25
DIAPERS_PRICE = 12
DIAPERS_PACK = 10
BABY_FOOD_PRICE = 10
BABY_FOOD_PACK = 4
SITTER_PRICE = 35
PARTY_PRICE = 40
POTTY_SESSIONS = 4
FIRST_WORDS = ["Mama", "Dada", "ball", "NO", "dog", "uh-oh", "taco", "Granny"]


def age(gs) -> int:
    return gs.day - gs.baby.born_day if gs.baby else 0


def stage_of(months: int) -> int:
    return max(i for i, a in enumerate(STAGE_AGE) if months >= a)


def age_text(gs) -> str:
    m = age(gs)
    if m < 24:
        return f"{m} month{'s' * (m != 1)} old"
    return f"{m // 12} years old"


def potty_trained(b) -> bool:
    return b.potty >= POTTY_SESSIONS or b.stage >= 3


def in_school(gs) -> bool:
    b = gs.baby
    return bool(b) and age(gs) >= SCHOOL_AGE and gs.slot in (0, 1) and gs.weekday not in ("Saturday", "Sunday")


def checkup_due(gs) -> int:
    """Days until the next checkup (negative = overdue)."""
    b = gs.baby
    return b.last_checkup + CHECKUP_EVERY[b.stage] - gs.day


def needs(gs) -> list[str]:
    b = gs.baby
    out = []
    if b.fullness < 30:
        out.append("hungry")
    if b.diaper > 65 and not potty_trained(b):
        out.append("dirty diaper")
    if b.happiness < 30:
        out.append("lonely")
    if b.sick:
        out.append("sick (see Dr. Ova)")
    if checkup_due(gs) < 0:
        out.append("checkup overdue")
    return out


MAX_KIDS = 4


def for_each_kid(gs, fn) -> None:
    """Run fn(gs) once per kid, with gs.baby pointing at that kid; the player's focus is restored after."""
    focus = gs.baby
    for kid in list(gs.kids):
        if kid in gs.kids:
            gs.baby = kid
            fn(gs)
    if focus in gs.kids:
        gs.baby = focus
    elif gs.kids:
        gs.kid_focus = 0


def tick(gs) -> None:
    for_each_kid(gs, _tick_one)


def new_day(gs) -> None:
    for_each_kid(gs, _new_day_one)


# ---- every time slot -----------------------------------------------------------------------
def _tick_one(gs) -> None:
    b = gs.baby
    if not b:
        return
    st = b.stage
    if b.in_crib and b.sitter_day == gs.day:               # the babysitter has it handled
        b.fullness, b.diaper, b.happiness = max(b.fullness, 70), 0.0, max(b.happiness, 70)
        b.crying = False
        return
    if in_school(gs):
        b.fullness = clamp(b.fullness - 3)
        b.crying = False
        return
    b.fullness = clamp(b.fullness - [9, 8, 7, 5, 6][st])
    if not potty_trained(b):
        b.diaper = clamp(b.diaper + [16, 13, 9, 0, 0][st])
    if b.in_crib:
        loss = (2 if "nursery" in gs.upgrades else 6) if st < 3 else 3
    else:
        loss = 2
    b.happiness = clamp(b.happiness - loss)
    if not b.sick and gs.rng.random() < 0.012 + (0.03 if b.health < 60 else 0) + (0.02 if b.diaper > 85 else 0):
        b.sick = True
        gs.say(f"{b.name} feels hot and fussy: a fever. Take them to Dr. Ova at Genitopia General.")
    hurt = 0
    if b.fullness <= 0:
        hurt += 4
    if b.diaper >= 90 and not potty_trained(b):
        hurt += 3
        if b.diaper_ticks == 0:
            gs.say(f"{b.name} has an angry diaper rash. Change them!")
        b.diaper_ticks += 1
    else:
        b.diaper_ticks = 0
    if b.sick:
        hurt += 2
    b.health = clamp(b.health - hurt + (1 if not hurt else 0))
    was_crying = b.crying
    b.crying = b.fullness < 25 or b.happiness < 25 or (b.diaper > 70 and not potty_trained(b)) or b.sick
    b.hungry_ticks = b.hungry_ticks + 1 if b.fullness <= 0 else 0
    if b.hungry_ticks >= 4:
        b.hungry_ticks = 0
        neglect(gs, f"{b.name} hasn't been fed all day")
        if not gs.baby:
            return
    if b.diaper_ticks >= 6:
        b.diaper_ticks = 0
        neglect(gs, f"{b.name} has been sitting in a dirty diaper for ages")
        if not gs.baby:
            return
    if b.crying:
        gs.adjust(mood=-4)
        if not was_crying:
            gs.say(f"{b.name} is wailing: " + (", ".join(needs(gs)) or "needs attention") + ".")


def neglect(gs, why: str) -> None:
    b = gs.baby
    gs.family_warnings += 1
    other = b.other_parent or "the other parent"
    if gs.family_warnings == 1:
        gs.say(f"Genitopia Family Services knocks: \"{why}. This is your one warning. Raising a child is your "
               f"job too.\"")
        gs.adjust(mood=-15)
        return
    gs.say(f"Family Services takes {b.name} to live with {other}. You'll be paying child support every week.")
    from .bills import Bill
    gs.bills.append(Bill("support", "Child support", 60, gs.day + 7))
    gs.baby = None
    gs.adjust(mood=-30)


# ---- every morning ----------------------------------------------------------------------------
def _new_day_one(gs) -> None:
    b = gs.baby
    if not b or gs.baby_needs_setup:
        return
    m = age(gs)
    if m >= ADULT_AGE:
        from .family import come_of_age
        come_of_age(gs)
        return
    st = stage_of(m)
    if st != b.stage:
        b.stage = st
        gs.say({1: f"{b.name} is holding their head up and babbling. Such a big baby now!",
                2: f"{b.name} is a TODDLER! Baby food jars from Meat & Two Veg, and it's time for potty training.",
                3: f"{b.name} is a big kid now: real meals, no more diapers, and they walk alongside you.",
                4: f"{b.name} is a TEENAGER. Eye rolls, eating everything in the fridge, and \"you wouldn't "
                   "understand\"."}[st])
        gs.adjust(mood=10)
    for when, text in ((1, f"{b.name} smiled at you for the first time. You're done for. Total mush."),
                       (6, f"{b.name} rolled over all by themselves!"),
                       (10, f"{b.name} said their first word: \"{FIRST_WORDS[hash(b.name) % len(FIRST_WORDS)]}\"!"),
                       (13, f"{b.name} took their first wobbly steps! Straight into the coffee table, but still!"),
                       (SCHOOL_AGE, f"{b.name}'s first day at Genitopia Elementary! They're at school on weekday "
                                    "mornings and afternoons now. Tiny backpack. Big tears (yours).")):
        if m == when and when not in b.milestones:
            b.milestones.append(when)
            gs.adjust(mood=15)
            gs.say("MILESTONE: " + text)
    if m and m % 12 == 0:
        gs.say(f"It's {b.name}'s {m // 12}{_th(m // 12)} BIRTHDAY! Throw a party (press B).")
    due = checkup_due(gs)
    if due == 0:
        gs.say(f"{b.name}'s checkup with Dr. Ova is due today.")
    elif due < -2:
        b.health = clamp(b.health - 5)
        gs.say(f"{b.name} is way overdue for a checkup. Dr. Ova's office has called twice.")
        if due < -6:
            b.last_checkup = gs.day - CHECKUP_EVERY[b.stage] + 1     # count it once
            neglect(gs, f"{b.name} hasn't seen a doctor in a long time")
            return
    if b.sick:
        b.sick_days += 1
        b.health = clamp(b.health - 8)
        if b.sick_days >= 3:
            b.sick_days = 0
            neglect(gs, f"{b.name} has been sick for days without seeing a doctor")


def _th(n: int) -> str:
    return "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")


# ---- things you do -----------------------------------------------------------------------------
def _with_you(gs) -> str | None:
    b = gs.baby
    if not b:
        return "You don't have a kid."
    if b.in_crib:
        return f"{b.name} is at home. Go get them."
    if in_school(gs):
        return f"{b.name} is at school right now."
    return None


def feed(gs) -> str | None:
    err = _with_you(gs)
    if err:
        return err
    b = gs.baby
    if b.stage <= 1 or (b.stage == 2 and gs.baby_food <= 0 and gs.formula > 0):
        if gs.formula <= 0:
            return "Out of formula! The Pharmacy sells it."
        gs.formula -= 1
        what = "gulps down a bottle and burps like a trucker"
    elif b.stage == 2:
        if gs.baby_food <= 0:
            return "Out of baby food and formula! Meat & Two Veg sells jars."
        gs.baby_food -= 1
        what = "eats a jar of mashed peas, mostly on their face"
    else:
        if gs.pantry.get("kit", 0) > 0:
            gs.pantry["kit"] -= 1
        elif gs.money >= 6:
            gs.money -= 6
        else:
            return "You need a meal kit or $6 for a kid's meal."
        what = gs.rng.choice(["demolishes a grilled cheese", "eats exactly three noodles and declares they're full",
                              "trades you their broccoli for a hug", "eats a whole plate of dino nuggets"])
    b.fullness = 100
    b.happiness = min(100, b.happiness + 5)
    _recheck(b)
    gs.say(f"{b.name} {what}.")
    return None


def change(gs) -> str | None:
    err = _with_you(gs)
    if err:
        return err
    b = gs.baby
    if potty_trained(b):
        return f"{b.name} is potty trained. No more diapers!"
    if gs.diapers <= 0:
        return "Out of diapers! The Pharmacy and Meat & Two Veg sell them."
    gs.diapers -= 1
    msg = "Whew. That was a three-wipe situation." if b.diaper > 70 else "Fresh diaper. Happy bum."
    b.diaper = 0.0
    b.diaper_ticks = 0
    b.happiness = min(100, b.happiness + 10)
    _recheck(b)
    gs.say(f"You change {b.name}'s diaper. {msg}")
    return None


def play(gs) -> str | None:
    err = _with_you(gs)
    if err:
        return err
    b = gs.baby
    what = {0: "rock them gently and sing (badly)", 1: "play peekaboo. They lose their mind every time",
            2: "build a block tower and they knock it down, cackling", 3: "play catch in the yard",
            4: "shoot hoops and they actually laugh at your joke"}[b.stage]
    b.happiness = 100
    _recheck(b)
    gs.adjust(mood=8)
    gs.say(f"You and {b.name} {what}.")
    return None


def story(gs) -> str | None:
    err = _with_you(gs)
    if err:
        return err
    b = gs.baby
    if b.stage < 2:
        return "They're a bit young for stories. Try cuddles."
    b.happiness = min(100, b.happiness + 20)
    gs.adjust(mood=6, energy=-4)
    if b.stage >= 3 and age(gs) >= SCHOOL_AGE:
        gs.say(f"You help {b.name} with their homework. Long division. You both cry a little. They get a gold star.")
    else:
        gs.say(f"You read {b.name} a bedtime story. They make you read it four more times.")
    return None


def potty(gs) -> str | None:
    err = _with_you(gs)
    if err:
        return err
    b = gs.baby
    if b.stage != 2:
        return "Potty training is for toddlers."
    if potty_trained(b):
        return f"{b.name} is already potty trained!"
    b.potty += 1
    if potty_trained(b):
        b.diaper = 0.0
        gs.adjust(mood=20)
        gs.say(f"{b.name} used the potty ALL BY THEMSELVES! No more diapers. Celebration dance!")
    else:
        gs.say(f"Potty training with {b.name} ({b.potty}/{POTTY_SESSIONS}). Progress! Also a puddle.")
    return None


def party(gs) -> str | None:
    err = _with_you(gs)
    if err:
        return err
    b = gs.baby
    m = age(gs)
    if not m or m % 12:
        return "It's not their birthday today."
    if b.party_year == m // 12:
        return "You already threw the party!"
    if gs.money < PARTY_PRICE:
        return f"A party costs ${PARTY_PRICE}."
    gs.money -= PARTY_PRICE
    b.party_year = m // 12
    b.happiness = 100
    gs.adjust(mood=20)
    gs.say(f"{b.name}'s {m // 12}{_th(m // 12)} birthday party! Cake, balloons, Granny Muffin cries. Best day ever.")
    return None


def checkup(gs) -> str | None:
    b = gs.baby
    if not b:
        return "You don't have a kid."
    if b.in_crib:
        return f"Bring {b.name} with you for their checkup."
    price = 0 if gs.job == "nurse" else CHECKUP_PRICE
    if gs.money < price:
        return f"A checkup is ${price}."
    gs.money -= price
    cured = b.sick
    b.sick, b.sick_days = False, 0
    b.health = clamp(b.health + 30)
    b.last_checkup = gs.day
    shots = ["their vaccines", "a booster shot", "a hearing test", "an eye exam", "a growth check"]
    gs.say(f"Dr. Ova checks {b.name} over: {gs.rng.choice(shots)}. " +
           ("The fever's treated, they'll be fine. " if cured else "") +
           f"\"Healthy and growing beautifully!\" Next checkup in {CHECKUP_EVERY[b.stage]} days.")
    gs.adjust(mood=6)
    gs.advance()
    return None


def sitter_price(gs) -> int:
    home = [k for k in gs.kids if k.in_crib]
    return SITTER_PRICE + 15 * max(0, len(home) - 1)


def hire_sitter(gs) -> str | None:
    home = [k for k in gs.kids if k.in_crib]
    if not gs.kids:
        return "You don't have a kid."
    if not home:
        return "The sitter watches kids at home. Put them in their crib or room first."
    if all(k.sitter_day == gs.day for k in home):
        return "The sitter is already here today."
    price = sitter_price(gs)
    if gs.money < price:
        return f"A babysitter costs ${price} for the day."
    gs.money -= price
    for k in home:
        k.sitter_day = gs.day
    names = " and ".join(k.name for k in home)
    gs.say(f"A babysitter will feed, change and play with {names} at home for the rest of today.")
    return None


def buy_diapers(gs) -> str | None:
    if gs.money < DIAPERS_PRICE:
        return f"Diapers are ${DIAPERS_PRICE}."
    gs.money -= DIAPERS_PRICE
    gs.diapers += DIAPERS_PACK
    gs.say(f"Bought a pack of {DIAPERS_PACK} diapers.")
    return None


def buy_baby_food(gs) -> str | None:
    if gs.money < BABY_FOOD_PRICE:
        return f"Baby food is ${BABY_FOOD_PRICE}."
    gs.money -= BABY_FOOD_PRICE
    gs.baby_food += BABY_FOOD_PACK
    gs.say(f"Bought {BABY_FOOD_PACK} jars of baby food. Mashed peas, mashed carrots, mashed mystery.")
    return None


def _recheck(b) -> None:
    b.crying = b.fullness < 25 or b.happiness < 25 or (b.diaper > 70 and not potty_trained(b)) or b.sick


def status(gs) -> str:
    b = gs.baby
    parts = [f"{b.name}, {age_text(gs)} ({STAGES[b.stage]})", f"fed {int(b.fullness)}", f"happy {int(b.happiness)}",
             f"health {int(b.health)}"]
    if not potty_trained(b):
        parts.append(f"diaper {'DIRTY' if b.diaper > 65 else 'clean'}")
    due = checkup_due(gs)
    parts.append("checkup OVERDUE" if due < 0 else "checkup today" if due == 0 else f"checkup in {due}d")
    return " · ".join(parts)
