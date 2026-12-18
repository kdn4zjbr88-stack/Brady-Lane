"""Innate traits, rolled when you move to Genitopia. Nobody is good at everything.

Each trait is 1-10. They nudge a lot of things: making the Ballers or the football team, batting, academies,
gym gains, studying and good looks.
"""
from __future__ import annotations

TRAITS = {  # key: (name, what it helps)
    "athletic": ("Athleticism", "making sports teams, the gym, academies"),
    "power": ("Strength", "hitting for power, firefighting, the military"),
    "eye": ("Hand-eye", "timing your swing, aiming"),
    "speed": ("Speed", "running bases, police chases"),
    "smarts": ("Smarts", "university classes and quizzes"),
    "looks": ("Looks", "charm"),
}
WORDS = {1: "hopeless", 2: "poor", 3: "weak", 4: "below average", 5: "average", 6: "decent", 7: "good",
         8: "great", 9: "elite", 10: "freakish"}


def roll(rng) -> dict:
    """Roll a fresh set of traits. Totals stay in a fair band, so everyone gets strengths and weaknesses."""
    while True:
        t = {k: max(1, min(10, round(rng.gauss(5.5, 2.2)))) for k in TRAITS}
        if 30 <= sum(t.values()) <= 38:
            return t


def get(gs, key: str) -> int:
    return gs.traits.get(key, 5)


def bonus(gs, key: str) -> float:
    """-0.4 .. +0.5: how much a trait helps (5 is neutral)."""
    return (get(gs, key) - 5) / 10


def best(gs) -> str:
    k = max(gs.traits, key=gs.traits.get) if gs.traits else "athletic"
    return TRAITS[k][0]


def summary(gs) -> str:
    return " · ".join(f"{TRAITS[k][0]} {v}" for k, v in gs.traits.items())


def describe(gs) -> str:
    parts = [f"{TRAITS[k][0].lower()} {WORDS[v]}" for k, v in sorted(gs.traits.items(), key=lambda kv: -kv[1])]
    return "Your natural gifts: " + ", ".join(parts) + "."


# ---- getting better at things -------------------------------------------------------------
MAX = 10


def xp_needed(level: int) -> int:
    """Each level takes more practice than the last."""
    return 6 + level * 2


def train(gs, key: str, xp: int) -> None:
    """Add practice toward a trait. Levels up (to 10) once there's enough practice banked."""
    if gs.traits.get(key, 5) >= MAX:
        return
    gs.trait_xp[key] = gs.trait_xp.get(key, 0) + xp
    while gs.traits.get(key, 5) < MAX and gs.trait_xp[key] >= xp_needed(gs.traits.get(key, 5)):
        gs.trait_xp[key] -= xp_needed(gs.traits[key])
        gs.traits[key] = gs.traits.get(key, 5) + 1
        gs.adjust(mood=10)
        gs.say(f"LEVEL UP: your {TRAITS[key][0].lower()} is now {gs.traits[key]}/10! All that practice paid off.")


def progress(gs, key: str) -> str:
    lvl = gs.traits.get(key, 5)
    if lvl >= MAX:
        return f"{TRAITS[key][0]} 10 (maxed)"
    return f"{TRAITS[key][0]} {lvl} ({gs.trait_xp.get(key, 0)}/{xp_needed(lvl)} xp)"


# ways to train that aren't already part of another activity: (label, price, energy, {trait: xp}, blurb)
SESSIONS = {
    "tutor": ("Hire a private tutor", 40, 8, {"smarts": 4}, "An hour of one-on-one study"),
    "study": ("Study at the library", 0, 10, {"smarts": 2}, "Free, but slower"),
    "lift": ("Heavy lifting session", 15, 22, {"power": 4, "athletic": 1}, "Squats, deadlifts, bench"),
    "cardio": ("Cardio & agility class", 15, 20, {"athletic": 3, "speed": 1}, "Ladders, boxes, burpees"),
    "sprints": ("Sprint training", 15, 20, {"speed": 4, "athletic": 1}, "Coach Brick times your 40"),
    "facial": ("Spa facial & skincare", 30, 0, {"looks": 3}, "Glowing, dewy, devastating"),
    "darts": ("Play darts at the bar", 5, 4, {"eye": 2}, "Bullseye practice (with a drink)"),
}


def do_session(gs, key: str) -> str | None:
    label, price, energy, gains, _ = SESSIONS[key]
    free = (key in ("lift", "cardio", "sprints") and gs.job == "trainer")
    if not free and gs.money < price:
        return f"That costs ${price}."
    if energy and gs.energy < energy:
        return "You're too tired for that right now."
    if not free:
        gs.money -= price
    gs.adjust(energy=-energy, hygiene=-energy, mood=4)
    if key in ("lift", "cardio", "sprints"):
        gs.exercise(5 if key == "lift" else 2, 4)
    if key == "facial":
        gs.adjust(hygiene=30, mood=10)
    gs.say({"tutor": "Your tutor explains it three ways until it clicks. Brain: bigger.",
            "study": "Hours in the GU library. You learn things. You also nap a little.",
            "lift": "You grunt through a heavy session. Tomorrow you won't be able to sit down.",
            "cardio": "Brick runs you through ladders and box jumps until you see colors.",
            "sprints": "Sprint, rest, sprint. Brick's stopwatch says you're getting faster.",
            "facial": "Cucumbers on your eyes, mystery goo on your face. You emerge radiant.",
            "darts": "Thunk. Thunk. Bullseye! Rocco is mildly impressed."}[key])
    for t, xp in gains.items():
        train(gs, t, xp)
    gs.advance()
    return None
