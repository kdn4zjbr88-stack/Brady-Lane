"""Texting your partner. They answer during the day; at night they're asleep and reply in the morning."""
from __future__ import annotations

TEXTS_PER_DAY = 5

# what you can send: key -> (your text, replies when they like you a lot, replies otherwise)
MESSAGES = {
    "miss": ("Thinking about you", ["stop it, I'm blushing at work", "thinking about you more", "come here and say that"],
             ["aw, that's sweet", "haha same"]),
    "doing": ("What are you up to?", ["missing you mostly", "just got coffee. want one?", "daydreaming about tonight ;)"],
              ["work stuff. you?", "not much tbh"]),
    "love": ("I love you", ["I LOVE YOU TOO", "you're stuck with me forever", "love you more"],
             ["...wow. okay. that's big. I like you a lot too", "haha... noted"]),
    "flirt": ("Send a flirty text", ["you're trouble. come home early", "careful, I'm at work", "keep talking..."],
              ["lol", "where did THAT come from"]),
    "over": ("Come over tonight?", ["omw after work", "door's unlocked ;)", "already on my way"],
             ["maybe! I'll see", "sure, why not"]),
}


def can_text(gs) -> str | None:
    from .relationships import current
    if not current(gs):
        return "You're not seeing anyone to text."
    if gs.phone_off:
        return "Your phone's been cut off. Pay the bill."
    if gs.texts_today >= TEXTS_PER_DAY:
        return "Don't blow up their phone. Try again tomorrow."
    return None


def send(gs, key: str) -> str | None:
    from . import relationships as rel
    err = can_text(gs)
    if err:
        return err
    who = rel.current(gs)
    mine, warm, cool = MESSAGES[key]
    gs.texts.append(("you", mine))
    gs.texts_today += 1
    rel.chat_with_partner(gs, who)
    pool = warm if rel.affection(gs, who) >= 60 else cool
    reply = gs.rng.choice(pool)
    if key == "over":
        if gs.living_together:
            reply = "I live here, silly. see you at home <3"
        elif gs.slot >= 1:
            gs.date, gs.date_place = rel_partner(gs, who), "home"
            reply += " (they'll be waiting at your place tonight)"
    if gs.slot >= 3:                          # night: they're asleep
        gs.pending_reply = reply
        gs.texts.append(("info", f"Delivered. {who.name} is asleep."))
        return None
    gs.texts.append(("them", reply))
    if gs.texts_today <= 2:
        rel.change(gs, who, 2)
        gs.adjust(mood=3)
    del gs.texts[:-30]
    return None


def rel_partner(gs, who):
    """A Partner record to put in gs.date (residents get one built from their profile)."""
    from .npcs import as_partner
    from .relationships import is_npc
    return as_partner(gs, who) if is_npc(who) else who
