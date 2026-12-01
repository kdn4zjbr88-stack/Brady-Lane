"""Deployments, combat missions, medals and the risk of not coming home."""
from __future__ import annotations

MISSIONS_PER_DEPLOYMENT = 3
DEPLOYMENT_PAY = 300
ENEMY = "Pubeville Raiders"

ARMY_JOBS = ("soldier", "pilot", "delta")
NAVY_JOBS = ("sailor", "navy_pilot", "sub_captain", "ship_captain", "seal")
MILITARY_JOBS = ARMY_JOBS + NAVY_JOBS
DEPLOY_PAY = {"soldier": 300, "pilot": 300, "sailor": 300, "navy_pilot": 450, "sub_captain": 450,
              "ship_captain": 450, "delta": 900, "seal": 900}
DEPLOY_SERVICE = 6          # a deployment counts as this many shifts toward your military pension

# special forces: you have to earn your way in
SPECIAL = {"delta": "army", "seal": "navy"}
SPECIAL_NAME = {"delta": "Delta Force", "seal": "the Navy SEALs"}
SPECIAL_DEPLOYMENTS = 3     # deployments completed in that branch
SPECIAL_MEDALS = 6          # medals and ribbons earned
SPECIAL_SUCCESS = 0.7       # average mission score over your career
# each deployment is 3 missions, and each mission is a different activity
MISSION_PLAN = {
    "soldier": ["combat", "convoy", "rescue"],
    "pilot": ["dogfight", "bombing", "intercept"],
    "navy_pilot": ["carrier", "seastrike", "landing"],
    "sub_captain": ["submarine", "stealth", "subhunt"],
    "ship_captain": ["naval", "antiair", "shore"],
    "sailor": ["antiair", "naval", "shore"],
    # Delta Force: hostage rescue, capture-or-kill raids on high-value targets, HALO parachute insertion
    "delta": ["hvt", "cqb", "halo"],
    # Navy SEALs: boarding ships at sea (VBSS), combat swimmer limpet-mine attacks, raids from the beach
    "seal": ["vbss", "limpet", "beachraid"],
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
    "hvt": ["Operation Night Owl: capture the Raider warlord", "Snatch the bomb maker", "Grab the Raider spymaster"],
    "cqb": ["Free the embassy hostages", "Retake the hijacked airliner terminal", "Clear the Raider safe house"],
    "halo": ["HALO jump behind enemy lines", "Night freefall into Pubeville", "High-altitude insertion"],
    "vbss": ["Board the hijacked tanker", "Seize the Raider weapons freighter", "Retake the cruise ship"],
    "limpet": ["Combat swimmers: mine the Raider harbor", "Sink the patrol boats at anchor", "Sabotage the fuel ships"],
    "beachraid": ["Beach landing: capture the Raider admiral", "Night raid on the island compound",
                  "Rescue the captured pilot from the coast"],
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
    "Delta Force Tab": ([(30, 30, 34), (200, 170, 70), (30, 30, 34)], 8),
    "SEAL Trident": ([(200, 170, 70), (30, 40, 80), (200, 170, 70)], 8),
}
SPECIAL_BADGE = {"delta": "Delta Force Tab", "seal": "SEAL Trident"}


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
            "sub_captain": "navy", "ship_captain": "navy", "delta": "delta", "seal": "seal"}.get(gs.job or "", "")


def career_success(gs) -> float:
    return sum(gs.career_scores) / len(gs.career_scores) if gs.career_scores else 0.0


def special_missing(gs, job: str) -> list[str]:
    """What you still need before you can try out for special forces (empty = qualified)."""
    br = SPECIAL[job]
    out = []
    deps = gs.branch_deployments.get(br, 0)
    if deps < SPECIAL_DEPLOYMENTS:
        out.append(f"{SPECIAL_DEPLOYMENTS} {'Army' if br == 'army' else 'Navy'} deployments ({deps} so far)")
    if len(gs.medals) < SPECIAL_MEDALS:
        out.append(f"{SPECIAL_MEDALS} medals ({len(gs.medals)} so far)")
    if career_success(gs) < SPECIAL_SUCCESS:
        out.append(f"a {int(SPECIAL_SUCCESS * 100)}% mission success record ({int(career_success(gs) * 100)}% now)")
    return out


def join_special(gs, job: str) -> None:
    """You made it: carry your rank over and pin on the badge."""
    key = RANK_KEY[job]
    best = max([gs.service.get(j, 0) for j in RANKS] + [0])
    gs.service[key] = max(gs.service.get(key, 0), best)
    old = gs.ranks.get(key, 0)
    for i, need in enumerate(THRESHOLDS[:len(RANKS[key])]):
        if gs.service[key] >= need:
            gs.ranks[key] = max(old, i)
    if SPECIAL_BADGE[job] not in gs.medals:
        gs.medals.append(SPECIAL_BADGE[job])
    gs.fame = min(30, gs.fame + 5)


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


def _ordinal(n: int) -> str:
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def award(gs, medal: str) -> None:
    gs.medals.append(medal)
    add_service(gs, 3)
    gs.fame = min(30, gs.fame + 3)
    n = gs.medals.count(medal)
    gs.say(f"You were awarded the {medal}!" + (f" That's your {_ordinal(n)} one: another star on the ribbon."
                                                 if n > 1 else ""))


def medal_counts(gs) -> list[tuple[str, int]]:
    """Each medal you hold and how many times you've earned it, in order of precedence."""
    return [(m, gs.medals.count(m)) for m in MEDALS if m in gs.medals]


def medal_summary(gs) -> str:
    return ", ".join(f"{m} x{n}" if n > 1 else m for m, n in medal_counts(gs))


def resolve_mission(gs, perf: float, hp_left: float) -> str:
    """Outcome of one combat mission. Returns 'ok', 'wounded' or 'kia'."""
    gs.career_scores.append(perf)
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
    from .jobs import employer
    emp = employer(gs.job)
    gs.branch_deployments[emp] = gs.branch_deployments.get(emp, 0) + 1
    gs.tenure[emp] = gs.tenure.get(emp, 0) + DEPLOY_SERVICE      # deployments count toward your pension
    pay = DEPLOY_PAY.get(gs.job, DEPLOYMENT_PAY)
    gs.money += pay
    add_service(gs, 5)
    award(gs, "Sea Service Ribbon" if in_navy(gs) else "Deployment Ribbon")
    if gs.job == "sub_captain" and "Submarine Dolphins" not in gs.medals:
        award(gs, "Submarine Dolphins")
    if scores and min(scores) >= 0.9 and "Medal of Valor" not in gs.medals:
        award(gs, "Medal of Valor")
    gs.adjust(mood=20)
    gs.say(f"You're home! Deployment pay: ${pay}. Mayor Johnson pins your medals on in Genitopia Square. "
           f"(+{DEPLOY_SERVICE} shifts of service toward your pension)")
    if gs.job in ("soldier", "pilot", "sailor", "navy_pilot", "sub_captain", "ship_captain"):
        job = "delta" if gs.job in ARMY_JOBS else "seal"
        if not special_missing(gs, job):
            gs.say(f"A quiet officer in plain clothes finds you: \"We've been watching. Ever thought about "
                   f"{SPECIAL_NAME[job]}?\" (You now qualify. Apply at the recruiting desk.)")


def medal_charm(gs) -> int:
    """Full charm for each kind of medal, plus a little for every repeat award."""
    return sum(MEDALS[m][1] + min(n - 1, 4) for m, n in medal_counts(gs))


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


RANK_KEY = {"delta": "soldier", "seal": "sailor"}     # special forces keep their parent branch's ranks


def branch(gs) -> str | None:
    if gs.job in RANK_KEY:
        return RANK_KEY[gs.job]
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
