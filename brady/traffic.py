"""Cars driving Genitopia's streets: everyday traffic, speeders the police can pull over, and stolen cars that run.

Cars follow the road grid: the long east-west avenues and the two north-south streets, keeping to the right-hand
lane and sometimes turning at intersections.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field

H_ROADS = [820, 1700, 2600, 3440]          # centre lines of the east-west roads
V_ROADS = [1300, 2700]                     # centre lines of the north-south roads
LANE = 24
X_RANGE = (40, 3460)
Y_RANGE = (820, 3440)                      # the north-south roads run between the first and last avenues
COLORS = [(200, 60, 60), (60, 110, 190), (230, 200, 70), (240, 240, 240), (40, 40, 46), (90, 160, 100),
          (170, 120, 200), (230, 130, 60), (130, 130, 140)]
SPEED_LIMIT = 35
MPH = 8                                    # px/s per mph


@dataclass
class Car:
    x: float
    y: float
    dx: int
    dy: int
    speed: float                           # px/s
    color: tuple
    kind: str = "civilian"                 # civilian / speeder / stolen
    stopped: bool = False
    drunk: bool = False
    near_time: float = 0.0                 # how long the police have been right behind them
    rng: random.Random = field(default_factory=random.Random, repr=False)

    @property
    def mph(self) -> int:
        return int(self.speed / MPH)

    @property
    def pos(self) -> tuple[float, float]:
        """Where the car is drawn: in the right-hand lane."""
        return self.x - self.dy * LANE, self.y + self.dx * LANE

    @property
    def heading(self) -> float:
        """Degrees for car_top (0 = pointing right, 90 = up)."""
        return {(1, 0): 0, (-1, 0): 180, (0, -1): 90, (0, 1): -90}.get((self.dx, self.dy), 0)


def spawn(rng, kind="civilian") -> Car:
    if rng.random() < 0.7:
        y = rng.choice(H_ROADS)
        car = Car(rng.uniform(*X_RANGE), y, rng.choice((-1, 1)), 0, 0, rng.choice(COLORS), kind)
    else:
        x = rng.choice(V_ROADS)
        car = Car(x, rng.uniform(*Y_RANGE), 0, rng.choice((-1, 1)), 0, rng.choice(COLORS), kind)
    mph = {"civilian": rng.randint(25, 34), "speeder": rng.choice([44, 48, 52, 58, 63]),
           "stolen": 52}[kind]
    car.speed = mph * MPH
    car.drunk = kind == "speeder" and rng.random() < 0.3
    car.rng = random.Random(rng.random())
    return car


def step(car: Car, dt: float) -> None:
    if car.stopped:
        return
    ox, oy = car.x, car.y
    car.x += car.dx * car.speed * dt
    car.y += car.dy * car.speed * dt
    rng = car.rng
    turn_odds = 0.55 if car.kind == "stolen" else 0.3
    if car.dy == 0:                                         # on an avenue: maybe turn at a cross street
        for vx in V_ROADS:
            if min(ox, car.x) <= vx <= max(ox, car.x) and rng.random() < turn_odds:
                options = [d for d in (-1, 1) if Y_RANGE[0] <= car.y + d * 200 <= Y_RANGE[1]]
                if options:
                    car.x, car.dx, car.dy = vx, 0, rng.choice(options)
                break
        if not X_RANGE[0] <= car.x <= X_RANGE[1]:
            car.x = min(max(car.x, X_RANGE[0]), X_RANGE[1])
            car.dx = -car.dx
    else:                                                   # on a cross street: maybe turn onto an avenue
        for hy in H_ROADS:
            if min(oy, car.y) <= hy <= max(oy, car.y):
                if hy in Y_RANGE or rng.random() < turn_odds:     # the street ends here: must turn
                    car.y, car.dy, car.dx = hy, 0, rng.choice((-1, 1))
                break
        if not Y_RANGE[0] <= car.y <= Y_RANGE[1]:
            car.y = min(max(car.y, Y_RANGE[0]), Y_RANGE[1])
            car.dy = -car.dy


def make_traffic(n: int = 14, seed: int = 9) -> list[Car]:
    rng = random.Random(seed)
    return [spawn(rng) for _ in range(n)]
