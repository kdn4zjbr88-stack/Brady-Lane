"""Ordinary Genitopians strolling the sidewalks, so the town feels alive.

They walk fixed loops around blocks or up and down the long streets; where each one is depends only on the clock,
so there's nothing to save. You can stop anyone for a quick hello.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

from .model import BODY_COLORS, HAIR_COLORS, NAMES_F, NAMES_M, Character

XS = [1226, 1374, 2626, 2774]                                   # vertical sidewalks
YS = [746, 894, 1626, 1774, 2526, 2674, 3366, 3514]             # horizontal sidewalks
COUNT = 30
GREETINGS = [
    "\"Morning! Lovely day in Genitopia.\"", "\"Have you tried the new pier? I caught a boot!\"",
    "\"Can't stop, I'm late for my Short & Curlies appointment.\"", "\"Go Ballers!\"",
    "\"The bus was ON TIME today. Mark the calendar.\"", "\"Nice outfit. Very... you.\"",
    "\"Did you hear? Mabel's melons are on sale.\"", "\"Don't step in that. Just trust me.\"",
    "\"I'm walking 10,000 steps. This is step 9,212.\"", "\"*waves enthusiastically*\"",
    "\"Is it me or is it hot out today?\"", "\"Watch out for Slick Rick, he'll sell you a pickup.\"",
    "\"My cousin is a Navy SEAL. Allegedly.\"", "\"Have a sexy day!\"",
]


@dataclass
class Walker:
    name: str
    look: Character
    route: list = field(default_factory=list)
    speed: float = 55.0
    offset: float = 0.0
    night_owl: bool = False


def _route(rng) -> list:
    if rng.random() < 0.55:                       # a loop around a block
        x1, x2 = sorted(rng.sample(XS, 2))
        y1, y2 = sorted(rng.sample(YS, 2))
        if rng.random() < 0.5:
            return [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]
        return [(x1, y1), (x1, y2), (x2, y2), (x2, y1)]
    y = rng.choice(YS)                            # strolling the length of a street and back
    a, b = sorted((rng.randint(60, 1700), rng.randint(1800, 3440)))
    return [(a, y), (b, y)]


def make_townsfolk(seed: int = 77) -> list[Walker]:
    rng = random.Random(seed)
    accs = ["", "", "", "cap", "redcap", "sunglasses", "headband", "glasses", "bow", "cowboyhat", "tophat", "bowtie"]
    out = []
    for i in range(COUNT):
        kind = rng.choice(("penis", "vagina"))
        name = rng.choice(NAMES_M if kind == "penis" else NAMES_F)
        look = Character(kind, name, rng.choice(list(BODY_COLORS)), rng.choice(list(HAIR_COLORS)), rng.choice(accs))
        out.append(Walker(name, look, _route(rng), rng.uniform(45, 75), rng.uniform(0, 5000), i % 3 == 0))
    return out


def position(w: Walker, ticks: int) -> tuple[float, float]:
    pts = w.route + [w.route[0]]
    segs = [math.dist(a, b) for a, b in zip(pts, pts[1:])]
    d = (ticks / 1000 * w.speed + w.offset) % sum(segs)
    for (a, b), L in zip(zip(pts, pts[1:]), segs):
        if d <= L:
            t = d / L
            return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        d -= L
    return pts[0]


def out_now(w: Walker, gs) -> bool:
    """Most people head home after dark; the night owls keep wandering."""
    return gs.slot < 2 or w.night_owl or (gs.slot == 2 and hash(w.name + w.look.body_color) % 2 == 0)


def greet(gs, w: Walker) -> str | None:
    line = random.Random(gs.day * 31 + hash(w.name) % 997).choice(GREETINGS)
    gs.say(f"{w.name}: {line}")
    gs.adjust(mood=1)
    return None


# ---- flirting with strangers ------------------------------------------------------------------
def partner_for(w: Walker):
    """The townsperson as a dating partner (every Genitopian is an adult)."""
    from .model import BIOS, VIBES, Partner
    rng = random.Random(w.name + w.look.body_color + w.look.hair_color)
    return Partner(name=w.name, age=rng.randint(21, 48), anatomy=w.look.kind, vibe=rng.choice(VIBES),
                   bio=rng.choice(BIOS), chemistry=round(rng.uniform(0.35, 1.0), 2),
                   sti_risk=round(rng.uniform(0.03, 0.3), 2), skin=w.look.body_color,
                   hair=w.look.hair_color if w.look.hair_color != "Gray" else "Black")


def flirt(gs, w: Walker) -> bool | str:
    """True if they're into you, False if not, or an error string."""
    if gs.folk_flirts.get(w.name) == gs.day:
        return f"You already tried your luck with {w.name} today."
    gs.folk_flirts[w.name] = gs.day
    p = partner_for(w)
    chance = 0.15 + gs.charm / 150 + p.chemistry * 0.25 + (0.1 if 15 <= gs.drunk < 70 else 0)
    if gs.hygiene < 30:
        chance -= 0.25
    if gs.rng.random() < chance:
        gs.adjust(mood=8)
        gs.say(f"You flirt with {w.name} ({p.age}, {p.vibe.lower()}). They bite their lip: \"Your place or mine?\"")
        if p.name not in [m.name for m in gs.matches]:
            gs.add_match(p)
        return True
    gs.adjust(mood=-4)
    gs.say(f"{w.name}: " + gs.rng.choice(["\"Haha... no. But thanks!\"", "\"I'm late for something. Forever.\"",
                                          "\"Did you just wink at me?\" They walk faster.",
                                          "\"Nice try. Maybe shower first?\"" if gs.hygiene < 50 else
                                          "\"You're cute, but I'm seeing someone.\""]))
    return False


def go_home_with(gs, w: Walker, place: str) -> None:
    gs.date, gs.date_place = partner_for(w), place
    where = "your bedroom" if place == "home" else "their apartment (the Apartments building)"
    gs.say(f"{w.name} gives you a look. \"Meet me at {where}.\" Things are heating up...")
