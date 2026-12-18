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
