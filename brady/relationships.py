"""Going steady, getting engaged and getting married.

Your sweetheart can be a Genitopia resident (an Npc) or someone you met on Spark or at the club
(a Partner). Both have a .name and a .look, so everything here works with either.
"""
from __future__ import annotations

GIFTS = {  # name: (price, affection, shop)
    "Roses": (25, 8, "florist"),
    "Chocolates": (15, 5, "florist"),
    "Teddy bear": (35, 10, "florist"),
    "Necklace": (120, 25, "jeweler"),
}
RING_PRICE = 400
WEDDING_PRICE = 200
DAILY_SPOUSE_INCOME = 25


# ---- who is who ------------------------------------------------------------------------
def is_npc(who) -> bool:
    return hasattr(who, "key") and hasattr(who, "daily")


def npc(gs):
    """Your partner if they're a town resident (used for drawing them at home etc.)."""
    from .npcs import NPC_BY_KEY
    return NPC_BY_KEY.get(gs.partner_key) if gs.partner_key else None


def current(gs):
    """Your boyfriend/girlfriend/fiance(e)/spouse, resident or not."""
    if not gs.relationship:
        return None
    return npc(gs) or gs.partner_obj


def affection(gs, who) -> int:
    if is_npc(who):
        from .npcs import affection as npc_aff
        return npc_aff(gs, who)
    return gs.affection.get(f"p:{who.name}", int(30 + who.chemistry * 30))


def change(gs, who, amount: int) -> None:
    if is_partner(gs, who):                   # how they feel about you shapes the relationship too
        bump(gs, amount / 2)
    if is_npc(who):
        from .npcs import change_affection
        change_affection(gs, who, amount)
    else:
        gs.affection[f"p:{who.name}"] = max(0, min(100, affection(gs, who) + amount))


def title(who, rel: str) -> str:
    male = who.look.kind == "penis"
    return {"dating": "boyfriend" if male else "girlfriend",
            "engaged": "fiance" if male else "fiancee",
            "married": "husband" if male else "wife"}.get(rel, "")


def ask_word(who) -> str:
    return "boyfriend" if who.look.kind == "penis" else "girlfriend"


def is_partner(gs, who) -> bool:
    cur = current(gs)
    return cur is not None and cur.name == who.name


def _set_partner(gs, who) -> None:
    if is_npc(who):
        gs.partner_key, gs.partner_obj = who.key, None
    else:
        gs.partner_key, gs.partner_obj = None, who
    gs.relationship = "dating"
    gs.together_since = gs.last_partner_chat = gs.last_quality = gs.day
    gs.rel_health = 65
    gs.wish, gs.quarrel = "", ""


def _clear_partner(gs) -> None:
    if gs.living_together:
        gs.say("They pack their things and move out. The apartment feels very quiet.")
    gs.partner_key, gs.partner_obj, gs.relationship = None, None, ""
    gs.living_together = False
    gs.rel_health, gs.wish, gs.quarrel = 0, "", ""


MOVE_IN_AFFECTION = 75
MOVE_IN_DAYS = 2


def can_move_in(gs, who) -> bool:
    return is_partner(gs, who) and not gs.living_together


def move_in(gs, who) -> str | None:
    if not is_partner(gs, who):
        return "You need to be in a relationship first."
    if gs.living_together:
        return "You already live together!"
    gs.living_together = True
    change(gs, who, 10)
    bump(gs, 10)
    gs.adjust(mood=20)
    gs.say(f"{who.name} moves in with you! Two toothbrushes in the cup. They'll be home after their morning shift, "
           "split the rent and help out around the house.")
    return None


def can_ask(gs, who) -> bool:
    if is_npc(who) and who.decline:
        return False
    return not gs.relationship


# ---- asking someone out -------------------------------------------------------------------
def _accept(gs, who) -> None:
    _set_partner(gs, who)
    change(gs, who, 10)
    gs.adjust(mood=25)
    gs.say(f"{who.name}: \"YES! I'm your {title(who, 'dating')} now!\" It's official. Genitopia's newest couple.")


def _turn_down(gs, who, line: str) -> None:
    change(gs, who, -5)
    gs.adjust(mood=-6)
    gs.say(f"{who.name}: \"{line}\"")


def ask_out(gs, who) -> str | None:
    """Asking while talking normally: needs real affection."""
    if is_npc(who) and who.decline:
        return None
    if gs.relationship and not is_partner(gs, who):
        return "You're already in a relationship. Don't be that person."
    if is_partner(gs, who):
        return "You're already together!"
    if affection(gs, who) < 70:
        _turn_down(gs, who, "I really like you... but I'm not ready to be official yet.")
        return None
    _accept(gs, who)
    return None


def ask_after_hookup(gs, who) -> str | None:
    """Popping the question in bed. Chemistry and charm matter more than history here."""
    if not can_ask(gs, who):
        return "You're already in a relationship."
    times = getattr(who, "times", 1)
    if is_npc(who):
        chance = 0.25 + affection(gs, who) / 120 + gs.charm / 300
    else:
        chance = 0.3 + who.chemistry * 0.4 + gs.charm / 300 + (0.1 if times > 1 else 0)
    if gs.rng.random() < chance:
        _accept(gs, who)
    else:
        _turn_down(gs, who, gs.rng.choice([
            "Whoa, that was fun, but... let's not label it yet, okay?",
            "You're sweet. Ask me again after a few more nights like this.",
            "I'm not really looking for anything serious right now. But stay for breakfast?"]))
    return None


# ---- gifts, rings, proposals, weddings ------------------------------------------------------
def give_gift(gs, who, gift: str) -> str | None:
    if gs.gifts.get(gift, 0) <= 0:
        return f"You don't have any {gift.lower()}."
    gs.gifts[gift] -= 1
    bonus = GIFTS[gift][1] * (2 if is_partner(gs, who) else 1)
    change(gs, who, bonus)
    if is_partner(gs, who):
        quality_time(gs)
        fulfill(gs, "gift")
    gs.adjust(mood=5)
    gs.say(f"You give {who.name} {gift.lower()}. They light up. (+{bonus} affection)")
    return None


def buy_gift(gs, gift: str) -> str | None:
    price = GIFTS[gift][0]
    if gs.money < price:
        return f"{gift} cost ${price}."
    gs.money -= price
    gs.gifts[gift] = gs.gifts.get(gift, 0) + 1
    gs.say(f"Bought {gift.lower()}. Now go give them to someone special.")
    return None


def buy_ring(gs) -> str | None:
    if gs.has_ring:
        return "You already have a ring burning a hole in your pocket."
    if gs.money < RING_PRICE:
        return f"The engagement ring is ${RING_PRICE}."
    gs.money -= RING_PRICE
    gs.has_ring = True
    gs.say("You buy a sparkling engagement ring. Your palms are already sweaty.")
    return None


def propose(gs, who) -> str | None:
    if not is_partner(gs, who) or gs.relationship != "dating":
        return "You need to be dating first."
    if not gs.has_ring:
        return "You need a ring! Rock Solid Jewelers has one."
    if gs.day - gs.together_since < 3:
        return "Whoa, slow down. You've only been together a couple of days."
    gs.has_ring = False
    if affection(gs, who) < 85:
        change(gs, who, -10)
        gs.adjust(mood=-20)
        gs.say(f"You drop to one knee. {who.name} panics: \"I... I need more time!\" They keep the ring though.")
        return None
    gs.relationship = "engaged"
    bump(gs, 15)
    gs.adjust(mood=30)
    gs.say(f"You drop to one knee. {who.name} screams \"YES!\" and the whole town hears. You're engaged! "
           "Plan the wedding at Genitopia Chapel.")
    return None


def wedding(gs) -> str | None:
    who = current(gs)
    if gs.relationship != "engaged" or not who:
        return "You need to be engaged first."
    if gs.money < WEDDING_PRICE:
        return f"The wedding costs ${WEDDING_PRICE}."
    gs.money -= WEDDING_PRICE
    gs.relationship = "married"
    bump(gs, 25)
    moving = "" if gs.living_together else f" {who.name} moves in with you. Rent is now split!"
    gs.living_together = True
    gs.adjust(mood=40, energy=-15)
    gs.say(f"Reverend Love: \"...I now pronounce you married!\" You kiss {who.name} as Granny Muffin sobs into "
           f"a hanky.{moving}")
    return None


# ---- everyday life -----------------------------------------------------------------------------
def caught_cheating(gs, other_name: str) -> bool:
    """Called after hooking up with someone who isn't your partner."""
    who = current(gs)
    if not who or who.name == other_name:
        return False
    chance = 0.6 if gs.relationship == "married" else 0.35
    if gs.rng.random() >= chance:
        return False
    change(gs, who, -60)
    word = title(who, gs.relationship)
    gs.say(f"{who.name} found out about {other_name}. \"We're DONE.\" Your {word} dumped you. Brutal.")
    gs.adjust(mood=-30)
    _clear_partner(gs)
    return True


def chat_with_partner(gs, who) -> None:
    if is_partner(gs, who):
        gs.last_partner_chat = gs.day
        quality_time(gs)
        fulfill(gs, "talk")


# ---- relationship health ----------------------------------------------------------------------
# key: (what they ask for, how you make it happen, needs living together)
WISHES = {
    "date": ("A date night out", "Plan a date night (phone or at home), evening", False),
    "gift": ("A little gift", "Flowers, chocolates or jewelry, then give it to them", False),
    "talk": ("Some real conversation", "Text them or talk about your day", False),
    "night": ("A night together", "Invite them over and spend the night", False),
    "dinner": ("Dinner at home together", "Cook dinner together, or cook in the evening", True),
    "chores": ("Help with the chores", "Do chores together at home", True),
    "cuddle": ("Couch cuddles", "Cuddle on the couch at home", True),
}
QUARRELS = {
    "money": "money. \"We can't keep living paycheck to paycheck!\"",
    "chores": "the dishes. \"Am I the only one who cleans around here?\"",
    "away": "you never being around. \"Do you even want to be with me?\"",
    "jealous": "how much you flirt with people around town.",
    "future": "the future. \"Where is this even going?\"",
}
QUARREL_SHORT = {"money": "money", "chores": "chores", "away": "you never being around", "jealous": "jealousy",
                 "future": "the future"}
DATE_NIGHT_PRICE = 40
BREAKUP_FEE = 0.25        # married couples split up the savings in a divorce


def bump(gs, amount: float) -> None:
    if gs.relationship:
        gs.rel_health = max(0.0, min(100.0, gs.rel_health + amount))


def health_label(h: float) -> str:
    return ("Thriving" if h >= 80 else "Happy" if h >= 60 else "Okay" if h >= 40 else "Rocky" if h >= 20
            else "On the rocks")


def quality_time(gs) -> None:
    gs.last_quality = gs.day


def fulfill(gs, wish: str) -> None:
    who = current(gs)
    if who and gs.wish == wish and gs.wish_day == gs.day:
        gs.wish = ""
        bump(gs, 12)
        gs.adjust(mood=6)
        gs.say(f"{who.name} is thrilled: \"You remembered!\" (Relationship +12)")


def _pick_wish(gs) -> None:
    keys = [k for k, (_, _, home) in WISHES.items() if gs.living_together or not home]
    gs.wish = gs.rng.choice(keys)
    gs.wish_day = gs.day


def _start_quarrel(gs, who) -> None:
    topics = list(QUARRELS)
    if any(b.overdue(gs) for b in gs.bills) or gs.money < 50:
        topics += ["money", "money"]
    if gs.day - gs.last_quality >= 2:
        topics += ["away", "away"]
    gs.quarrel = gs.rng.choice(topics)
    gs.adjust(mood=-10)
    gs.say(f"You and {who.name} get into a fight about {QUARRELS[gs.quarrel]} Make up before it festers.")


def make_up(gs, how: str) -> str | None:
    who = current(gs)
    if not who or not gs.quarrel:
        return "There's nothing to make up for. Enjoy it."
    if how == "apologize":
        bump(gs, 8)
        gs.adjust(mood=-2)
        gs.say(f"You apologize to {who.name}. \"...Thank you. I needed to hear that.\" Hug it out.")
    elif how == "talk":
        if gs.rng.random() < 0.45 + gs.charm / 250 + gs.rel_health / 300:
            bump(gs, 15)
            gs.adjust(mood=6)
            gs.say(f"You and {who.name} actually talk it through. You both feel closer than before.")
        else:
            bump(gs, -6)
            gs.adjust(mood=-6)
            gs.say(f"The talk with {who.name} turns into round two. Doors are slammed.")
            return None
    else:  # give them space
        gs.say(f"You give {who.name} some space. It cools off, but nothing's really fixed.")
        bump(gs, -2)
    gs.quarrel = ""
    quality_time(gs)
    return None


def date_night(gs) -> str | None:
    who = current(gs)
    if not who:
        return "You're not seeing anyone."
    if gs.slot not in (2, 3):
        return "Date nights are in the evening."
    if gs.date_night_day == gs.day:
        return "You already had a date night today."
    if gs.money < DATE_NIGHT_PRICE:
        return f"A date night costs about ${DATE_NIGHT_PRICE}."
    gs.money -= DATE_NIGHT_PRICE
    gs.date_night_day = gs.day
    place = gs.rng.choice(["candlelit dinner at Bean's", "dancing at Club Velvet", "a sunset walk on Bayside Pier",
                           "a Ballers game with hot dogs", "the casino (you won $5, then lost $5)"])
    gs.adjust(mood=14, fullness=25, energy=-8)
    bump(gs, 10 if not gs.quarrel else 4)
    change(gs, who, 4)
    quality_time(gs)
    gs.say(f"Date night with {who.name}: {place}. Easily the best part of the week.")
    fulfill(gs, "date")
    gs.advance()
    return None


def talk_about_day(gs) -> str | None:
    who = current(gs)
    if not who:
        return "You're not seeing anyone."
    if gs.talk_day == gs.day:
        return "You already caught up today."
    gs.talk_day = gs.day
    bump(gs, 5)
    gs.adjust(mood=5)
    topic = gs.rng.choice(["their nightmare coworker", "your weird dream", "what to name a future dog",
                           "Genitopia gossip", "whether a hot dog is a sandwich"])
    gs.say(f"You and {who.name} talk about your day, and somehow end up debating {topic}.")
    chat_with_partner(gs, who)
    return None


def chores_together(gs) -> str | None:
    who = current(gs)
    if not who or not gs.living_together:
        return "You need to live together for that."
    if gs.chores_day == gs.day:
        return "The house is already spotless."
    gs.chores_day = gs.day
    bump(gs, 6)
    gs.adjust(mood=2, energy=-8, hygiene=-5)
    gs.say(f"You and {who.name} blast music and clean the whole house together. Teamwork.")
    quality_time(gs)
    fulfill(gs, "chores")
    gs.advance()
    return None


def cook_together(gs) -> str | None:
    who = current(gs)
    if not who or not gs.living_together:
        return "You need to live together for that."
    if gs.utilities_off:
        return "The power is off. Pay your utilities bill."
    if gs.pantry.get("kit", 0) > 0:
        gs.pantry["kit"] -= 1
    elif gs.money >= 8:
        gs.money -= 8
    else:
        return "You need a meal kit (Meat & Two Veg) or $8 for ingredients."
    bump(gs, 8)
    gs.adjust(fullness=40, mood=8, health=3)
    gs.say(f"You and {who.name} cook dinner together. Someone gets flour on someone's nose. Adorable.")
    quality_time(gs)
    fulfill(gs, "dinner")
    gs.advance()
    return None


def break_up(gs, who, reason: str) -> None:
    divorce = gs.relationship == "married"
    word = title(who, gs.relationship)
    gs.say(f"{who.name}: \"{reason}\" Your {word} ended it." + (" It's a divorce." if divorce else ""))
    if divorce and gs.money > 0:
        fee = int(gs.money * BREAKUP_FEE)
        gs.money -= fee
        gs.say(f"Lawyers and splitting the furniture cost you ${fee}.")
    gs.adjust(mood=-30)
    change(gs, who, -40)
    _clear_partner(gs)


def _health_day(gs, who) -> bool:
    """Daily relationship upkeep. Returns False if they left you."""
    if gs.wish and gs.wish_day == gs.day - 1:
        bump(gs, -6)
        gs.say(f"{who.name} is a little hurt you forgot about {WISHES[gs.wish][0].lower()}.")
    gs.wish = ""
    if gs.quarrel:
        bump(gs, -6)
        gs.say(f"The fight with {who.name} is still hanging over the house.")
    bump(gs, -1 if gs.relationship == "married" else -2)
    if gs.day - gs.last_quality >= 2:
        bump(gs, -5)
        gs.say(f"{who.name}: \"We never spend real time together anymore.\"")
    if gs.rel_health <= 0:
        break_up(gs, who, "I can't do this anymore. We're done.")
        return False
    if gs.rel_health >= 80:
        gs.adjust(mood=4)
    if not gs.quarrel and gs.rel_health < 55 and gs.rng.random() < (55 - gs.rel_health) / 110 + 0.05:
        _start_quarrel(gs, who)
    elif gs.rng.random() < 0.7:
        _pick_wish(gs)
        gs.say(f"{who.name} hints that they'd love {WISHES[gs.wish][0].lower()} today.")
    days = gs.day - gs.together_since
    if days and days % 7 == 0:
        if gs.rel_health >= 50:
            gs.adjust(mood=10)
            bump(gs, 5)
            gs.say(f"Happy {days // 7}-week anniversary with {who.name}! They surprise you with a mixtape.")
        else:
            gs.say(f"It's your {days // 7}-week anniversary with {who.name}. Neither of you mentions it.")
    return True


def new_day(gs) -> None:
    who = current(gs)
    if not who:
        return
    if not _health_day(gs, who):
        return
    if gs.living_together and gs.rel_health < 30:
        gs.say(f"{who.name} slept on the couch last night. Things are tense.")
        return
    if gs.living_together:
        gs.last_partner_chat = gs.day
        gs.adjust(mood=4)
        help_ = ""
        if gs.kids:                          # they pitch in overnight, but the days are on you
            for kid in gs.kids:
                kid.fullness = max(kid.fullness, 55)
                if gs.diapers > 0 and kid.diaper > 40:
                    gs.diapers -= 1
                    kid.diaper = 0.0
            names = " and ".join(k.name for k in gs.kids)
            help_ = f" They also did the night feed and diaper changes with {names}."
        if gs.relationship == "married":
            gs.money += DAILY_SPOUSE_INCOME
            gs.say(f"{who.name} made you breakfast and chipped in ${DAILY_SPOUSE_INCOME} for the household.{help_}")
        else:
            chore = gs.rng.choice(["did the dishes", "made coffee", "fed the pets", "left you a sweet note"])
            gs.say(f"Your {title(who, gs.relationship)} {who.name} {chore} before you woke up.{help_}")
            for p in gs.pets:
                p.fullness = max(p.fullness, 60)
        return
    if gs.day - gs.last_partner_chat >= 3:
        change(gs, who, -6)
        gs.say(f"{who.name} texts: \"Haven't seen you in days... do you even miss me?\"")
    else:
        msgs = ["\"good morning, cutie\"", "\"thinking about you ;)\"", "\"dinner tonight?\"", "\"miss your face\""]
        gs.say(f"{who.name} texts: {gs.rng.choice(msgs)}")
        gs.adjust(mood=3)
