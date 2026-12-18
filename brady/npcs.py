"""Residents of Genitopia: who they are, what they say (changes daily) and how to romance them."""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Callable

from .model import Character, GameState, Partner

Effect = Callable[[GameState], None]
Cond = Callable[[GameState], bool]


@dataclass
class Reply:
    text: str
    response: str
    effect: Effect | None = None
    aff: int = 3                    # affection gained with this resident


@dataclass
class Line:
    text: str                       # may use {name} {weekday} {opp} {record} {last} {baby} {gossip_a} ...
    replies: list[Reply]
    cond: Cond | None = None        # topical lines: only said when true, once per day
    lid: str = ""                   # filled in automatically


@dataclass
class Npc:
    key: str
    name: str
    role: str
    look: Character
    room: str                       # "town" or a room key
    pos: tuple[int, int]
    age: int
    daily: list[Line] = field(default_factory=list)
    topical: list[Line] = field(default_factory=list)
    patrol: list[tuple[int, int]] = field(default_factory=list)
    decline: str = ""               # non-empty: politely not interested in romance
    sti_risk: float = 0.08


# ---- small helpers ---------------------------------------------------------------
def fx(**kw) -> Effect:
    return lambda g: g.adjust(**kw)


def money(n) -> Effect:
    def run(g):
        g.money += n
    return run


def pregnant(g):
    return g.conception is not None and g.conception.revealed


def has_baby(g):
    return g.baby is not None


def ctx(gs: GameState) -> dict:
    from .baseball import opponent, record
    from .jobs import JOBS
    rng = random.Random(gs.day * 7919)
    names = [n.name for n in NPCS]
    a, b = rng.sample(names, 2)
    return {
        "name": gs.character.name, "weekday": gs.weekday, "opp": opponent(gs), "record": record(gs),
        "last": gs.last_game or "haven't played yet", "baby": gs.baby.name if gs.baby else "the baby",
        "job": JOBS[gs.job].title.lower() if gs.job else "unemployed", "gossip_a": a, "gossip_b": b,
    }


def say(text: str, gs: GameState) -> str:
    try:
        return text.format(**ctx(gs))
    except (KeyError, IndexError):
        return text


# ---- lines every resident can bring up --------------------------------------------
from .baseball import is_game_day  # noqa: E402
from .cycle import phase  # noqa: E402

SHARED_TOPICAL = [
    Line("Big game tonight! The Ballers take on the {opp}. You coming to the stadium?", [
        Reply("Wouldn't miss it!", "\"Go Ballers! Wear your lucky jock.\"", fx(mood=4)),
        Reply("Baseball's boring", "\"Blasphemy. In Genitopia?!\"", aff=-2)],
        lambda g: is_game_day(g) and g.slot <= 2),
    Line("Did you hear? The Ballers {last}. Season record's {record}.", [
        Reply("What a game!", "\"Right?! I lost my voice.\"", fx(mood=3)),
        Reply("I missed it", "\"Next time, come watch. Or play!\"")],
        lambda g: bool(g.last_game) and g.day % 3 == 1),
    Line("Ugh, this rain. Genitopia gets so... moist.", [
        Reply("Ha! Gross.", "\"I stand by it.\"", fx(mood=3)),
        Reply("I like the rain", "\"You would.\"")], lambda g: g.raining),
    Line("You look stressed. Bills piling up?", [
        Reply("Rent is killing me", "\"Genitopia rent is criminal. Hang in there.\"", fx(mood=3), 5),
        Reply("I'm fine!", "\"Mm-hm. Sure.\"")], lambda g: any(b.overdue(g) for b in g.bills)),
    Line("Hey, you okay? You look like you need a heating pad and a hug.", [
        Reply("Period cramps...", "\"Oof. Painkillers and chocolate. Doctor's orders.\"", fx(mood=5), 6),
        Reply("I'm good, thanks", "\"Alright, tough cookie.\"")], lambda g: phase(g) == "period"),
    Line("Want some chocolate? No reason. You just look like a chocolate kind of day.", [
        Reply("YES. Gimme.", "They hand you a chocolate bar. Hero.", fx(mood=8, fullness=5), 6),
        Reply("Are you saying I'm cranky?", "\"...No?\" They back away slowly.", aff=-1)],
        lambda g: phase(g) == "pms"),
    Line("Whoa, aren't you the Ballers' big hitter? Can I get an autograph?", [
        Reply("Sure thing!", "You sign their arm. They swear they'll never wash it.", fx(mood=6), 5),
        Reply("No photos please", "\"A true celebrity.\"")], lambda g: g.fame >= 10),
    Line("I heard you got a hot tub. Fancy! Hosting parties now?", [
        Reply("Invite only ;)", "\"Ooh. Put me on the list.\"", aff=6),
        Reply("It's just for me", "\"Self-care queen. Respect.\"")], lambda g: "hottub" in g.upgrades),
    Line("Ugh, Monday. Coffee hasn't kicked in yet.", [
        Reply("Same", "\"Solidarity.\"", fx(mood=2)),
        Reply("I love Mondays", "\"Who hurt you?\"")], lambda g: g.weekday == "Monday"),
    Line("It's FRIDAY! Got any big plans tonight?", [
        Reply("Club Velvet, baby", "\"Save me a dance.\"", aff=5),
        Reply("Sleep", "\"Honestly? Iconic.\"")], lambda g: g.weekday == "Friday"),
    Line("Lazy Sunday, huh? I haven't changed out of my sweatpants.", [
        Reply("Same, no shame", "\"Sweatpants gang.\"", fx(mood=3)),
        Reply("I'm being productive", "\"Ew.\"")], lambda g: g.weekday == "Sunday"),
    Line("Still looking for work? The stadium and the diner are always hiring.", [
        Reply("Thanks for the tip", "\"Anytime.\"", aff=3),
        Reply("I'm on a break", "\"A long one, it seems.\"")], lambda g: g.job is None),
    Line("How's little {baby} doing? Sleeping through the night yet?", [
        Reply("Ha, no", "\"Coffee. Lots of coffee.\"", fx(mood=3)),
        Reply("They're perfect", "\"Aww. Proud parent!\"", fx(mood=4))], has_baby),
    Line("Not to be rude, but... when did you last shower?", [
        Reply("Rude!", "\"I said not to be rude!\"", fx(mood=-3), -2),
        Reply("...Fair point", "\"Go on. I'll wait.\"")], lambda g: g.hygiene < 30),
    Line("Block party tonight! I heard the DJ is amazing.", [
        Reply("See you there", "\"It's a date. Kinda.\"", aff=5),
        Reply("Not my scene", "\"Party pooper.\"")], lambda g: any(e.key == "blockparty" for e in g.events)),
]

SHARED_TOPICAL += [
    Line("Congratulations on getting hitched! Genitopia loves a wedding.", [
        Reply("Thank you!", "\"Married life looks good on you.\"", fx(mood=5))],
        lambda g: g.relationship == "married"),
    Line("I heard you two got engaged! When's the big day?", [
        Reply("Soon!", "\"Invite me! I cry at weddings.\"", fx(mood=4))],
        lambda g: g.relationship == "engaged"),
]

PARTNER_LINES = [
    "Hey you. I was literally just thinking about you.",
    "There's my favorite person. Come here.",
    "Is it weird that I miss you even when it's been, like, an hour?",
    "I told Granny Muffin about us. She already picked out baby names. Help.",
    "Movie night at your place? You pick, I'll pretend to like it.",
]


def partner_line(gs, npc) -> Line:
    from .relationships import title
    text = PARTNER_LINES[(gs.day + gs.talks.get(npc.key, 0)) % len(PARTNER_LINES)]
    return Line(text, [Reply("I missed you too", "They kiss you on the cheek.", fx(mood=6), 4),
                       Reply(f"Hi, {title(npc, gs.relationship)}", "They grin like an idiot.", fx(mood=5), 4)],
                lid=f"{npc.key}/partner")


GOSSIP = [
    "Did you hear? {gossip_a} was seen sharing a milkshake with {gossip_b} at Bean's. Two straws!",
    "Rumor is {gossip_a} has a secret piercing. Don't ask where.",
    "{gossip_a} lost a bet on the Ballers and had to wear a chicken costume all day.",
    "Somebody saw {gossip_a} and {gossip_b} skinny dipping in the fountain at 2am!",
    "{gossip_a} swears the hot dogs at the stadium are 'life-changing'. Seems like a cry for help.",
    "Word is {gossip_a} has a crush on someone in town. They won't say who!",
]


def gossip_line(gs) -> Line:
    text = GOSSIP[gs.day % len(GOSSIP)]
    return Line(text, [Reply("No way!", "\"Way. You didn't hear it from me.\"", fx(mood=3), 4),
                       Reply("Spill the tea", "They lean in and whisper for ten minutes. Juicy.", fx(mood=5), 5)],
                lid="gossip")


# ---- the residents ------------------------------------------------------------------
def L(text, *replies, cond=None):
    return Line(text, [Reply(*r) if isinstance(r, tuple) else r for r in replies], cond)


NPCS = [
    Npc("mayor", "Mayor Johnson", "Mayor of Genitopia", Character("penis", "Mayor Johnson", "Beige", "Gray", "tophat"),
        "town", (1420, 940), 58, daily=[
            L("Welcome to Genitopia, where everyone's a little... exposed! Ha! Enjoying our fair town?",
              ("Love it here!", "\"Wonderful! Vote Johnson!\" He hands you a sticker."),
              ("The potholes, though...", "\"Ah. Yes. We're... looking into it.\" He sweats.")),
            L("The Block Party committee wants a bigger budget. What do you think?",
              ("More parties!", "\"A person of the people! I like it.\""),
              ("Fix the roads first", "\"Sensible. Boring, but sensible.\"")),
            L("I'm thinking of building a statue in Genitopia Square. Of me. Thoughts?",
              ("Make it life-size", "\"Bigger. Much bigger.\""),
              ("That's vain", "\"It's called LEGACY.\"", None, -1)),
            L("It's {weekday} and I've already cut four ribbons. Being mayor is exhausting.",
              ("You work hard", "\"Finally, someone notices!\"", None, 5),
              ("Cutting ribbons?", "\"Ceremonial scissors are heavy!\"")),
            L("Between you and me, I've never actually caught a baseball. Don't tell the voters.",
              ("Your secret's safe", "\"I knew I liked you.\"", None, 6),
              ("I'm telling everyone", "\"You wouldn't DARE.\"")),
            L("Genitopia's tourism slogan: 'Come for the fountain, stay for the... everything.' Good?",
              ("Perfect", "\"I'll put it on a mug.\""),
              ("Needs work", "\"Everyone's a critic.\"")),
        ], topical=[
            L("Congratulations on the little one! Genitopia's population grows!",
              ("Thanks, Mayor!", "\"A gift from the town!\" He gives you $25.", money(25)), cond=has_baby),
        ], sti_risk=0.12),
    Npc("granny", "Granny Muffin", "Lifelong resident", Character("vagina", "Granny Muffin", "Pink", "Gray", "glasses"),
        "town", (640, 940), 79, decline="\"Oh honey, I'm flattered. But my heart belongs to Wheel of Fortune.\"", daily=[
            L("Back in my day we used condoms made of sheep guts, dearie. You kids have it easy.",
              ("Ew, Granny!", "\"Ha! Wrap it up, that's all I'm saying.\"", fx(mood=3)),
              ("Got any candy?", "She hands you a butterscotch.", fx(fullness=5, mood=4))),
            L("I've seen that look before. Somebody special on your mind?",
              ("Maybe...", "\"Treat them right. And get tested together, it's romantic!\"", fx(mood=6)),
              ("Single and loving it", "\"Good for you! Live a little!\"", fx(mood=4))),
            L("I knitted a cozy for the fountain. The Mayor says it's 'not regulation'.",
              ("It's beautiful", "\"Thank you, dear. He's just jealous.\"", None, 5),
              ("A fountain cozy?", "\"Fountains get cold too!\"")),
            L("My late husband played for the Ballers in '62. Struck out every time. Lovely man.",
              ("Aww", "\"He had other talents.\" She winks. Oh no.", fx(mood=4)),
              ("Every time?", "\"Every. Single. Time.\"")),
            L("It's {weekday}! I've got bingo at four and a hot date with my crossword after.",
              ("Living the dream", "\"Don't you know it.\""),
              ("Can I come to bingo?", "\"Only if you bring snacks.\"", None, 5)),
            L("You young people and your swiping. In my day we just winked across the dance hall.",
              ("Teach me to wink", "She winks. It's devastating.", fx(mood=5)),
              ("Swiping is easier", "\"Easier isn't better, sweetie.\"")),
        ], topical=[
            L("Oh my, look at that bump! Put your feet up, sweetheart.",
              ("I'm craving weird stuff", "\"With my first I ate pickles with jam!\"", fx(mood=6)),
              ("I'm scared", "She squeezes your hand. \"You'll be wonderful.\"", fx(mood=10)),
              cond=lambda g: g.is_carrier and pregnant(g)),
            L("Is that the baby? Let me see! Oh, coochie-coo!",
              ("Want to hold them?", "She rocks the baby and hums.", lambda g: setattr(g.baby, "happiness", 100)),
              cond=lambda g: g.baby_with_you),
        ]),
    Npc("officer", "Officer Woody", "Genitopia PD", Character("penis", "Officer Woody", "Brown", "Black", "cap"),
        "town", (1300, 600), 34, patrol=[(1300, 600), (1300, 1500), (1300, 950), (2500, 950), (1300, 950), (100, 950)],
        daily=[
            L("Evening. Keep it legal and keep it consensual, citizen.",
              ("Yes, officer", "\"Good. Carry on.\""),
              ("Nice hat", "\"...Thank you. It's regulation.\" He blushes.", None, 6)),
            L("Somebody turned in a wallet the other day. Honest folks make my job easy.",
              ("I'd turn one in too", "\"That's what I like to hear.\"", fx(mood=3))),
            L("Quiet shift so far. Last week someone streaked through the stadium. Twice.",
              ("Did you catch them?", "\"Second time, yes. First time I was... impressed.\""),
              ("Sounds fun", "\"Don't get any ideas.\"")),
            L("I've been patrolling all {weekday}. My feet are killing me.",
              ("Want a foot rub?", "\"Is that... a legal offer?\" He's blushing again.", None, 7),
              ("Sit down a sec", "\"Can't. Crime never sleeps.\"")),
            L("Fun fact: Genitopia has the lowest crime rate in the county. Highest condom sales too.",
              ("Correlation?", "\"I'm a cop, not a scientist.\""),
              ("Proud of us", "\"Me too, citizen.\"")),
            L("You know, I joined the force for the uniform. Stayed for the people.",
              ("The uniform works", "\"...You think so?\"", None, 7),
              ("That's sweet", "\"Don't tell anyone.\"")),
        ], sti_risk=0.05),
    Npc("jaz", "Jaz", "Jogs every day", Character("vagina", "Jaz", "Brown", "Red", "headband"),
        "town", (1560, 1500), 26, patrol=[(1520, 1440), (1800, 1440), (1800, 1590), (1520, 1590)], daily=[
            L("Five miles down! Want to join me tomorrow? Six AM!",
              ("Six AM?!", "\"The sunrise is worth it. Mostly.\""),
              ("Count me in", "\"I'll hold you to that!\"", None, 6)),
            L("I'm training for the Genitopia Marathon. It's 26 miles of pure suffering.",
              ("Why do it?", "\"The medal. And the post-race nachos.\""),
              ("You're amazing", "\"Stop, I'm sweating AND blushing now.\"", None, 7)),
            L("Saw a squirrel steal an entire hot dog outside the stadium. Respect.",
              ("Legend", "\"An icon. A role model.\"", fx(mood=3))),
            L("Happy {weekday}! Fun fact: running releases endorphins. So does kissing. Just saying.",
              ("Is that an invitation?", "\"Maybe. Keep up and find out.\"", None, 8),
              ("I'll stick to running", "\"Your loss!\"")),
            L("I have three playlists: Run, Cry, and Run While Crying.",
              ("Which one today?", "\"Run. Thank you for asking.\""),
              ("Same", "\"Kindred spirits.\"", None, 5)),
        ], sti_risk=0.07),
    Npc("chef", "Chef Bean", "Owns the Diner", Character("penis", "Chef Bean", "Tan", "Brown", "chefhat"),
        "diner", (450, 184), 41, daily=[
            L("Order up! You look hungry, friend.",
              ("Starving", "\"Then sit down, I've got you.\""),
              ("What's good today?", "\"Everything. But the milkshake? Life-changing.\"")),
            L("Today's special is the {weekday} Meatball Surprise. The surprise is extra meatballs.",
              ("Love a surprise", "\"I knew you would.\""),
              ("Pass", "\"Your loss.\"")),
            L("I've been perfecting a new sauce. Secret ingredient is love. And paprika. Mostly paprika.",
              ("Can I taste?", "He feeds you a spoonful. Wow.", fx(mood=5, fullness=3), 6),
              ("Keep your secrets", "\"Oh, I will.\"")),
            L("A food critic from Scrotum City is coming next week. I haven't slept.",
              ("You'll crush it", "\"From your lips to God's ears.\"", None, 5),
              ("Scrotum City food sucks", "\"RIGHT?! Thank you!\"", None, 6)),
            L("You know what goes great with fries? Someone to share them with.",
              ("Are you flirting?", "\"With a spatula in my hand? Always.\"", None, 7),
              ("Ketchup?", "\"...Yes. Also ketchup.\"")),
        ], topical=[
            L("Cravings again? I keep pickles AND ice cream in stock for expectant folks.",
              ("You're a hero", "\"I know.\"", fx(mood=5)), cond=lambda g: g.craving is not None),
        ], sti_risk=0.08),
    Npc("patty", "Pharmacist Patty", "Pharmacy", Character("vagina", "Patty", "Brown", "Red", "glasses"),
        "pharmacy", (400, 164), 29, daily=[
            L("Condoms are aisle 3, pregnancy tests aisle 4, and judgement is not sold here.",
              ("Ha, thanks", "\"Anytime. Stay safe out there.\""),
              ("Any advice?", "\"Condoms protect from STIs AND pregnancy. Pulling out? Not so much.\"")),
            L("Fun fact: we sell more condoms on Ballers game nights than any other night.",
              ("Home runs, huh?", "\"I see what you did there.\"", fx(mood=3), 5),
              ("Good to know", "\"Stock up!\"")),
            L("It's {weekday}, I've filled 40 prescriptions and someone asked me if lube expires. It does.",
              ("Wait, it does?", "\"Check the bottle! Science!\""),
              ("Poor you", "\"Thank you. Truly.\"", None, 5)),
            L("Reminder: STI tests at Genitopia General are quick, cheap and nothing to be shy about.",
              ("Good reminder", "\"I'm basically a public service.\""),
              ("You sound like a poster", "\"I AM the poster. Check the clinic wall.\"")),
            L("Between you and me, I've had a crush on someone in town for months.",
              ("Who?!", "\"...Not telling. Yet.\" She looks right at you.", None, 7),
              ("Go for it", "\"Maybe I will.\"")),
        ], topical=[
            L("Little one needs formula? I'll throw in a free bib.",
              ("Thank you!", "\"Babies are messy. Trust me.\"", fx(mood=4)), cond=has_baby),
            L("Period supplies are aisle 2, painkillers right by the register. Heating pads too.",
              ("Lifesaver", "\"That's literally my job.\"", fx(mood=3)), cond=lambda g: phase(g) in ("period", "pms")),
        ], sti_risk=0.03),
    Npc("ova", "Dr. Ova", "Genitopia General", Character("vagina", "Dr. Ova", "Ebony", "Black", "glasses"),
        "clinic", (440, 184), 45, decline="\"I'm flattered, but I don't date patients. Ethics, darling.\"", daily=[
            L("Regular testing is self-care! Anything bothering you today?",
              ("All good, doc", "\"Love to hear it.\""),
              ("Just here to chat", "\"My favorite kind of patient.\"")),
            L("Doctor's tip of the day: hydrate. Then hydrate again.",
              ("Yes, doctor", "\"Good patient.\""),
              ("Does coffee count?", "\"...Technically.\"")),
            L("We had three Ballers in here after last game. Sliding into second is NOT for amateurs.",
              ("Ouch", "\"Ouch indeed.\""),
              ("I'd never", "\"Famous last words.\"")),
            L("Happy {weekday}. Remember: if something itches, burns or looks weird, come see me. No shame.",
              ("Noted", "\"Good.\""),
              ("Everything looks weird", "\"Then come in more often!\"")),
        ], topical=[
            L("I can see from here something's not right. Let me take a look, no shame.",
              ("Okay...", "\"Use the exam option and we'll sort you out.\""), cond=lambda g: g.infection is not None),
            L("How's the pregnancy going? Rest, eat, and come in when labor starts.",
              ("Tired all the time", "\"Totally normal. Naps are medicine.\"", fx(mood=5, energy=5)),
              ("Excited!", "\"That's the spirit!\"", fx(mood=6)), cond=pregnant),
        ]),
    Npc("rocco", "Rocco", "Bartender at Club Velvet", Character("penis", "Rocco", "Ebony", "Black", ""),
        "club", (200, 164), 31, daily=[
            L("What'll it be, gorgeous?",
              ("Surprise me", "He slides you something pink and glowing. \"On the house.\"", fx(mood=8, health=-1)),
              ("Just water", "\"Hydration is sexy.\"")),
            L("See that one on the dance floor? They've been looking at you all night.",
              ("Really?!", "\"Go say hi. Worst case, they say no.\"", fx(mood=6)),
              ("I'm looking at you", "He grins. \"Careful. I make strong drinks.\"", None, 8)),
            L("New cocktail: the Genitopia Sunset. Tequila, grenadine, bad decisions.",
              ("One please", "\"Coming right up.\"", fx(mood=6, health=-1)),
              ("Sounds dangerous", "\"That's the point.\"")),
            L("{weekday} crowd's wild tonight. Someone already proposed on the dance floor.",
              ("Did they say yes?", "\"They said 'maybe after this song'.\""),
              ("Romantic", "\"You a romantic?\"", None, 5)),
            L("I've seen it all from behind this bar. First kisses, breakups, a goat once.",
              ("A GOAT?", "\"Don't ask. He tipped well.\""),
              ("Tell me everything", "He leans in. Stories for hours.", None, 6)),
        ], sti_risk=0.2),
    Npc("pierce", "Pierce", "Piercer at Ink & Steel", Character("penis", "Pierce", "Beige", "Black", "studs"),
        "studio", (300, 300), 27, daily=[
            L("Pain is temporary. Bling is forever. What are we poking today?",
              ("Does it hurt?", "\"Like a mosquito with a grudge. You'll live.\""),
              ("Just browsing", "\"Browse away. Clean hands only.\"")),
            L("I pierced the Mayor last week. Can't say where. Professional secrecy.",
              ("Tell me!", "\"My lips are sealed. And pierced.\""),
              ("I don't want to know", "\"Wise.\"")),
            L("New titanium shipment just came in. Hypoallergenic AND shiny.",
              ("Ooh shiny", "\"Right?! I knew you had taste.\"", None, 5),
              ("Cool cool", "\"Cool cool cool.\"")),
            L("It's {weekday}. I've done six ears, two tongues and one... we don't talk about it.",
              ("Now I need to know", "\"Let's just say: very brave.\""),
              ("Busy day", "\"Living the dream.\"")),
        ], topical=[
            L("Keep that new piercing clean, yeah? Saline rinse, no picking.",
              ("Got it", "\"Good human.\""), cond=lambda g: g.piercing_heal > 0),
        ], sti_risk=0.18),
    Npc("boss", "Boss Richard", "Office manager", Character("penis", "Richard", "Pink", "Brown", "glasses"),
        "office", (120, 144), 50, decline="\"HR has a whole binder about this. A BINDER.\"", daily=[
            L("Those TPS reports won't file themselves.",
              ("On it, boss", "\"That's what I like to hear.\""),
              ("Can I get a raise?", "\"Ha! ...Work more shifts.\"", None, -1)),
            L("Mandatory fun this {weekday}: trust falls in the break room.",
              ("Sounds fun", "\"It's MANDATORY fun.\""),
              ("I'll be sick that day", "\"I'll need a doctor's note.\"")),
            L("Someone microwaved fish again. If I find out who...",
              ("Wasn't me", "\"That's what the guilty say.\""),
              ("It was Rocco", "\"Rocco doesn't even work here!\"")),
        ], topical=[
            L("I heard about the baby! Take it easy this week. Here's a little bonus.",
              ("Thanks, Richard!", "\"Don't get used to it.\" +$30", money(30)),
              cond=lambda g: g.baby is not None and "boss:bonus" not in g.talked_today and not g.affection.get("boss_bonus")),
        ]),
    Npc("coach", "Coach Rod", "Ballers head coach", Character("penis", "Coach Rod", "Brown", "Black", "redcap"),
        "ballpark", (420, 420), 38, daily=[
            L("Ballers are {record} this season. We need a big bat. You ever swing one?",
              ("All the time", "\"Ha! Get in the batting cage and prove it.\"", None, 5),
              ("Never", "\"Everyone starts somewhere. Batting cage, $5.\"")),
            L("Next opponent: the {opp}. They play dirty. Real dirty.",
              ("We'll crush 'em", "\"THAT's the spirit!\"", fx(mood=5)),
              ("How dirty?", "\"They rub mud on EVERYTHING.\"")),
            L("Keep your eye on the ball, hips loose, and swing through. Like life.",
              ("Deep, coach", "\"I've been told.\""),
              ("Hips loose?", "\"Loose. Like this.\" He demonstrates. Wow.", None, 6)),
            L("Happy {weekday}. I've watched 300 hours of game tape this week. I need a hobby.",
              ("I could be your hobby", "He drops his clipboard. \"...Come again?\"", None, 8),
              ("Baseball IS a hobby", "\"Not the way I do it.\"")),
        ], topical=[
            L("It's game night! Grab a bat and get to home plate, slugger!",
              ("Put me in, coach!", "\"That's what I like to hear!\"", fx(mood=5)), cond=lambda g: is_game_day(g) and g.slot == 2),
        ], sti_risk=0.1),
    Npc("mandy", "Mandy", "Owns Screw & Nail", Character("vagina", "Mandy", "Tan", "Brown", "hardhat"),
        "hardware", (400, 168), 36, daily=[
            L("Welcome to Screw & Nail! If we don't have it, you don't need it.",
              ("Love the name", "\"Thank you! Took me ages.\" (It did not.)"),
              ("Got any duct tape?", "\"Aisle 1, 2 AND 3.\"")),
            L("I can install a hot tub in an afternoon. Just saying. Just putting that out there.",
              ("Tempting", "\"It's always tempting.\""),
              ("Join me in it?", "\"...I'd have to check it's installed right.\" She winks.", None, 8)),
            L("Happy {weekday}! Fixed three toilets, a fence and the Mayor's ego. Busy day.",
              ("The ego was hardest?", "\"Industrial strength glue.\""),
              ("You fix everything", "\"Except my love life.\"", None, 6)),
            L("You know what makes a house a home? A really good set of power tools.",
              ("And love?", "\"Love AND power tools.\""),
              ("Show me your drill", "\"Smooth.\" She laughs.", None, 6)),
        ], sti_risk=0.06),
]
NPCS += [
    Npc("goldie", "Goldie", "Owns Rock Solid Jewelers", Character("vagina", "Goldie", "Beige", "Blonde", "goldchain"),
        "jeweler", (400, 164), 33, daily=[
            L("Diamonds are forever. Unlike most Genitopia relationships. Ha!",
              ("Ouch", "\"I call it like I see it, hon.\""),
              ("Mine will last", "\"Then you'll need a ring. Just saying.\"", None, 5)),
            L("A girl's best friend? Diamonds. A guy's best friend? Also diamonds. Everyone loves diamonds.",
              ("Not me", "\"Liar.\""),
              ("Show me the sparkly stuff", "\"NOW we're talking.\"", None, 6)),
            L("It's {weekday} and I've sold three rings. Love is in the air. Or the AC is broken.",
              ("Probably love", "\"Aww.\""), ("Probably the AC", "\"...It's the AC.\"")),
        ], sti_risk=0.06),
    Npc("fern", "Fern", "Florist at Petal Pushers", Character("penis", "Fern", "Brown", "Brown", "flowercrown"),
        "florist", (400, 164), 29, daily=[
            L("Roses say 'I love you'. Daisies say 'I like you'. Cactus says 'leave me alone'.",
              ("What says 'I'm horny'?", "\"...Orchids. Definitely orchids.\"", None, 5),
              ("Roses it is", "\"A classic.\"")),
            L("I talk to my plants every morning. They're excellent listeners.",
              ("That's sweet", "\"They think you're sweet too.\"", None, 6),
              ("Do they talk back?", "\"Only the ferns. Obviously.\"")),
            L("Happy {weekday}! Fun fact: chocolate releases the same chemicals as falling in love.",
              ("Buy you some?", "He blushes as pink as the peonies.", None, 8),
              ("Science!", "\"Romantic science!\"")),
        ], sti_risk=0.05),
    Npc("tad", "Tad", "Runs Nuts & Eggs pet shop", Character("penis", "Tad", "Tan", "Red", "bowtie"),
        "petshop", (400, 164), 35, daily=[
            L("Every pet here needs a loving home. Except the sperm. He needs a lot of space to swim.",
              ("He's cute!", "\"He's VERY fast. Watch your ankles.\""),
              ("What's the best pet?", "\"Testicles. Always come in pairs, never get lonely.\"")),
            L("The ovaries learned a new trick! They can wave hello now. Took weeks.",
              ("Adorable", "\"Right?! I cried a little.\"", None, 5),
              ("Weird but okay", "\"Weird is our brand.\"")),
            L("Remember: feed your pet every day. A hungry testicle is a sad testicle.",
              ("Noted", "\"Good pet parent!\"")),
        ], sti_risk=0.07),
    Npc("vee", "Vee", "Owns Birthday Suits boutique", Character("vagina", "Vee", "Ebony", "Black", "sunglasses"),
        "boutique", (400, 164), 30, daily=[
            L("Darling, accessories ARE the outfit. Everyone in Genitopia is naked anyway.",
              ("True", "\"So make it COUNT.\""),
              ("What would you pick for me?", "She squints. \"Gold chain. Trust me.\"", None, 6)),
            L("New shipment of cowboy hats! Yeehaw is back in season.",
              ("Yeehaw!", "\"That's the spirit, cowboy.\"", None, 5),
              ("Was it ever in season?", "\"In Genitopia? Always.\"")),
            L("It's {weekday}. You're giving... main character energy today. I love it.",
              ("Thanks, Vee", "\"Don't thank me, thank your bone structure.\"", None, 7),
              ("I try", "\"It shows.\"")),
        ], sti_risk=0.08),
    Npc("reverend", "Reverend Love", "Genitopia Chapel", Character("penis", "Reverend Love", "Pink", "Gray", "collar"),
        "chapel", (400, 140), 62, decline="\"Bless you, child, but I'm married to the chapel. Literally. It was a weird ceremony.\"",
        daily=[
            L("Love is patient. Love is kind. Love is... very common in Genitopia, apparently.",
              ("Amen", "\"Amen indeed.\""),
              ("Too common?", "\"I perform a LOT of weddings.\"")),
            L("Thinking of tying the knot? Bring your sweetheart and a ring and I'll do the rest.",
              ("Someday", "\"The chapel will be here.\""),
              ("How much?", "\"Two hundred dollars and one sincere kiss.\"")),
            L("Happy {weekday}. I married two Ballers fans last week. They exchanged baseball caps instead of rings.",
              ("Cute!", "\"Very. A little sweaty.\""),
              ("Go Ballers!", "\"Go Ballers!\"")),
        ]),
    Npc("brick", "Brick", "Trainer at Pump House Gym", Character("penis", "Brick", "Brown", "Black", "headband"),
        "gym", (520, 300), 28, daily=[
            L("YO! Ready to get SWOLE? Leg day, arm day, every day is gains day!",
              ("Let's GO!", "\"THAT'S what I'm talking about!\" He high-fives you way too hard.", None, 5),
              ("I'm just here for the smoothie", "\"Protein smoothie? RESPECT.\"")),
            L("Fun fact: confidence is the sexiest muscle. Second sexiest: glutes.",
              ("Noted", "\"Squats. Do your squats.\""),
              ("Show me your glutes", "He flexes. Everything flexes.", None, 7)),
            L("It's {weekday} and I've done 400 push-ups. Before breakfast. I'm hungry.",
              ("Eat something!", "\"Eating is a workout for your mouth.\""),
              ("Impressive", "\"I know.\"", None, 4)),
        ], sti_risk=0.1),
]
NPCS.append(Npc("lucky", "Lucky", "Dealer at Big Balls Casino", Character("vagina", "Lucky", "Tan", "Red", "bowtie"),
                 "casino", (290, 318), 32, daily=[
    L("Place your bets, gorgeous. The house always wins, but you might get lucky tonight.",
      ("With the cards?", "\"With the cards. Probably.\" She winks.", None, 6),
      ("The house always wins?", "\"That's why it's a house and not a tent.\"")),
    L("Blackjack tip: always assume the dealer's hidden card is a ten. Don't tell my boss I said that.",
      ("Thanks, Lucky", "\"Our little secret.\"", None, 5),
      ("Is it a ten?", "\"Wouldn't you like to know.\"")),
    L("It's {weekday} and some guy just bet his car on red. It came up black. He took the bus home.",
      ("Oof", "\"Gamble responsibly, kids.\""),
      ("Was it a nice car?", "\"It was a minivan.\"")),
    L("The Ballers are {record}. The sportsbook has them at decent odds tonight if you're feeling brave.",
      ("Go Ballers!", "\"That's the spirit. Bet with your heart, lose with your wallet.\""),
      ("I'll pass", "\"Smart. Boring, but smart.\"")),
], sti_risk=0.09))
NPCS += [
    Npc("sarge", "Sgt. Stiff", "Recruiter at Fort Genitopia", Character("penis", "Sgt. Stiff", "Brown", "Black", "army"),
        "base", (250, 162), 44, daily=[
            L("Looking for discipline, purpose and three square meals? Uncle Genitopia wants YOU!",
              ("Sign me up!", "\"THAT'S what I like to hear, recruit!\"", None, 5),
              ("I'm more of a lover than a fighter", "\"Son, in this town that's the same thing.\"")),
            L("Drop and give me twenty! ...I'm kidding. Unless you want to.",
              ("*does twenty push-ups*", "\"Not bad. Not bad at all.\"", None, 7),
              ("Hard pass", "\"Civilians.\"")),
            L("It's {weekday}. I've been up since 0400 and I've already polished my boots twice.",
              ("Impressive", "\"Discipline, recruit. Discipline.\""),
              ("Why twice?", "\"The first time was for ME.\"")),
        ], sti_risk=0.07),
    Npc("ace", "Captain Ace", "Air Force pilot", Character("vagina", "Captain Ace", "Beige", "Blonde", "aviators"),
        "base", (760, 600), 34, daily=[
            L("Mach 2 over Genitopia this morning. The Mayor complained about the sonic boom again.",
              ("Worth it", "\"Always worth it.\"", None, 6),
              ("Poor Mayor", "\"He'll live. His toupee might not.\"")),
            L("Want to be a pilot? Get an Aviation degree at the university, then come find me.",
              ("I will!", "\"I'll save you a seat in the cockpit.\"", None, 5),
              ("Planes scare me", "\"Everything worth doing is a little scary.\"")),
            L("Happy {weekday}. Fun fact: I can land a jet on a moving ship. I cannot parallel park.",
              ("I'll teach you", "\"It's a date. A parking date.\"", None, 8),
              ("Priorities", "\"Exactly.\"")),
        ], sti_risk=0.06),
    Npc("professor", "Professor Fallopia", "Genitopia University", Character("vagina", "Prof. Fallopia", "Pink", "Gray", "glasses"),
        "university", (500, 152), 57, decline="\"Flattering, but I don't date students. Or anyone who misses my 8am.\"",
        daily=[
            L("Education is the best investment you'll ever make. Second best: index funds.",
              ("Noted, professor", "\"Good. That'll be on the exam.\""),
              ("What's on the exam?", "\"Everything. Always everything.\"")),
            L("Pop quizzes keep you sharp. Also they keep me entertained.",
              ("That's evil", "\"That's ACADEMIA.\""),
              ("I love quizzes", "\"A rare and beautiful creature.\"")),
            L("It's {weekday}. I've graded 80 essays and three of them used the word 'synergy' correctly.",
              ("Only three?", "\"Two, if I'm honest.\""),
              ("What's synergy?", "\"Exactly.\"")),
        ]),
]
NPCS.append(Npc("chad", "Chad Stockwell", "Senior broker, Genitopia Exchange",
                 Character("penis", "Chad", "Beige", "Blonde", "bowtie"), "exchange", (550, 392), 33, daily=[
    L("Buy low, sell high. That's literally the whole job. Don't tell my clients.",
      ("Genius", "\"I know. That's why I drive a Tesla.\""),
      ("What should I buy?", "\"Spark is volatile. Volatile means opportunity, baby.\"", None, 5)),
    L("The market's been wild this {weekday}. I've had four espressos and one existential crisis.",
      ("Only one?", "\"It's still morning.\""),
      ("Take a break", "\"Breaks are for the poor. ...Kidding. Mostly.\"", None, 5)),
    L("Diamond hands, bro. You hold through the dip. Unless it's a really big dip. Then you panic.",
      ("Diamond hands!", "\"THAT'S what I'm talking about!\"", None, 6),
      ("Sounds risky", "\"Life is risk. Also, diversify.\"")),
], sti_risk=0.12))
NPCS.append(Npc("bubba", "Coach Bubba", "Football coach", Character("penis", "Coach Bubba", "Tan", "Gray", "redcap"),
                 "bowl", (380, 740), 52, daily=[
    L("Football is life! Everything else is just... halftime.",
      ("Deep, coach", "\"I've been told.\""),
      ("I like baseball better", "He stares at you for a full minute. \"Get out of my sight.\"", None, -3)),
    L("The Sperm are {gossip_a}-approved this season. Don't ask what that means. I don't know either.",
      ("Go Sperm!", "\"THAT'S the spirit! Swim, baby, swim!\"", None, 5),
      ("Weird team name", "\"It's TRADITION.\"")),
    L("I need a kicker with ice in their veins. You got ice in your veins?",
      ("Ice cold, coach", "\"Then lace up and prove it.\"", None, 6),
      ("Just blood, I think", "\"...Work on that.\"")),
], sti_risk=0.06))
NPCS += [
    Npc("mabel", "Mabel", "Runs Meat & Two Veg market", Character("vagina", "Mabel", "Tan", "Gray", "glasses"),
        "grocery", (450, 162), 61, decline="\"Sweetie, I've been married 40 years. But take a free grape.\"", daily=[
            L("Cooking at home saves money AND you know what's in it. Unlike the Diner. Don't tell Bean.",
              ("I'll cook more", "\"That's my favorite customer.\"", None, 5),
              ("Bean's burgers though...", "\"I know. I KNOW.\"")),
            L("Bring me your fish from the pier! The fish counter pays fair. Swordfish pays VERY fair.",
              ("Swordfish?!", "\"Rare as a polite driver. But they're out there.\"", None, 4),
              ("I don't fish", "\"Old Salty at the bait shack will sort you out.\"")),
            L("It's {weekday}, so the melons are fresh. Every day is melon day, honestly.",
              ("Nice melons", "\"Thank you, I grow them myself.\"", fx(mood=3), 4),
              ("I'll take two", "\"Two melons for the {job}! Coming right up.\"")),
        ]),
    Npc("hardwood", "Chief Hardwood", "Chief of Genitopia PD", Character("penis", "Chief Hardwood", "Ebony", "Gray", "cap"),
        "police", (650, 162), 54, decline="\"I'm flattered, but fraternizing with civilians is a whole form. In triplicate.\"",
        daily=[
            L("To protect and to serve, {name}. Mostly to serve. Donuts are a myth. Mostly.",
              ("Mostly?", "\"Bear claws don't count.\"", None, 4),
              ("Thank you for your service", "\"Right back at you, citizen.\"", None, 5)),
            L("The Academy takes three sessions. Run, shoot, think. Pass all three and you get a badge.",
              ("Sign me up", "\"Training mat's over there. One session a day.\"", None, 5),
              ("Sounds hard", "\"It is. That's the point.\"")),
            L("Every day's different on this job. {weekday}? Probably speeders. Or a goat on the loose again.",
              ("A goat?", "\"Don't ask about the goat.\"", fx(mood=3), 4),
              ("I love variety", "\"You'll fit right in.\"")),
        ]),
    Npc("blaze", "Captain Blaze", "Captain, Genitopia Fire Dept", Character("vagina", "Captain Blaze", "Tan", "Red", "hardhat"),
        "fire", (240, 300), 41, daily=[
            L("Fire Academy's three sessions. Hoses, ladders, CPR. Sweat now so you don't burn later.",
              ("I'm ready", "\"Then grab some gear, probie!\"", None, 5),
              ("Is the pole fun?", "\"The pole is EVERYTHING.\"", fx(mood=3), 6)),
            L("Today's {weekday}. Could be a kitchen fire, a cat up a tree, or Granny Muffin's smoke alarm. Again.",
              ("Poor Granny", "\"She burns toast on purpose. She likes the company.\"", None, 4),
              ("Cats in trees, classic", "\"They always come down. Just never when you want.\"")),
            L("Firefighting's a family. We cook together, we train together, we fight fire together.",
              ("What's for dinner?", "\"Five-alarm chili. Literally.\"", fx(fullness=8), 5),
              ("Sounds nice", "\"Come join us, then.\"")),
        ], sti_risk=0.06),
    Npc("sue", "Curly Sue", "Owner of Short & Curlies", Character("vagina", "Curly Sue", "Brown", "Red", "headband"),
        "barber", (570, 330), 38, daily=[
            L("Welcome to Short & Curlies! We do trims, strips, hearts, bolts, waxing, dye and bedazzling. No judgement.",
              ("What's popular?", "\"The heart. Always the heart. Date-night bestseller.\"", None, 4),
              ("Just browsing", "\"Browse away, hon. Everybody's got a jungle somewhere.\"")),
            L("Honey, a little grooming goes a long way. Charm, confidence, fewer things stuck in it...",
              ("Fair point", "\"I'm a professional.\"", None, 4),
              ("I like it wild", "\"Then let it ROAM. I respect a free spirit.\"")),
            L("It's {weekday}! Rhinestones are half off. Kidding, they're full price. But they sparkle.",
              ("Bedazzle me", "\"That's the spirit!\"", fx(mood=3), 5),
              ("Sparkle where??", "\"You know where.\"")),
        ], sti_risk=0.07),
    Npc("rick", "Slick Rick", "Salesman at Stiff Ride Motors", Character("penis", "Slick Rick", "Beige", "Brown", "goldchain"),
        "dealer", (670, 162), 41, daily=[
            L("What's it gonna take to put you in a Stallion GT TODAY? Besides $38,000. And good credit.",
              ("I'm just looking", "\"Looking is how it STARTS, friend.\""),
              ("Can I test drive?", "\"Only if you buy it first. Company policy.\"", None, 4)),
            L("Ten percent down, easy weekly payments! Insurance is mandatory though. Don't miss payments. The tow guy LOVES his job.",
              ("Sounds fair", "\"It's not, but thank you.\"", None, 3),
              ("Sounds like a trap", "\"A trap with HEATED SEATS.\"")),
            L("Happy {weekday}! The bus? Sure it's cheap. But does the bus make people jealous? Exactly.",
              ("Good point", "\"I'm a professional.\"", None, 5),
              ("The bus is fine", "He clutches his chest. \"Don't say that in here.\"")),
        ], sti_risk=0.14),
    Npc("chief", "Chief Salty", "Navy recruiter at Port Genitopia", Character("penis", "Chief Salty", "Ebony", "Gray", "sailorcap"),
        "navy", (250, 162), 49, daily=[
            L("Join the Navy and see the world! Mostly it's water. But it's WORLD water.",
              ("Anchors aweigh!", "\"Now you're talking like a sailor!\"", None, 5),
              ("I get seasick", "\"So did I. For eleven years.\"")),
            L("Got a college degree? Then you could be an officer: fly off a carrier, captain a sub, or command a warship.",
              ("Which is best?", "\"Subs are quiet, warships are loud, pilots are insufferable.\"", None, 4),
              ("No degree yet", "\"The university's up north. Or start as a sailor, no shame in it.\"")),
            L("It's {weekday}. I swabbed this deck three times today. It's a floor. On land. Old habits.",
              ("Very shiny", "\"Thank you. I can see my face in it.\"", None, 4),
              ("That's a lot", "\"Discipline!\"")),
        ], sti_risk=0.08),
    Npc("admiral", "Admiral Seaman", "Commands the Genitopia fleet", Character("vagina", "Adm. Seaman", "Brown", "Black", "officercap"),
        "navy", (760, 230), 55, decline="\"I'm married to the sea, sailor. And also to Gerald.\"", daily=[
            L("The {gossip_a} rumor is that the Raiders built a new submarine. My rumor is that we'll sink it.",
              ("Aye aye, Admiral!", "\"Good answer.\"", None, 5),
              ("A Raider sub?", "\"The 'Black Snake'. Ridiculous name. Dangerous boat.\"")),
            L("A good captain knows her ship, her crew and her coffee order. In that order. Actually, coffee first.",
              ("Coffee first", "\"You'll go far.\"", None, 6),
              ("Crew first", "\"Noble. Wrong, but noble.\"")),
            L("Happy {weekday}. Fair winds and following seas. That means 'have a nice day' in Navy.",
              ("Fair winds, Admiral", "\"Following seas, sailor.\"", None, 5),
              ("Nice day to you too", "\"Close enough.\"")),
        ]),
]
NPC_BY_KEY = {n.key: n for n in NPCS}
for _n in NPCS:
    for _i, _ln in enumerate(_n.daily):
        _ln.lid = f"{_n.key}:d{_i}"
    for _i, _ln in enumerate(_n.topical):
        _ln.lid = f"{_n.key}:t{_i}"
for _i, _ln in enumerate(SHARED_TOPICAL):
    _ln.lid = f"shared:{_i}"


# ---- choosing what to say ----------------------------------------------------------
def pick_line(gs: GameState, npc: Npc) -> Line:
    """Topical lines first (each once a day), then today's gossip, then the daily rotation."""
    said = gs.talked_today
    if gs.partner_key == npc.key and gs.relationship and f"{npc.key}/partner" not in said:
        return partner_line(gs, npc)
    for ln in npc.topical:
        if ln.cond and ln.cond(gs) and ln.lid not in said:
            return ln
    for ln in SHARED_TOPICAL:
        if ln.cond(gs) and f"{npc.key}/{ln.lid}" not in said:
            return Line(ln.text, ln.replies, ln.cond, f"{npc.key}/{ln.lid}")
    if f"{npc.key}/gossip" not in said and (gs.day + len(npc.key)) % 2 == 0:
        g = gossip_line(gs)
        g.lid = f"{npc.key}/gossip"
        return g
    order = list(range(len(npc.daily)))
    random.Random(gs.day * 131 + sum(map(ord, npc.key))).shuffle(order)
    today = sum(1 for x in said if x.startswith(npc.key + ":d"))
    return npc.daily[order[today % len(order)]]


def respond(gs: GameState, npc: Npc, line: Line, reply: Reply) -> None:
    gs.talks[npc.key] = gs.talks.get(npc.key, 0) + 1
    from .relationships import chat_with_partner
    chat_with_partner(gs, npc)
    gs.talked_today.add(line.lid)
    if npc.key == "boss" and line.cond:
        gs.affection["boss_bonus"] = 1
    change_affection(gs, npc, reply.aff)
    gs.say(f"You: \"{reply.text}\"  {npc.name}: {say(reply.response, gs)}")
    if reply.effect:
        reply.effect(gs)


def npcs_in(room: str, gs: GameState | None = None) -> list[Npc]:
    if gs is None:
        return [n for n in NPCS if n.room == room]
    spouse = gs.partner_key if gs.living_together and gs.slot >= 1 else None   # home after their morning shift
    out = [n for n in NPCS if (n.room == room and n.key != spouse) or (room == "home" and n.key == spouse)]
    if gs.date is not None and gs.date_place == "home":
        out = [n for n in out if n.name != gs.date.name]     # they're waiting in your bedroom
    return out


# ---- romance --------------------------------------------------------------------------
def affection(gs, npc: Npc) -> int:
    return gs.affection.get(npc.key, 0)


def change_affection(gs, npc: Npc, amount: int) -> None:
    if npc.decline:
        amount = min(amount, 3)
    gs.affection[npc.key] = max(0, min(100, affection(gs, npc) + amount))


def stage(gs, npc: Npc) -> str:
    a = affection(gs, npc)
    if npc.decline:
        return "Friendly"
    if gs.partner_key == npc.key and gs.relationship:
        from .relationships import title
        return title(npc, gs.relationship).capitalize()
    return "Stranger" if a < 15 else "Friend" if a < 35 else "Crush" if a < 65 else "Dating"


def as_partner(gs, npc: Npc) -> Partner:
    return Partner(npc.name, npc.age, npc.look.kind, npc.role, "", 0.6 + affection(gs, npc) / 250,
                   npc.sti_risk, npc.look.body_color, npc.look.hair_color)


def npc_for(name: str) -> Npc | None:
    return next((n for n in NPCS if n.name == name), None)


FLIRT_OK = ["{n} blushes and bites their lip. \"Keep talking.\"",
            "{n} laughs and touches your arm. \"You're trouble.\"",
            "{n} leans in closer. \"Is that a line? Because it's working.\""]
FLIRT_BAD = ["{n} raises an eyebrow. \"...Okay then.\"",
             "{n} pats your shoulder. \"Nice try, champ.\""]
DATES = [("dinner at Bean's", "You split a milkshake. Two straws. Very cute."),
         ("a walk around Genitopia Square", "You toss coins in the fountain and hold hands."),
         ("the batting cages", "They wrap their arms around you to 'fix your swing'. Sure."),
         ("Club Velvet", "You slow-dance to a fast song. Nobody cares.")]


def flirt(gs, npc: Npc) -> str | None:
    tag = f"flirt:{npc.key}"
    if tag in gs.talked_today:
        return f"Don't overdo it. Try {npc.name.split()[-1]} again tomorrow."
    gs.talked_today.add(tag)
    if npc.decline:
        gs.say(f"{npc.name}: {npc.decline}")
        return None
    chance = 0.3 + gs.charm / 140 + affection(gs, npc) / 200
    if gs.rng.random() < chance:
        change_affection(gs, npc, 10)
        gs.adjust(mood=6)
        gs.say(gs.rng.choice(FLIRT_OK).format(n=npc.name) + f" ({stage(gs, npc)})")
    else:
        change_affection(gs, npc, -3)
        gs.adjust(mood=-4)
        gs.say(gs.rng.choice(FLIRT_BAD).format(n=npc.name))
    return None


def go_on_date(gs, npc: Npc) -> str | None:
    if npc.decline:
        return None
    if affection(gs, npc) < 35:
        return f"{npc.name} isn't into you like that (yet). Flirt more!"
    tag = f"date:{npc.key}"
    if tag in gs.talked_today:
        return "You already went out today."
    if gs.money < 25:
        return "A date costs about $25."
    gs.talked_today.add(tag)
    gs.money -= 25
    where, what = gs.rng.choice(DATES)
    change_affection(gs, npc, 15)
    gs.adjust(mood=14, fullness=10)
    gs.say(f"You take {npc.name} to {where}. {what} ({stage(gs, npc)})")
    gs.advance()
    return None


def invite_home(gs, npc: Npc) -> str | None:
    if npc.decline:
        return None
    if affection(gs, npc) < 65:
        return f"{npc.name} wants to take things slower. Go on more dates."
    gs.date = as_partner(gs, npc)
    gs.date_place = "home"
    tub = " And bring your swimsuit... or don't." if "hottub" in gs.upgrades else ""
    gs.say(f"{npc.name}: \"Your place? I'll meet you there.\"{tub} (Head home to your bedroom.)")
    if "hottub" in gs.upgrades:
        change_affection(gs, npc, 5)
    return None


def after_hookup(gs, p: Partner) -> None:
    npc = npc_for(p.name)
    if npc:
        change_affection(gs, npc, 10)
