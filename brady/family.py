"""Your kids as grown-ups: at 18 they become a penis or a vagina (adults, like you), move out, and over the years
may find a partner and have kids of their own. Visit them at their house in The Bushes.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .model import BODY_COLORS, HAIR_COLORS, NAMES_F, NAMES_M, Baby, Character

PARTNER_AFTER = 4         # days on their own before they might settle down
GRANDKID_AFTER = 6        # days with a partner before grandkids might arrive
MAX_GRANDKIDS = 3


@dataclass
class GrownKid:
    name: str
    kind: str
    skin: str
    hair: str
    lot: str = ""                    # their house in The Bushes ("" = an apartment downtown)
    moved_day: int = 0
    partner: dict | None = None      # {"name", "kind", "skin", "hair", "since"}
    grandkids: list = field(default_factory=list)   # Baby records (their parents raise them)
    closeness: float = 80
    last_visit: int = 0
    visits_today: list = field(default_factory=list)

    @property
    def look(self) -> Character:
        return Character(self.kind, self.name, self.skin, self.hair)

    @property
    def partner_look(self) -> Character | None:
        p = self.partner
        return Character(p["kind"], p["name"], p["skin"], p["hair"]) if p else None


def come_of_age(gs) -> None:
    """Your kid turns 18: they grow into an adult penis or vagina and move out."""
    from . import bushes
    b = gs.baby
    kind = gs.rng.choice(("penis", "vagina"))
    lots = bushes.free_lots(gs)
    lot = gs.rng.choice(lots).key if lots else ""
    kid = GrownKid(b.name, kind, b.skin, b.hair, lot=lot, moved_day=gs.day, closeness=40 + b.happiness * 0.5,
                   last_visit=gs.day)
    gs.grown.append(kid)
    gs.baby = None
    gs.bills = [x for x in gs.bills if x.key != "support"]
    gs.adjust(mood=25)
    where = (f"into {bushes.LOT_BY_KEY[lot].name} in The Bushes. Go visit!" if lot
             else "into a downtown apartment.")
    gs.say(f"HAPPY 18TH BIRTHDAY, {b.name.upper()}! They've grown up into a fine young {kind}, all grown up. "
           f"They pack their things and move out {where} (You can have another baby now, if you want.)")


def new_day(gs) -> None:
    for kid in gs.grown:
        kid.visits_today = []
        away = gs.day - kid.last_visit
        if away > 5:
            kid.closeness = max(0.0, kid.closeness - 2)
            if away % 6 == 0:
                gs.say(f"{kid.name} calls: \"You never come by anymore...\"")
        if not kid.partner and gs.day - kid.moved_day >= PARTNER_AFTER and gs.rng.random() < 0.12:
            pk = gs.rng.choice(("penis", "vagina"))
            name = gs.rng.choice(NAMES_M if pk == "penis" else NAMES_F)
            kid.partner = {"name": name, "kind": pk, "skin": gs.rng.choice(list(BODY_COLORS)),
                           "hair": gs.rng.choice([h for h in HAIR_COLORS if h != "Gray"]), "since": gs.day}
            gs.say(f"{kid.name} has a new partner: {name}! They want you to come over and meet them.")
        elif (kid.partner and len(kid.grandkids) < MAX_GRANDKIDS
              and gs.day - kid.partner["since"] >= GRANDKID_AFTER and gs.rng.random() < 0.08):
            name = gs.rng.choice(["Rory", "Mo", "Kit", "Jojo", "Sky", "Bee", "Ace", "Lou", "Nova", "Pip"])
            parent = kid.look if kid.kind == "vagina" else kid.partner_look
            gk = Baby(name=name, skin=parent.body_color, hair=gs.rng.choice((kid.hair, kid.partner["hair"])),
                      onesie=gs.rng.choice(["Sky", "Bubblegum", "Mint", "Sunny", "Lilac"]), born_day=gs.day)
            kid.grandkids.append(gk)
            gs.adjust(mood=25)
            gs.say(f"{kid.name} and {kid.partner['name']} had a baby: {name}! You're a GRANDPARENT!")
        for gk in kid.grandkids:                      # grandkids grow up too (their parents do the diapers)
            from .baby import stage_of
            gk.stage = min(4, stage_of(gs.day - gk.born_day))


def find(gs, name: str) -> GrownKid | None:
    return next((k for k in gs.grown if k.name == name), None)


def _visit(gs, kid: GrownKid, what: str, closeness: int, mood: int) -> bool:
    if what in kid.visits_today:
        return False
    kid.visits_today.append(what)
    kid.closeness = min(100.0, kid.closeness + closeness)
    kid.last_visit = gs.day
    gs.adjust(mood=mood)
    return True


def chat(gs, kid: GrownKid) -> str | None:
    if not _visit(gs, kid, "chat", 8, 8):
        return "You already caught up today."
    topic = gs.rng.choice(["their job", "the neighbors' loud parties", "how you embarrassed them in 6th grade",
                           "their plans for the yard", "Genitopia gossip", "whether you're eating enough"])
    gs.say(f"You and {kid.name} catch up over coffee, talking about {topic}.")
    return None


def dinner(gs, kid: GrownKid) -> str | None:
    if not _visit(gs, kid, "dinner", 12, 12):
        return "You already had dinner together today."
    who = f" and {kid.partner['name']}" if kid.partner else ""
    gs.adjust(fullness=45, hydration=10)
    gs.say(f"Family dinner with {kid.name}{who}. They made your old recipe and it's... better than yours.")
    gs.advance()
    return None


def give_money(gs, kid: GrownKid) -> str | None:
    if gs.money < 100:
        return "You need $100 to help them out."
    if not _visit(gs, kid, "money", 10, 5):
        return "You already helped them out today."
    gs.money -= 100
    gs.say(f"You slip {kid.name} $100. \"You didn't have to...\" They take it.")
    return None


def babysit(gs, kid: GrownKid) -> str | None:
    if not kid.grandkids:
        return "No grandkids yet!"
    if gs.energy < 15:
        return "Too tired to keep up with the grandkids."
    if not _visit(gs, kid, "babysit", 15, 18):
        return "You already babysat today."
    names = " and ".join(g.name for g in kid.grandkids)
    gs.adjust(energy=-15)
    gs.say(f"You babysit {names} so {kid.name} gets a night off. Spoiled rotten, sugared up, returned happy.")
    gs.advance()
    return None
