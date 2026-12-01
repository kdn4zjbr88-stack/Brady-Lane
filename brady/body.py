"""Tattoos (Ink & Steel) and pube styling (Short & Curlies barber shop)."""
from __future__ import annotations

MAX_TATTOOS = 4
REMOVAL_PRICE = 150
# name: (price, charm, blurb)
TATTOOS = {
    "Heart": (60, 3, "Classic. Red and black."),
    "Rose": (80, 4, "Thorns and all."),
    "Anchor": (70, 4, "Sailors love it."),
    "Star": (50, 3, "Small and cute."),
    "Butterfly": (75, 4, "Pretty, colorful wings."),
    "Skull": (90, 5, "Tough guy energy."),
    "Lightning": (55, 3, "Fast. Dangerous. Probably."),
    "Partner's name": (65, 2, "Romantic... or a big mistake"),
}

# pube styles at Short & Curlies: name: (price, charm, how long it lasts in days, blurb)
STYLES = {
    "natural": (0, 0, 0, "Let it grow, let it be"),
    "trim": (15, 3, 8, "Neat and tidy"),
    "strip": (25, 4, 7, "The landing strip"),
    "heart": (35, 5, 6, "Shaped into a heart"),
    "bolt": (35, 5, 6, "A lightning bolt. Electric."),
    "smooth": (40, 4, 5, "Full wax. Smooth as a dolphin. OW."),
    "bush": (0, -3, 0, "Overgrown jungle"),
}
STYLE_NAMES = {"natural": "Natural", "trim": "Neat trim", "strip": "Landing strip", "heart": "Heart shape",
               "bolt": "Lightning bolt", "smooth": "Full wax", "bush": "Wild bush"}
DYES = {"Pink": (240, 110, 170), "Blue": (70, 130, 230), "Green": (80, 190, 110), "Purple": (150, 90, 210),
        "Platinum": (235, 230, 215)}
DYE_PRICE = 30
DYE_DAYS = 10
GEMS_PRICE = 30
GEMS_DAYS = 3
BUSH_AFTER = 14             # days without a trim before it turns into a jungle


# ---- tattoos ----------------------------------------------------------------------------
def tattoo_price(gs, name: str) -> int:
    price = TATTOOS[name][0]
    return price // 2 if gs.job == "apprentice" else price


def get_tattoo(gs, name: str) -> str | None:
    from .relationships import bump, current
    if len(gs.tattoos) >= MAX_TATTOOS:
        return f"You're out of skin! (Max {MAX_TATTOOS} tattoos.) Laser one off first."
    if name == "Partner's name":
        who = current(gs)
        if not who:
            return "You need a partner whose name you can get inked. Bold move, though."
        design = f"Name:{who.name}"
    else:
        design = name
    if design in gs.tattoos:
        return "You already have that one."
    price = tattoo_price(gs, name)
    if gs.money < price:
        return f"That tattoo is ${price}."
    gs.money -= price
    gs.tattoos.append(design)
    gs.piercing_heal = max(gs.piercing_heal, 10)
    gs.adjust(mood=10, health=-2)
    if design.startswith("Name:"):
        bump(gs, 15)
        gs.say(f"Pierce inks \"{design[5:]}\" in a heart. {design[5:]} cries happy tears. (Relationship +15) "
               "Keep it clean while it heals!")
    else:
        gs.say(f"Bzzzzz. Fresh ink: a {name.lower()}! It stings, but it looks amazing. Keep it clean while it heals.")
    gs.advance()
    return None


def remove_tattoo(gs) -> str | None:
    if not gs.tattoos:
        return "You don't have any tattoos."
    if gs.money < REMOVAL_PRICE:
        return f"Laser removal costs ${REMOVAL_PRICE}."
    gs.money -= REMOVAL_PRICE
    gone = gs.tattoos.pop()
    label = f"\"{gone[5:]}\" name tattoo" if gone.startswith("Name:") else gone.lower()
    gs.adjust(mood=-3, health=-2)
    gs.say(f"ZAP ZAP ZAP. The {label} is gone. That hurt more than getting it.")
    gs.advance()
    return None


def tattoo_label(design: str) -> str:
    return f"\"{design[5:]}\" in a heart" if design.startswith("Name:") else design


# ---- the barber ---------------------------------------------------------------------------
def _price(gs, price: int) -> int:
    return 0 if gs.job == "barber" else price


def style(gs, key: str) -> str | None:
    price, charm, days, blurb = STYLES[key]
    price = _price(gs, price)
    if gs.money < price:
        return f"That style is ${price}."
    gs.money -= price
    gs.pube_style = key
    gs.pube_day = gs.day
    if key == "smooth":
        gs.adjust(mood=-4, hygiene=15)
        gs.say("RRRIP. Curly Sue waxes it all off. You may have seen the face of God. Smooth as a dolphin.")
    elif key == "natural":
        gs.say("You tell Curly Sue you're going au naturel. She respects it.")
    else:
        gs.adjust(mood=8, hygiene=8)
        gs.say(f"Curly Sue works her magic: {STYLE_NAMES[key].lower()}. {blurb}!")
    _partner_notices(gs)
    gs.advance()
    return None


def dye(gs, color: str) -> str | None:
    price = _price(gs, DYE_PRICE)
    if color and gs.money < price:
        return f"A dye job is ${price}."
    if gs.pube_style == "smooth" and color:
        return "There's nothing down there to dye. It's all been waxed!"
    if color:
        gs.money -= price
        gs.adjust(mood=8)
        gs.say(f"Your curls are now {color.upper()}. Bold. Iconic. Matching carpet optional.")
    else:
        gs.say("Back to your natural color.")
    gs.pube_dye = color
    gs.pube_dye_day = gs.day
    _partner_notices(gs)
    return None


def bedazzle(gs) -> str | None:
    price = _price(gs, GEMS_PRICE)
    if gs.money < price:
        return f"Bedazzling is ${price}."
    gs.money -= price
    gs.pube_gems = True
    gs.pube_gems_day = gs.day
    gs.adjust(mood=10)
    gs.say("Curly Sue bedazzles you with little rhinestones. You sparkle when you walk.")
    _partner_notices(gs)
    return None


def _partner_notices(gs) -> None:
    from .relationships import bump, current
    who = current(gs)
    if who:
        bump(gs, 3)
        gs.say(f"{who.name} texts: \"wait, did you get a new look?? ;)\"")


def body_charm(gs) -> int:
    c = sum(TATTOOS[t][1] if t in TATTOOS else TATTOOS["Partner's name"][1] for t in gs.tattoos)
    c += STYLES.get(gs.pube_style, STYLES["natural"])[1]
    c += 3 if gs.pube_dye else 0
    c += 4 if gs.pube_gems else 0
    return c


def new_day(gs) -> None:
    from .relationships import current
    age = gs.day - gs.pube_day
    _, _, days, _ = STYLES.get(gs.pube_style, STYLES["natural"])
    if days and age >= days:
        gs.say(f"Your {STYLE_NAMES[gs.pube_style].lower()} grew out. Time for a visit to Short & Curlies?")
        gs.pube_style = "natural"
    elif gs.pube_style == "natural" and age >= BUSH_AFTER:
        gs.pube_style = "bush"
        gs.say("It's getting wild down there. A full-on jungle. (-charm) Short & Curlies can fix that.")
    if gs.pube_gems and gs.day - gs.pube_gems_day >= GEMS_DAYS:
        gs.pube_gems = False
        gs.say("The last of your rhinestones fell off. You'll find them in the shower for weeks.")
    if gs.pube_dye and gs.day - gs.pube_dye_day >= DYE_DAYS:
        gs.pube_dye = ""
        gs.say("Your dye job faded back to your natural color.")
    who = current(gs)
    if not who:
        for t in gs.tattoos:
            if t.startswith("Name:") and gs.rng.random() < 0.3:
                gs.adjust(mood=-6)
                gs.say(f"You catch the \"{t[5:]}\" tattoo in the mirror. Oof. Ink & Steel does laser removal...")
                break


def look(gs) -> tuple:
    """What the art needs: (style, dye colour or None, gems)."""
    return gs.pube_style, DYES.get(gs.pube_dye), gs.pube_gems
