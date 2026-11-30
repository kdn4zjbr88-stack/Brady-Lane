"""Deployments, combat missions, medals and the risk of not coming home."""
from __future__ import annotations

MISSIONS_PER_DEPLOYMENT = 3
DEPLOYMENT_PAY = 300
ENEMY = "Pubeville Raiders"

SOLDIER_MISSIONS = ["Hold the bridge at Shaft Falls", "Clear the Pubeville outpost", "Rescue the hostages at Nippleton",
                    "Defend the Genitopia border", "Capture the Raiders' flag"]
PILOT_MISSIONS = ["Air superiority over Labia Lakes", "Intercept the Raider bombers", "Escort the supply convoy",
                  "Dogfight over Scrotum City", "Shoot down the Raider ace"]

MEDALS = {  # name: (ribbon colors, charm bonus)
    "Deployment Ribbon": ([(60, 110, 60), (230, 200, 70), (60, 110, 60)], 2),
    "Bronze Star": ([(200, 40, 50), (240, 240, 240), (40, 60, 150)], 4),
    "Silver Star": ([(40, 60, 150), (240, 240, 240), (200, 40, 50)], 6),
    "Distinguished Flying Cross": ([(40, 60, 150), (240, 240, 240), (200, 40, 50), (240, 240, 240)], 6),
    "Purple Heart": ([(110, 40, 140), (240, 240, 240), (110, 40, 140)], 3),
    "Medal of Valor": ([(90, 160, 220), (240, 240, 240), (90, 160, 220)], 10),
}


def in_military(gs) -> bool:
    return gs.job in ("soldier", "pilot")


def mission_name(gs, i: int) -> str:
    names = PILOT_MISSIONS if gs.job == "pilot" else SOLDIER_MISSIONS
    return names[(gs.deployments * MISSIONS_PER_DEPLOYMENT + i) % len(names)]


def new_day(gs) -> None:
    if not in_military(gs):
        gs.deploy_orders_day = 0
        return
    if gs.deploy_orders_day:
        if gs.day - gs.deploy_orders_day >= 2:              # ignored orders for a whole day
            gs.say("You never reported for deployment. You're dishonorably discharged for going AWOL.")
            gs.adjust(mood=-25)
            gs.fame = max(0, gs.fame - 5)
            gs.job, gs.shifts, gs.deploy_orders_day, gs.discharged = None, 0, 0, True
        return
    if gs.shifts >= 2 and gs.rng.random() < 0.3:
        gs.deploy_orders_day = gs.day
        gs.say(f"DEPLOYMENT ORDERS: the {ENEMY} are threatening Genitopia. Report to Fort Genitopia by tomorrow!")


def award(gs, medal: str) -> None:
    gs.medals.append(medal)
    gs.fame = min(30, gs.fame + 3)
    gs.say(f"You were awarded the {medal}!")


def resolve_mission(gs, perf: float, hp_left: float) -> str:
    """Outcome of one combat mission. Returns 'ok', 'wounded' or 'kia'."""
    if hp_left <= 0:
        # you were hit: whether you make it depends on how hard you fought and how healthy you were
        if perf < 0.25 or gs.health < 35 or gs.rng.random() < 0.15:
            gs.death_cause = "killed in action"
            gs.say(f"You were hit and didn't make it home from \"{gs.mission_name_cache}\".")
            gs.die("killed in action")
            return "kia"
        award(gs, "Purple Heart")
        gs.adjust(health=-40, mood=-15)
        gs.say("You were wounded and medevaced out. You'll recover.")
        return "wounded"
    if perf < 0.2:
        # didn't do your duty: you left your unit exposed
        if gs.rng.random() < 0.4:
            gs.say("You froze under fire and your position was overrun.")
            gs.die("killed in action")
            return "kia"
        gs.adjust(mood=-15)
        gs.say("You barely did anything out there. Your sergeant is furious.")
        return "ok"
    if perf >= 0.85:
        award(gs, "Distinguished Flying Cross" if gs.job == "pilot" else "Silver Star")
    elif perf >= 0.6:
        award(gs, "Bronze Star")
    gs.adjust(mood=6)
    return "ok"


def start_deployment(gs) -> str | None:
    if not in_military(gs):
        return "Only soldiers and pilots get deployed."
    gs.deploy_orders_day = 0
    gs.mission_scores = []
    gs.say(f"You ship out to fight the {ENEMY}. {MISSIONS_PER_DEPLOYMENT} missions. Come home safe.")
    return None


def end_deployment(gs) -> None:
    scores = getattr(gs, "mission_scores", [])
    gs.deployments += 1
    gs.money += DEPLOYMENT_PAY
    award(gs, "Deployment Ribbon")
    if scores and min(scores) >= 0.9 and "Medal of Valor" not in gs.medals:
        award(gs, "Medal of Valor")
    gs.adjust(mood=20)
    gs.say(f"You're home! Deployment pay: ${DEPLOYMENT_PAY}. Mayor Johnson pins your medals on in Genitopia Square.")


def medal_charm(gs) -> int:
    return sum(MEDALS[m][1] for m in set(gs.medals))
