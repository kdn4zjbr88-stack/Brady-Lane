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
                  {"energy": -18, "mood": -6, "hygiene": -6}, "Steady pay", minigame="filing"),
    "cook": Job("cook", "Line cook", "diner", 50, (0, 1, 2), 0,
                {"energy": -16, "hygiene": -16, "fullness": 25}, "Free meal every shift", minigame="kitchen"),
    "clerk": Job("clerk", "Pharmacy clerk", "pharmacy", 55, (0, 1), 25,
                 {"energy": -12, "mood": -3}, "A free condom every shift", minigame="pharmacy"),
    "apprentice": Job("apprentice", "Piercing apprentice", "studio", 40, (0, 1, 2), 30,
                      {"energy": -10, "mood": 4}, "Piercings 50% off", minigame="pierce"),
    "bartender": Job("bartender", "Bartender", "club", 40, (2, 3), 40,
                     {"energy": -18, "mood": 3, "hygiene": -8}, "Tips + flirty customers", minigame="pour"),
    "trainer": Job("trainer", "Personal trainer", "gym", 50, (0, 1, 2), 35,
                   {"energy": -16, "hygiene": -14, "mood": 4}, "Free gym workouts", minigame="reps"),
    "dealer": Job("dealer", "Card dealer", "casino", 55, (2, 3), 30,
                  {"energy": -16, "mood": 2}, "Tips from big winners", minigame="count"),
    "concessions": Job("concessions", "Stadium concessions", "ballpark", 45, (0, 1, 2), 0,
                       {"energy": -16, "hygiene": -10}, "Bonus pay on game days", minigame="hotdog"),
    "soldier": Job("soldier", "Soldier", "base", 70, (0, 1), 0,
                   {"energy": -22, "hygiene": -20, "mood": 2}, "Range practice builds muscle", minigame="range"),
    "pilot": Job("pilot", "Air Force pilot", "base", 130, (0, 1), 0,
                 {"energy": -16, "mood": 8}, "You fly a jet. Every day.", degree="Aviation", minigame="flight"),
    "broker": Job("broker", "Stockbroker", "exchange", 90, (0, 1), 40,
                  {"energy": -14, "mood": -2, "hygiene": -4}, "A daily insider tip on Genitopia stocks", minigame="trade"),
    "manager": Job("manager", "Office manager", "office", 110, (0, 1), 0,
                   {"energy": -14, "mood": -2}, "Corner office", degree="Business", minigame="approve"),
    "nurse": Job("nurse", "Nurse", "clinic", 105, (0, 1, 2), 0,
                 {"energy": -18, "hygiene": -8, "mood": 4}, "Free STI checkups", degree="Nursing", minigame="triage"),
    # the Navy: anyone can enlist as a sailor; officers need a college degree (any major)
    "sailor": Job("sailor", "Sailor", "navy", 70, (0, 1), 0,
                  {"energy": -20, "hygiene": -16, "mood": 2}, "See the world (from a boat)", minigame="channel"),
    "navy_pilot": Job("navy_pilot", "Navy pilot", "navy", 140, (0, 1), 0,
                      {"energy": -16, "mood": 8}, "Fly off a carrier", degree="any", minigame="flight"),
    "sub_captain": Job("sub_captain", "Submarine captain", "navy", 135, (0, 1), 0,
                       {"energy": -14, "mood": 4, "hygiene": -6}, "Your own sub", degree="any", minigame="sonar"),
    "ship_captain": Job("ship_captain", "Warship captain", "navy", 135, (0, 1), 0,
                        {"energy": -14, "mood": 5}, "Command a destroyer", degree="any", minigame="channel"),
    "barber": Job("barber", "Pube barber", "barber", 55, (0, 1, 2), 25,
                  {"energy": -12, "mood": 3, "hygiene": -4}, "Free styling for yourself + tips", minigame="trim"),
    "fisherman": Job("fisherman", "Fisherman", "pier", 50, (0, 1, 2), 0,
                     {"energy": -14, "hygiene": -12, "mood": 3}, "Head out to sea on the trawler",
                     minigame="trawler"),
    "delta": Job("delta", "Delta Force operator", "base", 200, (0, 1), 0,
                 {"energy": -22, "hygiene": -16, "mood": 6}, "Tier-one training in the kill house",
                 minigame="mission:cqb"),
    "seal": Job("seal", "Navy SEAL", "navy", 200, (0, 1), 0,
                {"energy": -22, "hygiene": -12, "mood": 6}, "Ship-boarding drills at sea", minigame="mission:vbss"),
    "police": Job("police", "Police officer", "police", 85, (0, 1, 2), 0,
                  {"energy": -16, "hygiene": -8, "mood": 3}, "Patrol town in a squad car · public pension",
                  minigame="patrol:police"),
    "swat": Job("swat", "SWAT officer", "police", 150, (0, 1, 2), 0,
                {"energy": -22, "hygiene": -16, "mood": 6}, "Hostage rescues and high-risk raids",
                minigame="daily:swat"),
    "firefighter": Job("firefighter", "Firefighter", "fire", 85, (0, 1, 2), 0,
                       {"energy": -20, "hygiene": -18, "mood": 5}, "Answer real calls in the fire engine · pension",
                       minigame="patrol:fire"),
    "cashier": Job("cashier", "Grocery cashier", "grocery", 45, (0, 1, 2), 0,
                   {"energy": -12, "mood": -2}, "Take home a free meal kit", minigame="scan"),
    "salesman": Job("salesman", "Car salesperson", "dealer", 60, (0, 1), 40,
                    {"energy": -12, "mood": -1}, "Big commission when you close a sale", minigame="pitch"),
}
# what each job slowly makes you better at
JOB_TRAINS = {
    "soldier": {"power": 1, "eye": 1}, "delta": {"power": 1, "eye": 1, "speed": 1}, "seal": {"power": 1, "athletic": 1},
    "pilot": {"eye": 1}, "navy_pilot": {"eye": 1}, "police": {"speed": 1, "athletic": 1}, "swat": {"power": 1, "eye": 1, "athletic": 1}, "firefighter": {"power": 2},
    "trainer": {"athletic": 1, "power": 1}, "nurse": {"smarts": 1}, "manager": {"smarts": 1}, "broker": {"smarts": 1},
    "dealer": {"smarts": 1}, "apprentice": {"eye": 1}, "barber": {"eye": 1}, "fisherman": {"eye": 1},
    "cook": {"speed": 1}, "concessions": {"eye": 1}, "sailor": {"power": 1}, "salesman": {"looks": 1},
}
RAISE_EVERY = 6
RAISE = 10
# pensions: stick with one employer long enough and you earn a pension for life
PENSION_VEST = 30          # shifts at one employer before your pension is vested
PENSION_PER_SHIFT = 1.5    # $/week of pension for every shift worked there (once vested)
PENSION_MAX_SHIFTS = 160
MILITARY_PENSION = 1.5     # military service pensions are more generous
PENSION_DAY = 1            # paid every Monday (day 1, 8, 15...)


def employer(key: str) -> str:
    """Pensions follow the employer, not the exact job: a promotion keeps your years of service."""
    from .military import ARMY_JOBS, NAVY_JOBS
    if key in ARMY_JOBS:
        return "army"
    if key in NAVY_JOBS:
        return "navy"
    return JOBS[key].place


def employer_name(emp: str) -> str:
    from .world import ROOMS
    return {"army": "the Army", "navy": "the Navy", "pier": "Bayside Fisheries", "police": "Genitopia PD",
            "fire": "Genitopia Fire Dept"}.get(
        emp, ROOMS[emp].name if emp in ROOMS else emp)


def pension_for(gs, emp: str) -> int:
    """Weekly pension earned at an employer (0 until vested)."""
    n = gs.tenure.get(emp, 0)
    if n < PENSION_VEST or emp in gs.pension_forfeit:
        return 0
    rate = PENSION_PER_SHIFT * (MILITARY_PENSION if emp in ("army", "navy", "police", "fire") else 1)
    return int(min(n, PENSION_MAX_SHIFTS) * rate)


def pension_income(gs) -> int:
    """Pensions are paid once you've left (or retired from) an employer."""
    cur = employer(gs.job) if gs.job else None
    return sum(pension_for(gs, emp) for emp in gs.tenure if emp != cur)


def pension_status(gs) -> str:
    if not gs.job:
        return ""
    emp = employer(gs.job)
    n = gs.tenure.get(emp, 0)
    if emp in gs.pension_forfeit:
        return "pension forfeited"
    if n < PENSION_VEST:
        return f"pension {n}/{PENSION_VEST} shifts to vest"
    return f"pension vested: ${pension_for(gs, emp)}/wk"


def pension_day(gs) -> None:
    if (gs.day - PENSION_DAY) % 7:
        return
    pay = pension_income(gs)
    if pay:
        gs.money += pay
        gs.pension_paid += pay
        gs.say(f"Pension check! ${pay} from your years of service. Loyalty pays.")


def retire(gs) -> str | None:
    """Leave a vested job and start drawing the pension."""
    if not gs.job:
        return "You're not working anywhere."
    emp = employer(gs.job)
    weekly = pension_for(gs, emp)
    if not weekly:
        return f"You aren't vested yet: work {PENSION_VEST} shifts there first."
    title = JOBS[gs.job].title.lower()
    gs.job, gs.shifts = None, 0
    gs.adjust(mood=20)
    gs.say(f"You retire as {title} with a ${weekly}/week pension from {employer_name(emp)}. Cake in the break room!")
    return None


def pay_for(gs) -> int:
    job = JOBS[gs.job]
    from .civic import rank_pay
    from .military import RANK_PAY, rank_index
    return job.pay + RAISE * (gs.shifts // RAISE_EVERY) + RANK_PAY * rank_index(gs) + rank_pay(gs)


def apply(gs, key: str) -> str | None:
    job = JOBS[key]
    if gs.job == key:
        return "You already work here."
    from .military import SPECIAL, SPECIAL_NAME, join_special, special_missing
    from .civic import DEPTS, JOB_DEPT, graduated
    if key == "swat":
        return "SWAT is by selection only. Ask at the front desk."
    if key in JOB_DEPT and not graduated(gs, JOB_DEPT[key]):
        d = DEPTS[JOB_DEPT[key]]
        return (f"You have to pass the {d['academy']} first "
                f"({gs.academy.get(JOB_DEPT[key], 0)}/3 sessions). Sign up at the front desk.")
    if key in SPECIAL:
        missing = special_missing(gs, key)
        if missing:
            return f"{SPECIAL_NAME[key]} only takes the best. You still need: " + "; ".join(missing) + "."
    if job.degree == "any" and not gs.degrees:
        return "Navy officers need a college degree (any major) from Genitopia University. Or enlist as a sailor!"
    if job.degree and job.degree != "any" and job.degree not in gs.degrees:
        return f"You need a {job.degree} degree from Genitopia University for this job."
    if gs.charm < job.min_charm:
        return f"\"We'll call you.\" (Needs charm {job.min_charm}, you have {gs.charm}. Shower? Piercing?)"
    old = JOBS[gs.job].title if gs.job else None
    gs.job, gs.shifts = key, 0
    if key in SPECIAL:
        join_special(gs, key)
        gs.say(f"You survived selection. Welcome to {SPECIAL_NAME[key]}. You can't tell anyone, but you get a badge.")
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
    elif job.key == "barber":
        tips = gs.rng.choice([0, 5, 10, 15, 25])
        pay += tips
        extra = f" (incl. ${tips} in tips)" if tips else " (a customer asked for a 'surprise me'. You obliged.)"
    elif job.key == "cashier":
        gs.pantry["kit"] = gs.pantry.get("kit", 0) + 1
        extra = " +1 free meal kit."
    elif job.key == "salesman":
        if gs.rng.random() < 0.3:
            com = gs.rng.choice([120, 180, 250, 400])
            pay += com
            extra = f" You sold a car! +${com} commission."
        else:
            extra = " Lots of tire-kickers today."
    elif job.key in ("sailor", "sub_captain", "ship_captain"):
        gs.muscle = min(100, gs.muscle + 2)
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
    emp = employer(job.key)
    gs.tenure[emp] = gs.tenure.get(emp, 0) + 1
    if gs.tenure[emp] == PENSION_VEST and emp not in gs.pension_forfeit:
        extra += f" Your pension at {employer_name(emp)} is now VESTED (${pension_for(gs, emp)}/week once you leave)!"
    from .civic import after_shift
    after_shift(gs, performance)
    from .traits import train
    for t, xp in JOB_TRAINS.get(job.key, {}).items():
        train(gs, t, xp)
    from .military import MILITARY_JOBS
    if job.key in MILITARY_JOBS:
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
