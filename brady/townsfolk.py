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
