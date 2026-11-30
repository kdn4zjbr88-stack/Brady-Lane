"""Jobs around Genitopia: where you work, when, what it pays and the perks."""
from __future__ import annotations

from dataclasses import dataclass

from .model import Partner


@dataclass(frozen=True)
class Job:
    key: str
    title: str
    place: str            # room key where you clock in
    pay: int
    slots: tuple          # time slots you can work (0=morning .. 3=night)
    min_charm: int
    effects: dict
    perk: str
    degree: str = ""        # university degree needed to get hired
    minigame: str = ""      # work shifts are played as a mini-game (scene name)


JOBS = {
    "office": Job("office", "Office assistant", "office", 60, (0, 1), 0,
                  {"energy": -18, "mood": -6, "hygiene": -6}, "Steady pay"),
    "cook": Job("cook", "Line cook", "diner", 50, (0, 1, 2), 0,
                {"energy": -16, "hygiene": -16, "fullness": 25}, "Free meal every shift", minigame="kitchen"),
    "clerk": Job("clerk", "Pharmacy clerk", "pharmacy", 55, (0, 1), 25,
                 {"energy": -12, "mood": -3}, "A free condom every shift"),
    "apprentice": Job("apprentice", "Piercing apprentice", "studio", 40, (0, 1, 2), 30,
                      {"energy": -10, "mood": 4}, "Piercings 50% off"),
    "bartender": Job("bartender", "Bartender", "club", 40, (2, 3), 40,
                     {"energy": -18, "mood": 3, "hygiene": -8}, "Tips + flirty customers"),
    "trainer": Job("trainer", "Personal trainer", "gym", 50, (0, 1, 2), 35,
                   {"energy": -16, "hygiene": -14, "mood": 4}, "Free gym workouts"),
    "dealer": Job("dealer", "Card dealer", "casino", 55, (2, 3), 30,
                  {"energy": -16, "mood": 2}, "Tips from big winners"),
    "concessions": Job("concessions", "Stadium concessions", "ballpark", 45, (0, 1, 2), 0,
                       {"energy": -16, "hygiene": -10}, "Bonus pay on game days"),
    "soldier": Job("soldier", "Soldier", "base", 70, (0, 1), 0,
                   {"energy": -22, "hygiene": -20, "mood": 2}, "Range practice builds muscle", minigame="range"),
    "pilot": Job("pilot", "Air Force pilot", "base", 130, (0, 1), 0,
                 {"energy": -16, "mood": 8}, "You fly a jet. Every day.", degree="Aviation", minigame="flight"),
    "broker": Job("broker", "Stockbroker", "exchange", 90, (0, 1), 40,
                  {"energy": -14, "mood": -2, "hygiene": -4}, "A daily insider tip on Genitopia stocks"),
    "manager": Job("manager", "Office manager", "office", 110, (0, 1), 0,
                   {"energy": -14, "mood": -2}, "Corner office", degree="Business"),
    "nurse": Job("nurse", "Nurse", "clinic", 105, (0, 1, 2), 0,
                 {"energy": -18, "hygiene": -8, "mood": 4}, "Free STI checkups", degree="Nursing"),
}
RAISE_EVERY = 6
RAISE = 10


def pay_for(gs) -> int:
    job = JOBS[gs.job]
    from .military import RANK_PAY, rank_index
    return job.pay + RAISE * (gs.shifts // RAISE_EVERY) + RANK_PAY * rank_index(gs)


def apply(gs, key: str) -> str | None:
    job = JOBS[key]
    if gs.job == key:
        return "You already work here."
    if job.degree and job.degree not in gs.degrees:
        return f"You need a {job.degree} degree from Genitopia University for this job."
    if gs.charm < job.min_charm:
        return f"\"We'll call you.\" (Needs charm {job.min_charm}, you have {gs.charm}. Shower? Piercing?)"
    old = JOBS[gs.job].title if gs.job else None
    gs.job, gs.shifts = key, 0
    gs.say(f"You're hired as {job.title}! ${job.pay}/shift." + (f" You quit being {old.lower()}." if old else ""))
    return None


def can_work(gs) -> str | None:
    if not gs.job:
        return "You don't have a job. Ask around town!"
    job = JOBS[gs.job]
    if gs.slot not in job.slots:
        hours = ", ".join(("Morning", "Afternoon", "Evening", "Night")[s] for s in job.slots)
        return f"Your shifts are: {hours}."
    if gs.energy < 18:
        return "Too tired to work."
    return None


def work(gs, performance: float | None = None) -> str | None:
    """performance (0..1) comes from the job's mini-game, when it has one."""
    if not gs.job:
        return "You don't have a job. Ask around town!"
    job = JOBS[gs.job]
    if gs.slot not in job.slots:
        hours = ", ".join(("Morning", "Afternoon", "Evening", "Night")[s] for s in job.slots)
        return f"Your shifts are: {hours}."
    if gs.energy < 18:
        return "Too tired to work."
    from .baseball import is_game_day
    pay = pay_for(gs)
    extra = ""
    if job.key == "bartender":
        tips = gs.rng.randint(5, 45) + gs.charm // 4
        pay += tips
        extra = f" (incl. ${tips} tips)"
        if gs.rng.random() < 0.25:
            p = Partner.random(gs.rng, None if gs.show_me == "everyone" else gs.show_me)
            gs.add_match(p)
            extra += f" {p.name} left their number on a napkin!"
    elif job.key == "concessions" and is_game_day(gs):
        pay += 30
        extra = " (game day bonus!)"
    elif job.key == "dealer":
        tips = gs.rng.choice([0, 0, 5, 10, 20, 60])
        pay += tips
        extra = f" (incl. ${tips} in tips)" if tips else " (cheapskate gamblers tonight)"
    elif job.key == "clerk":
        gs.condoms += 1
        extra = " +1 free condom."
    elif job.key == "cook":
        extra = " You ate on the job."
        gs.fat = min(100, gs.fat + 2)
    elif job.key == "soldier":
        gs.muscle = min(100, gs.muscle + 5)
        gs.fat = max(0, gs.fat - 3)
    elif job.key == "broker":
        from .stocks import give_tip
        extra = " " + give_tip(gs)
    elif job.key == "nurse" and gs.infection:
        gs.say(f"Dr. Ova spots your {gs.infection.lower()} on shift and treats it for free.")
        gs.infection = None
    if performance is not None:
        bonus = int(pay * (performance - 0.5))
        pay = max(int(pay * 0.4), pay + bonus)
        grade = "outstanding" if performance > 0.8 else "solid" if performance > 0.5 else "rough"
        extra += f" ({grade} shift: {'+' if bonus >= 0 else ''}${bonus} performance pay)"
    gs.money += pay
    gs.adjust(**job.effects)
    gs.shifts += 1
    if job.key in ("soldier", "pilot"):
        from .military import add_service
        add_service(gs, 1 + (1 if performance is not None and performance > 0.8 else 0))
    gs.say(f"Worked a shift as {job.title.lower()}: +${pay}{extra}")
    if gs.shifts % RAISE_EVERY == 0:
        gs.say(f"You got a raise! Now ${pay_for(gs)}/shift.")
        gs.adjust(mood=10)
    gs.advance()
    return None


def quit_job(gs) -> str | None:
    if not gs.job:
        return "You're already unemployed."
    gs.say(f"You quit your job as {JOBS[gs.job].title.lower()}. Freedom! (And no income.)")
    gs.job, gs.shifts = None, 0
    return None
