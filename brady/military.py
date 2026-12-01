"""Deployments, combat missions, medals and the risk of not coming home."""
from __future__ import annotations

MISSIONS_PER_DEPLOYMENT = 3
DEPLOYMENT_PAY = 300
ENEMY = "Pubeville Raiders"

ARMY_JOBS = ("soldier", "pilot")
NAVY_JOBS = ("sailor", "navy_pilot", "sub_captain", "ship_captain")
MILITARY_JOBS = ARMY_JOBS + NAVY_JOBS
DEPLOY_PAY = {"soldier": 300, "pilot": 300, "sailor": 300, "navy_pilot": 450, "sub_captain": 450,
              "ship_captain": 450}
# each deployment is 3 missions, and each mission is a different activity
MISSION_PLAN = {
    "soldier": ["combat", "convoy", "rescue"],
    "pilot": ["dogfight", "bombing", "intercept"],
    "navy_pilot": ["carrier", "seastrike", "landing"],
    "sub_captain": ["submarine", "stealth", "subhunt"],
    "ship_captain": ["naval", "antiair", "shore"],
    "sailor": ["antiair", "naval", "shore"],
}
MISSION_NAMES = {
    "combat": ["Hold the bridge at Shaft Falls", "Defend the Genitopia border", "Clear the Pubeville outpost"],
    "convoy": ["Escort the supply convoy", "Guard the fuel trucks to Nippleton", "Protect the medical convoy"],
    "rescue": ["Rescue the hostages at Nippleton", "Free the captured villagers", "Extract the downed pilots"],
    "dogfight": ["Air superiority over Labia Lakes", "Dogfight over Scrotum City", "Shoot down the Raider ace"],
    "bombing": ["Bomb the Raider tank column", "Destroy the Pubeville fuel depot", "Knock out the Raider radar sites"],
    "intercept": ["Intercept the Raider bombers", "Stop the night raid on Genitopia", "Turn back the bomber wave"],
    "carrier": ["Sweep the skies over Genitopia Bay", "Defend the carrier group", "Fly cover for the fleet"],
    "seastrike": ["Strike the Raider fleet", "Sink the Raider gunboats from the air", "Hit the Raider supply ships"],
    "landing": ["Land on the USS Big Johnson in a storm", "Night trap on a pitching deck", "Low-fuel recovery"],
    "submarine": ["Torpedo the Raider supply ships", "Break the blockade of Genitopia Bay", "Sink the Raider flagship"],
    "stealth": ["Silent run through the Pubeville minefield", "Slip past the sonar picket", "Sneak into Raider waters"],
    "subhunt": ["Hunt the Raider sub 'Black Snake'", "Duel the Black Snake", "Finish off the Black Snake"],
    "naval": ["Duel the Raider gunboats", "Hold the line at Nipple Point", "Battle for Genitopia Bay"],
    "antiair": ["Shield the convoy from dive bombers", "Air defense at Nipple Point", "Fight off the air raid"],
    "shore": ["Shell the Raider island fortress", "Bombard the Pubeville coast guns", "Knock out the cliff bunkers"],
}

MEDALS = {  # name: (ribbon colors, charm bonus)
    "Deployment Ribbon": ([(60, 110, 60), (230, 200, 70), (60, 110, 60)], 2),
    "Bronze Star": ([(200, 40, 50), (240, 240, 240), (40, 60, 150)], 4),
    "Silver Star": ([(40, 60, 150), (240, 240, 240), (200, 40, 50)], 6),
    "Distinguished Flying Cross": ([(40, 60, 150), (240, 240, 240), (200, 40, 50), (240, 240, 240)], 6),
    "Purple Heart": ([(110, 40, 140), (240, 240, 240), (110, 40, 140)], 3),
    "Medal of Valor": ([(90, 160, 220), (240, 240, 240), (90, 160, 220)], 10),
    "Sea Service Ribbon": ([(40, 50, 110), (230, 200, 70), (40, 50, 110)], 2),
    "Navy Cross": ([(40, 50, 110), (240, 240, 240), (40, 50, 110)], 7),
    "Submarine Dolphins": ([(230, 190, 70), (40, 50, 110), (230, 190, 70)], 5),
}


def in_military(gs) -> bool:
    return gs.job in MILITARY_JOBS


def in_navy(gs) -> bool:
    return gs.job in NAVY_JOBS


def base_name(gs) -> str:
    return "Port Genitopia" if in_navy(gs) else "Fort Genitopia"


def mission_kind(gs, i: int = 0) -> str:
    plan = MISSION_PLAN.get(gs.job, MISSION_PLAN["soldier"])
    return plan[i % len(plan)]


def mission_name(gs, i: int) -> str:
    names = MISSION_NAMES[mission_kind(gs, i)]
    return names[gs.deployments % len(names)]


def uniform_for(gs) -> str:
    """Which uniform the art draws for your job ("" when you're a civilian)."""
    return {"soldier": "soldier", "pilot": "pilot", "navy_pilot": "navypilot", "sailor": "sailor",
            "sub_captain": "navy", "ship_captain": "navy"}.get(gs.job or "", "")


def new_day(gs) -> None:
    if not in_military(gs):
        gs.deploy_orders_day = 0
        return
    if gs.deploy_orders_day:
        if gs.day - gs.deploy_orders_day >= 2:              # ignored orders for a whole day
            gs.say("You never reported for deployment. You're dishonorably discharged for going AWOL. "
                   "Your military pension is forfeited.")
            from .jobs import employer
            gs.pension_forfeit.append(employer(gs.job))
            gs.adjust(mood=-25)
            gs.fame = max(0, gs.fame - 5)
            gs.job, gs.shifts, gs.deploy_orders_day, gs.discharged = None, 0, 0, True
        return
    if gs.shifts >= 2 and gs.rng.random() < 0.3:
        gs.deploy_orders_day = gs.day
        gs.say(f"DEPLOYMENT ORDERS: the {ENEMY} are threatening Genitopia. Report to {base_name(gs)} by tomorrow!")


def award(gs, medal: str) -> None:
    gs.medals.append(medal)
    add_service(gs, 3)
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
        gs.say("You barely did anything out there. Your commanding officer is furious.")
        return "ok"
    add_service(gs, 2 + (2 if perf >= 0.85 else 0))
    if perf >= 0.85:
        award(gs, "Distinguished Flying Cross" if gs.job in ("pilot", "navy_pilot")
              else "Navy Cross" if in_navy(gs) else "Silver Star")
    elif perf >= 0.6:
        award(gs, "Bronze Star")
    gs.adjust(mood=6)
    return "ok"


def start_deployment(gs) -> str | None:
    if not in_military(gs):
        return "Only soldiers, pilots and the Navy get deployed."
    gs.deploy_orders_day = 0
    gs.mission_scores = []
    gs.on_deployment = True
    gs.adjust(energy=20, fullness=20, hydration=30)       # a hot meal and a night's sleep before shipping out
    how = {"sub_captain": "Your submarine slips out of Port Genitopia and dives",
           "ship_captain": "Your destroyer steams out of Genitopia Bay",
           "sailor": "Your warship steams out of Genitopia Bay",
           "navy_pilot": "You fly out to the carrier USS Big Johnson"}.get(gs.job, "You ship out")
    gs.say(f"{how} to fight the {ENEMY}. {MISSIONS_PER_DEPLOYMENT} missions. Come home safe.")
    return None


def end_deployment(gs) -> None:
    scores = getattr(gs, "mission_scores", [])
    gs.on_deployment = False
    gs.deployments += 1
    pay = DEPLOY_PAY.get(gs.job, DEPLOYMENT_PAY)
    gs.money += pay
    add_service(gs, 5)
    award(gs, "Sea Service Ribbon" if in_navy(gs) else "Deployment Ribbon")
    if gs.job == "sub_captain" and "Submarine Dolphins" not in gs.medals:
        award(gs, "Submarine Dolphins")
    if scores and min(scores) >= 0.9 and "Medal of Valor" not in gs.medals:
        award(gs, "Medal of Valor")
    gs.adjust(mood=20)
    gs.say(f"You're home! Deployment pay: ${pay}. Mayor Johnson pins your medals on in Genitopia Square.")


def medal_charm(gs) -> int:
    return sum(MEDALS[m][1] for m in set(gs.medals))


# ---- ranks and promotions -----------------------------------------------------------
RANKS = {
    "soldier": ["Private", "Corporal", "Sergeant", "Staff Sergeant", "Lieutenant", "Captain", "Major", "Colonel",
                "General"],
    "pilot": ["Second Lieutenant", "First Lieutenant", "Captain", "Major", "Lieutenant Colonel", "Colonel",
              "Brigadier General", "General"],
    "sailor": ["Seaman Recruit", "Seaman Apprentice", "Seaman", "Petty Officer 3rd Class", "Petty Officer 2nd Class",
               "Petty Officer 1st Class", "Chief Petty Officer", "Master Chief Petty Officer"],
}
NAVY_OFFICER = ["Ensign", "Lieutenant (junior grade)", "Lieutenant", "Lieutenant Commander", "Commander", "Captain",
                "Rear Admiral", "Vice Admiral", "Admiral"]
for _job in ("navy_pilot", "sub_captain", "ship_captain"):
    RANKS[_job] = NAVY_OFFICER
THRESHOLDS = [0, 6, 14, 24, 36, 50, 66, 84, 104]
RANK_PAY = 20
# insignia drawn on the uniform: (kind, count)
INSIGNIA = {
    "Private": None, "Corporal": ("chevron", 2), "Sergeant": ("chevron", 3), "Staff Sergeant": ("chevron", 4),
    "Second Lieutenant": ("goldbar", 1), "Lieutenant": ("silverbar", 1), "First Lieutenant": ("silverbar", 1),
    "Captain": ("silverbar", 2), "Major": ("leaf", 1), "Lieutenant Colonel": ("leaf", 2), "Colonel": ("eagle", 1),
    "Brigadier General": ("star", 1), "General": ("star", 4),
}
NAVY_INSIGNIA = {
    "Seaman Recruit": None, "Seaman Apprentice": ("chevron", 1), "Seaman": ("chevron", 2),
    "Petty Officer 3rd Class": ("anchor", 1), "Petty Officer 2nd Class": ("anchor", 2),
    "Petty Officer 1st Class": ("anchor", 3), "Chief Petty Officer": ("anchor", 4),
    "Master Chief Petty Officer": ("anchor", 5),
    "Ensign": ("goldbar", 1), "Lieutenant (junior grade)": ("silverbar", 1), "Lieutenant": ("silverbar", 2),
    "Lieutenant Commander": ("leaf", 1), "Commander": ("leaf", 2), "Captain": ("eagle", 1),
    "Rear Admiral": ("star", 2), "Vice Admiral": ("star", 3), "Admiral": ("star", 4),
}


def branch(gs) -> str | None:
    return gs.job if gs.job in RANKS else None


def rank_index(gs, br: str | None = None) -> int:
    br = br or branch(gs)
    return gs.ranks.get(br, 0) if br else 0


def rank_title(gs, br: str | None = None) -> str:
    br = br or branch(gs)
    return RANKS[br][rank_index(gs, br)] if br else ""


def next_rank(gs) -> tuple[str, int] | None:
    br = branch(gs)
    if not br:
        return None
    i = rank_index(gs) + 1
    if i >= len(RANKS[br]):
        return None
    return RANKS[br][i], THRESHOLDS[i]


def add_service(gs, points: int) -> None:
    br = branch(gs)
    if not br or points <= 0:
        return
    gs.service[br] = gs.service.get(br, 0) + points
    while True:
        i = rank_index(gs) + 1
        if i >= len(RANKS[br]) or gs.service[br] < THRESHOLDS[i]:
            break
        gs.ranks[br] = i
        title = RANKS[br][i]
        gs.adjust(mood=20)
        gs.fame = min(30, gs.fame + 2)
        gs.say(f"PROMOTED to {title}! New insignia on your uniform and +${RANK_PAY}/shift. Salute!")


def insignia(gs):
    br = branch(gs)
    if not br:
        return None
    return (NAVY_INSIGNIA if br in NAVY_JOBS else INSIGNIA).get(rank_title(gs))
