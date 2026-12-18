"""Genitopia PD and Genitopia Fire Dept: academies, a different duty every day, promotions and pensions.

You can't just walk in and get a badge. First you pass the academy (ACADEMY_SESSIONS training sessions, one a day,
each a mini-game you need to do well in). Then you're hired, and every shift is that day's duty. Good shifts earn
service points toward promotion; each rank pays more. Years of service build a public-service pension.
"""
from __future__ import annotations

ACADEMY_SESSIONS = 3
PASS_MARK = 0.45
RANK_PAY = 15
THRESHOLDS = [0, 5, 12, 20, 30, 42, 56, 72]

DEPTS = {
    "police": {
        "job": "police", "name": "Genitopia PD", "academy": "Police Academy",
        "ranks": ["Officer", "Senior Officer", "Corporal", "Sergeant", "Lieutenant", "Captain", "Deputy Chief",
                  "Chief of Police"],
        "duties": ["speedtrap", "chase", "lineup", "dispatch", "parking"],
    },
    "fire": {
        "job": "firefighter", "name": "Genitopia Fire Dept", "academy": "Fire Academy",
        "ranks": ["Probationary Firefighter", "Firefighter", "Engineer", "Lieutenant", "Captain", "Battalion Chief",
                  "Deputy Chief", "Fire Chief"],
        "duties": ["hose", "ladder", "cpr", "inspect", "hydrant"],
    },
}
JOB_DEPT = {"police": "police", "firefighter": "fire", "swat": "police"}
SWAT_DUTIES = ["mission:cqb", "mission:hvt"]          # hostage rescues and high-risk warrant raids
SWAT_TENURE = 40          # police shifts served
SWAT_RANK = 3             # Sergeant or above
SWAT_FITNESS = 11         # athleticism + strength
SWAT_PASS = 0.65          # score needed in the shoot/no-shoot selection course
SWAT_RETRY_DAYS = 3

# calls on patrol: (what happened, where it can happen, how to respond (first one is right), what happens next)
POLICE_CALLS = [
    ("Noise complaint", ["club", "apartments", "bushes"],
     ["Ask them to turn it down", "Arrest everyone at the party", "Call in SWAT"], "The music goes down. Everyone's happy."),
    ("Shoplifter in custody", ["grocery", "pharmacy", "boutique", "hardware"],
     ["Read them their rights and book them", "Let them keep it", "Tase the store manager"], "Booked and processed."),
    ("Bar fight", ["club", "casino"],
     ["Separate them and arrest the one who started it", "Bet on the big guy", "Join in"], "Fight broken up. One arrest."),
    ("Suspicious person", ["university", "chapel", "bowl", "exchange"],
     ["Talk to them calmly", "Tackle them immediately", "Ignore it"], "It's just Professor Fallopia looking for her keys."),
    ("Drunk driver reported", ["casino", "club", "ballpark"],
     ["Breathalyzer, then arrest", "Follow them home", "Wave them on"], "Over the limit. Arrested before anyone got hurt."),
    ("Burglar alarm", ["jeweler", "exchange", "office"],
     ["Secure the building and check every room", "Run in alone, yelling", "Wait for morning"], "False alarm. A raccoon."),
    ("Fender bender", ["diner", "dealer", "fire"],
     ["Take statements and write a report", "Arrest both drivers", "Leave, it's boring"], "Report filed. Nobody hurt."),
    ("Lost kid", ["grocery", "ballpark", "university"],
     ["Calm them down and find their parents", "Take them to the station and forget them", "Buy them a beer"],
     "Reunited with Mom. Big hug for you."),
]
FIRE_CALLS = [
    ("Structure fire", ["apartments", "diner", "hardware", "florist", "petshop", "studio", "office"], "spray",
     "Fire knocked down. Nobody hurt."),
    ("Kitchen fire", ["diner", "grocery"], "spray", "Out in time. Chef Bean owes you a burger."),
    ("Car fire", ["dealer", "casino", "ballpark"], "spray", "The car's toast, but the fire's out."),
    ("Cat stuck in a tree", ["petshop", "chapel", "university"],
     ["Raise the ladder and grab the cat", "Hose the cat down", "Shake the tree"], "Mr. Whiskers is safe. Mostly grateful."),
    ("Medical emergency", ["gym", "chapel", "casino", "bowl"],
     ["Start CPR and call the ambulance", "Offer them a cookie", "Wait and see"], "Pulse is back! They're going to make it."),
    ("Gas leak", ["apartments", "grocery", "office"],
     ["Evacuate and shut off the gas", "Light a match to find it", "Open a window and leave"], "Leak sealed. Building safe."),
]
PATROL_CALLS = 4
DUTY_NAMES = {
    "speedtrap": "Radar speed trap on Main Street", "chase": "Foot chase downtown", "lineup": "Suspect lineup",
    "dispatch": "Running dispatch", "parking": "Parking enforcement",
    "hose": "House fire on Elm Street", "ladder": "Ladder rescue", "cpr": "Medical call: CPR",
    "inspect": "Fire safety inspections", "hydrant": "Hydrant & hose drill",
}


def dept_of(gs) -> str | None:
    return JOB_DEPT.get(gs.job or "")


def duty_today(gs, dept: str) -> str:
    """A different duty every day (the list rotates, so tomorrow is never the same as today)."""
    duties = SWAT_DUTIES if dept == "swat" else DEPTS[dept]["duties"]
    return duties[gs.day % len(duties)]


def graduated(gs, dept: str) -> bool:
    return gs.academy.get(dept, 0) >= ACADEMY_SESSIONS


def academy_ready(gs, dept: str) -> str | None:
    if graduated(gs, dept):
        return "You already graduated."
    if gs.academy_day.get(dept) == gs.day:
        return "One academy session a day. Come back tomorrow, cadet."
    if gs.energy < 25:
        return "You're too tired for academy training."
    return None


def academy_done(gs, dept: str, perf: float) -> None:
    from .traits import bonus
    d = DEPTS[dept]
    gs.academy_day[dept] = gs.day
    key = "speed" if dept == "police" else "power"
    perf = min(1.0, perf + 0.1 * bonus(gs, "athletic") + 0.1 * bonus(gs, key))   # natural talent helps
    gs.adjust(energy=-15, hygiene=-15)
    gs.exercise(3, 2)
    from .traits import train
    train(gs, "athletic", 1)
    train(gs, key, 1)
    if perf >= PASS_MARK:
        gs.academy[dept] = gs.academy.get(dept, 0) + 1
        n = gs.academy[dept]
        if n >= ACADEMY_SESSIONS:
            gs.adjust(mood=25)
            gs.fame = min(30, gs.fame + 3)
            gs.say(f"GRADUATION! You passed the {d['academy']}. Apply at the front desk of the {d['name']}.")
        else:
            gs.adjust(mood=8)
            gs.say(f"{d['academy']} session passed ({int(perf * 100)}%). {n}/{ACADEMY_SESSIONS} done.")
    else:
        gs.adjust(mood=-6)
        gs.say(f"{d['academy']}: {int(perf * 100)}%. The instructor shakes their head. Failed. Try again tomorrow.")
    gs.advance()


def rank_index(gs, dept: str | None = None) -> int:
    dept = dept or dept_of(gs)
    return gs.civic_rank.get(dept, 0) if dept else 0


def rank_title(gs, dept: str | None = None) -> str:
    dept = dept or dept_of(gs)
    return DEPTS[dept]["ranks"][rank_index(gs, dept)] if dept else ""


def next_rank(gs) -> tuple[str, int] | None:
    dept = dept_of(gs)
    if not dept:
        return None
    i = rank_index(gs) + 1
    ranks = DEPTS[dept]["ranks"]
    return (ranks[i], THRESHOLDS[i]) if i < len(ranks) else None


def rank_pay(gs) -> int:
    return RANK_PAY * rank_index(gs)


def after_shift(gs, perf: float | None) -> None:
    """Service points: every shift counts, great shifts count double."""
    dept = dept_of(gs)
    if not dept:
        return
    pts = 1 + (1 if perf is not None and perf >= 0.8 else 0)
    gs.civic_points[dept] = gs.civic_points.get(dept, 0) + pts
    ranks = DEPTS[dept]["ranks"]
    while True:
        i = rank_index(gs, dept) + 1
        if i >= len(ranks) or gs.civic_points[dept] < THRESHOLDS[i]:
            break
        gs.civic_rank[dept] = i
        gs.adjust(mood=18)
        gs.fame = min(30, gs.fame + 2)
        gs.say(f"PROMOTED to {ranks[i]}! New stripes, +${RANK_PAY}/shift. The whole station cheers.")


def uniform(gs) -> str:
    if gs.job == "swat":
        return "delta"                                  # dark tactical gear
    return {"police": "police", "fire": "fire"}.get(dept_of(gs) or "", "")


# ---- SWAT -------------------------------------------------------------------------------
def swat_missing(gs) -> list[str]:
    from .traits import get
    out = []
    if gs.job not in ("police", "swat"):
        out.append("be a Genitopia PD officer")
    if gs.tenure.get("police", 0) < SWAT_TENURE:
        out.append(f"{SWAT_TENURE} shifts on the force ({gs.tenure.get('police', 0)} so far)")
    if gs.civic_rank.get("police", 0) < SWAT_RANK:
        out.append(f"the rank of {DEPTS['police']['ranks'][SWAT_RANK]}")
    if get(gs, "athletic") + get(gs, "power") < SWAT_FITNESS:
        out.append(f"athleticism + strength of {SWAT_FITNESS} (yours: {get(gs, 'athletic') + get(gs, 'power')})")
    return out


def swat_can_try(gs) -> str | None:
    if gs.job == "swat":
        return "You're already on SWAT."
    missing = swat_missing(gs)
    if missing:
        return "SWAT only takes veterans. You still need: " + "; ".join(missing) + "."
    if gs.day - gs.swat_try_day < SWAT_RETRY_DAYS:
        return f"You can retry selection on day {gs.swat_try_day + SWAT_RETRY_DAYS}."
    return None


def swat_selection_result(gs, perf: float) -> None:
    gs.swat_try_day = gs.day
    gs.adjust(energy=-25, hygiene=-25)
    if perf >= SWAT_PASS:
        gs.job, gs.shifts = "swat", 0
        gs.adjust(mood=30)
        gs.fame = min(30, gs.fame + 5)
        gs.say(f"You PASSED SWAT selection ({int(perf * 100)}%)! Black gear, a battering ram and a pay bump. "
               "Your rank and pension stay with the PD.")
    else:
        gs.adjust(mood=-12)
        gs.say(f"SWAT selection: {int(perf * 100)}%. You needed {int(SWAT_PASS * 100)}%. Try again in "
               f"{SWAT_RETRY_DAYS} days.")
    gs.advance()
