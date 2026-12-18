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
JOB_DEPT = {"police": "police", "firefighter": "fire"}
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
    duties = DEPTS[dept]["duties"]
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
    return {"police": "police", "fire": "fire"}.get(dept_of(gs) or "", "")
