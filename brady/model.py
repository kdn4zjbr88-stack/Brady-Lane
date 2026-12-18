"""Core game state for Brady (set in the town of Genitopia). No pygame imports: logic stays testable."""
from __future__ import annotations

import random
from dataclasses import dataclass, field

TOWN_NAME = "Genitopia"
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
TIME_SLOTS = ["Morning", "Afternoon", "Evening", "Night"]
START_AGE = 21
DAYS_PER_YEAR = 12            # one game day is one month of life
PREGNANCY_SHOWS_AFTER = 4     # days until symptoms show up
LABOR_AFTER = 12              # days from conception to labor (game time is compressed)
SWIPES_PER_DAY = 12

CHARACTER_TYPES = ("penis", "vagina")

BODY_COLORS = {
    "Ebony": (74, 47, 34),
    "Brown": (122, 78, 52),
    "Tan": (176, 122, 84),
    "Beige": (222, 176, 140),
    "Pink": (240, 170, 175),
}
HAIR_COLORS = {
    "Black": (25, 22, 22),
    "Brown": (92, 58, 33),
    "Blonde": (226, 196, 110),
    "Red": (170, 60, 35),
    "Gray": (175, 175, 180),
}
ONESIE_COLORS = {
    "Sky": (120, 180, 235),
    "Bubblegum": (240, 140, 180),
    "Mint": (130, 210, 170),
    "Sunny": (245, 205, 90),
    "Lilac": (180, 150, 230),
}
BABY_ACCESSORIES = ("None", "Bow", "Beanie", "Pacifier")

# name: (price, charm bonus)
PIERCINGS = {
    "Ear": (40, 4),
    "Eyebrow": (55, 6),
    "Lip": (60, 7),
    "Tongue": (70, 8),
    "Intimate": (100, 12),
}

CRAVINGS = ["pickles & ice cream", "chocolate-dipped fries", "spicy tacos",
            "a whole watermelon", "peanut butter & pickles", "extra-cheesy nachos"]


def piercing_label(name: str, kind: str) -> str:
    if name == "Intimate":
        return "Prince Albert" if kind == "penis" else "Hood piercing"
    return name


NAMES_M = ["Marlon", "Andre", "Diego", "Malik", "Jordan", "Theo", "Kai", "Ravi", "Luca", "Dante"]
NAMES_F = ["Nia", "Imani", "Zoe", "Lena", "Maya", "Aaliyah", "Sofia", "Jade", "Priya", "Chloe"]
VIBES = ["Charming", "Shy", "Wild", "Sweet", "Mysterious", "Funny", "Sporty", "Nerdy", "Flirty"]
BIOS = [
    "Looking for trouble. The good kind.",
    "Will steal your hoodie. And your heart.",
    "Gym, tacos, bad decisions.",
    "Swipe right if you can keep up.",
    "I make great pancakes the morning after.",
    "Here for a good time, not a long time.",
    "Dog lover. Night owl. Excellent kisser.",
    "Tell me your best pickup line.",
    "Just moved to Genitopia. Show me around?",
    "My love language is late-night texts.",
]


def clamp(v: float, lo: float = 0, hi: float = 100) -> float:
    return max(lo, min(hi, v))


@dataclass
class Character:
    kind: str = "penis"
    name: str = "Brady"
    body_color: str = "Ebony"
    hair_color: str = "Black"
    accessory: str = ""          # NPC hats etc.


@dataclass
class Partner:
    name: str
    age: int  # always an adult
    anatomy: str  # "penis" or "vagina"
    vibe: str
    bio: str
    chemistry: float  # 0.3 - 1.0, scales how fun the night is
    sti_risk: float   # hidden chance of passing an infection without a condom
    skin: str = "Brown"
    hair: str = "Black"
    times: int = 0

    @property
    def label(self) -> str:
        return "Man" if self.anatomy == "penis" else "Woman"

    @property
    def look(self) -> Character:
        return Character(self.anatomy, self.name, self.skin, self.hair)

    @classmethod
    def random(cls, rng: random.Random, anatomy: str | None = None) -> "Partner":
        anatomy = anatomy or rng.choice(CHARACTER_TYPES)
        return cls(
            name=rng.choice(NAMES_M if anatomy == "penis" else NAMES_F),
            age=rng.randint(21, 45),
            anatomy=anatomy,
            vibe=rng.choice(VIBES),
            bio=rng.choice(BIOS),
            chemistry=round(rng.uniform(0.3, 1.0), 2),
            sti_risk=round(rng.uniform(0.03, 0.35), 2),
            skin=rng.choice(list(BODY_COLORS)),
            hair=rng.choice([h for h in HAIR_COLORS if h != "Gray"]),
        )


@dataclass
class Conception:
    day: int
    partner: str
    revealed: bool = False


@dataclass
class Baby:
    name: str = "Bean"
    skin: str = "Brown"
    hair: str = "Black"
    onesie: str = "Sky"
    accessory: str = "None"
    fullness: float = 80
    happiness: float = 80
    in_crib: bool = False
    crying: bool = False
    other_parent: str = ""
    hungry_ticks: int = 0
    diaper: float = 0           # 0 clean .. 100 very dirty
    diaper_ticks: int = 0
    health: float = 100
    sick: bool = False
    sick_days: int = 0
    born_day: int = 0
    last_checkup: int = 0
    stage: int = 0              # baby.STAGES: newborn, baby, toddler, kid
    potty: int = 0              # potty training sessions done
    milestones: list = field(default_factory=list)
    sitter_day: int = 0
    party_year: int = 0


@dataclass
class GameState:
    character: Character = field(default_factory=Character)
    rng: random.Random = field(default_factory=random.Random, repr=False)

    day: int = 1
    slot: int = 0  # index into TIME_SLOTS

    health: float = 100
    hygiene: float = 80
    energy: float = 80
    fullness: float = 70
    mood: float = 60
    hydration: float = 80
    money: int = 150
    condoms: int = 1
    formula: int = 0
    diapers: int = 0
    baby_food: int = 0

    infection: str | None = None
    conception: Conception | None = None   # hidden until symptoms or a test
    in_labor: bool = False
    labor_days: int = 0
    craving: str | None = None
    kids: list = field(default_factory=list)   # every child you're raising (Baby records)
    kid_focus: int = 0                         # which one gs.baby refers to (care actions apply to them)
    baby_needs_setup: bool = False         # UI shows the customize-your-baby screen
    piercings: list[str] = field(default_factory=list)
    piercing_heal: int = 0                 # slots until the newest piercing heals

    matches: list[Partner] = field(default_factory=list)
    date: Partner | None = None            # who is expecting you at the Apartments
    swipes_today: int = 0
    show_me: str = "everyone"              # dating app filter: penis / vagina / everyone

    job: str | None = "office"
    shifts: int = 0
    bills: list = field(default_factory=list)    # bills.Bill, created in __post_init__
    utilities_off: bool = False
    phone_off: bool = False
    upgrades: list[str] = field(default_factory=list)
    fitness: int = 0
    fame: int = 0
    team_wins: int = 0
    team_losses: int = 0
    last_game: str = ""
    played_today: bool = False
    cycle_day: int = 1
    period_supplies: int = 4
    painkillers: int = 0
    leaked_today: bool = False
    affection: dict = field(default_factory=dict)  # npc key -> 0..100
    date_place: str = "apartments"               # where your date is waiting: apartments / home
    talked_today: set = field(default_factory=set)
    # relationships: one exclusive partner who can become a fiance(e) and spouse
    partner_key: str | None = None
    partner_obj: object = None                   # a Partner (Spark/club) when your sweetheart isn't a resident
    family_warnings: int = 0
    living_together: bool = False
    dead: bool = False
    death_cause: str = ""
    # military
    deploy_orders_day: int = 0                   # day orders arrived (0 = none)
    deployments: int = 0
    medals: list[str] = field(default_factory=list)
    discharged: bool = False
    ranks: dict = field(default_factory=dict)    # branch -> rank index
    service: dict = field(default_factory=dict)  # branch -> service points
    # stock market
    prices: dict = field(default_factory=dict)
    price_history: dict = field(default_factory=dict)
    portfolio: dict = field(default_factory=dict)  # symbol -> shares
    cost_basis: dict = field(default_factory=dict)  # symbol -> total paid
    tip: str = ""
    news: list = field(default_factory=list)
    # football
    football_role: str = ""                      # "" / college / pro
    fg_made: int = 0
    football_played_day: int = 0
    football_record: dict = field(default_factory=lambda: {"college": [0, 0], "pro": [0, 0]})
    football_last: dict = field(default_factory=dict)
    fat: float = 20                              # junk food raises it; exercise lowers it
    muscle: float = 10                           # workouts and soldiering raise it
    degrees: list[str] = field(default_factory=list)
    major: str = ""                              # current university program
    credits: int = 0
    texts: list = field(default_factory=list)    # (sender, text) with your partner
    texts_today: int = 0
    pending_reply: str = ""
    bets: list = field(default_factory=list)     # casino.Bet on upcoming Ballers games
    mission_scores: list = field(default_factory=list)
    mission_name_cache: str = ""
    casino_net: int = 0
    relationship: str = ""                       # "" / dating / engaged / married
    together_since: int = 0
    last_partner_chat: int = 0
    has_ring: bool = False
    gifts: dict = field(default_factory=dict)    # gift name -> count
    # pets, clothes
    pets: list = field(default_factory=list)     # pets.Pet
    pet_food: int = 0
    wardrobe: list[str] = field(default_factory=list)
    wearing: str = ""
    events: list = field(default_factory=list)   # active TownEvents (see events.py)
    raining: bool = False
    talks: dict = field(default_factory=dict)    # npc key -> times talked
    # getting around, groceries and fishing
    car: str = ""                                # transport.CARS key you own ("" = none)
    car_trips: int = 0
    bus_rides: int = 0
    pantry: dict = field(default_factory=dict)   # grocery item -> portions
    fish: list = field(default_factory=list)     # [species, pounds, day caught] in your cooler
    has_rod: bool = False
    bait: int = 0
    fish_caught: int = 0
    # pensions: shifts worked at each employer over the whole game
    traits: dict = field(default_factory=dict)  # innate traits 1-10, see traits.py
    trait_xp: dict = field(default_factory=dict)  # practice banked toward the next level of each trait
    drunk: float = 0                            # 0-110, see booze.py
    hangover: bool = False
    blackout: bool = False
    on_ballers: bool = False                    # made the team at a tryout
    at_bats: int = 0
    hits_total: int = 0
    tryout_day: int = 0
    fb_tryout_day: int = 0
    folk_flirts: dict = field(default_factory=dict)   # townsperson name -> day you flirted
    academy: dict = field(default_factory=dict)       # "police"/"fire" -> sessions passed
    academy_day: dict = field(default_factory=dict)   # dept -> day of last session
    civic_points: dict = field(default_factory=dict)  # dept -> service points (promotions)
    civic_rank: dict = field(default_factory=dict)    # dept -> rank index
    home_lot: str = ""                          # your house in The Bushes ("" = the downtown place)
    home_mode: str = ""                         # "own" or "rent"
    grown: list = field(default_factory=list)   # family.GrownKid: your kids after they turn 18
    car_pos: tuple | None = None                # where you parked your car in town (None = at home)
    license_until: int = 0                      # license suspended until this day
    dui_count: int = 0
    swat_try_day: int = -99
    on_deployment: bool = False
    career_scores: list = field(default_factory=list)     # every real mission's score, for special forces
    branch_deployments: dict = field(default_factory=dict)  # "army"/"navy" -> deployments completed
    tattoos: list = field(default_factory=list)  # tattoo designs, in the order you got them
    pube_style: str = "natural"                 # see body.STYLES
    pube_dye: str = ""
    pube_gems: bool = False
    pube_day: int = 0                           # day it was last styled
    pube_dye_day: int = 0
    pube_gems_day: int = 0
    tenure: dict = field(default_factory=dict)
    pension_forfeit: list = field(default_factory=list)
    pension_paid: int = 0
    # relationship health with your partner (0-100), their wishes and quarrels
    rel_health: float = 0
    wish: str = ""
    wish_day: int = 0
    quarrel: str = ""
    last_quality: int = 0
    date_night_day: int = 0
    talk_day: int = 0
    chores_day: int = 0

    log: list[str] = field(default_factory=list)
    total_hookups: int = 0
    protected_hookups: int = 0
    infections_caught: int = 0
    game_over: bool = False
    end_reason: str = ""

    def __post_init__(self):
        from .bills import starting_bills
        if not self.bills:
            self.bills = starting_bills()
        self.cycle_day = self.rng.randint(1, 10)
        if not self.traits:
            from .traits import roll
            self.traits = roll(self.rng)
        from .stocks import init_market
        if not self.prices:
            init_market(self)

    # ---- helpers -------------------------------------------------------
    @property
    def weekday(self) -> str:
        return WEEKDAYS[(self.day - 1) % 7]

    @property
    def age(self) -> int:
        return START_AGE + (self.day - 1) // DAYS_PER_YEAR

    @property
    def time_name(self) -> str:
        return TIME_SLOTS[self.slot]

    @property
    def is_night_time(self) -> bool:
        return self.slot >= 2

    @property
    def is_carrier(self) -> bool:
        """True when *you* are the one who is pregnant."""
        return self.character.kind == "vagina"

    @property
    def pregnancy_days(self) -> int:
        return self.day - self.conception.day if self.conception else -1

    @property
    def visibly_pregnant(self) -> bool:
        return self.pregnancy_days >= PREGNANCY_SHOWS_AFTER

    @property
    def belly_stage(self) -> int:
        """0-3: how big the bump is drawn (only for a pregnant vagina character)."""
        if not self.is_carrier or not self.conception:
            return 0
        d = self.pregnancy_days
        return 0 if d < PREGNANCY_SHOWS_AFTER else 1 if d < 7 else 2 if d < 10 else 3

    @property
    def fat_level(self) -> int:
        return 0 if self.fat < 40 else 1 if self.fat < 60 else 2 if self.fat < 80 else 3

    @property
    def muscle_level(self) -> int:
        return 0 if self.muscle < 30 else 1 if self.muscle < 55 else 2 if self.muscle < 80 else 3

    def eat_junk(self, amount: float) -> None:
        self.fat = clamp(self.fat + amount)

    def exercise(self, muscle: float, burn: float) -> None:
        self.muscle = clamp(self.muscle + muscle)
        self.fat = clamp(self.fat - burn)

    @property
    def baby(self):
        """The kid you're currently looking after (one of self.kids), or None."""
        if not self.kids:
            return None
        return self.kids[min(self.kid_focus, len(self.kids) - 1)]

    @baby.setter
    def baby(self, kid) -> None:
        """Assigning a Baby focuses it (adding it if it's new); assigning None removes the focused kid."""
        if kid is None:
            if self.kids:
                self.kids.pop(min(self.kid_focus, len(self.kids) - 1))
            self.kid_focus = 0
        elif kid in self.kids:
            self.kid_focus = self.kids.index(kid)
        else:
            self.kids.append(kid)
            self.kid_focus = len(self.kids) - 1

    @property
    def baby_with_you(self) -> bool:
        return any(not k.in_crib for k in self.kids)

    @property
    def charm(self) -> int:
        from .cycle import charm_bonus
        c = 20 + sum(PIERCINGS[p][1] for p in self.piercings) + self.mood / 5
        c += self.fitness + self.fame // 2 + charm_bonus(self)
        c += self.muscle_level * 3 - max(0, self.fat_level - 1) * 5
        from .military import medal_charm
        c += medal_charm(self)
        if self.car:
            from .transport import CARS
            c += CARS[self.car].charm
        from .upgrades import curb_appeal
        c += curb_appeal(self)
        from .body import body_charm
        c += body_charm(self)
        c += (self.traits.get("looks", 5) - 5) * 2
        from .booze import charm_bonus as booze_charm
        c += booze_charm(self)
        if self.wearing:
            from .shops import ACCESSORIES
            c += ACCESSORIES[self.wearing][1]
        if self.hygiene >= 60:
            c += 10
        elif self.hygiene < 30:
            c -= 15
        return int(clamp(c))

    def say(self, msg: str) -> None:
        self.log.append(msg)
        del self.log[:-60]

    def adjust(self, **deltas: float) -> None:
        for stat, d in deltas.items():
            setattr(self, stat, clamp(getattr(self, stat) + d))

    def add_match(self, p: Partner) -> None:
        self.matches.append(p)
        del self.matches[:-8]

    def symptoms(self) -> list[str]:
        out = []
        if self.fullness <= 0:
            out.append("STARVING")
        if self.hydration < 15:
            out.append("DEHYDRATED" if self.hydration <= 0 else "Very thirsty")
        if self.energy <= 0:
            out.append("EXHAUSTED")
        if self.deploy_orders_day and not self.game_over:
            out.append("Deployment orders: report to Fort Genitopia!")
        if self.infection:
            out.append("Itching & burning. See a doctor!")
        if self.in_labor:
            out.append("IN LABOR! Get to the clinic!" if self.is_carrier
                       else f"{self.conception.partner} is in labor! Get to the clinic!")
        elif self.visibly_pregnant:
            out.append("Pregnant" if self.is_carrier else f"{self.conception.partner} is pregnant")
        if self.craving:
            who = "Craving" if self.is_carrier else f"{self.conception.partner} craves"
            out.append(f"{who}: {self.craving}")
        if self.piercing_heal:
            out.append("Fresh ink / piercing healing")
        from .cycle import phase
        if phase(self) == "period":
            out.append("On your period" + ("" if self.period_supplies else " (no supplies!)"))
        if self.utilities_off:
            out.append("Power & water off")
        if self.phone_off:
            out.append("Phone cut off")
        from .relationships import current as _partner, WISHES
        _p = _partner(self)
        if _p and self.quarrel:
            out.append(f"Fight with {_p.name}: make up (phone)")
        elif _p and self.wish and self.wish_day == self.day:
            out.append(f"{_p.name} wants: {WISHES[self.wish][0].lower()}")
        from .booze import level_name
        if level_name(self.drunk):
            out.append(level_name(self.drunk))
        from .transport import insurance_lapsed
        if self.car and insurance_lapsed(self):
            out.append("Car insurance lapsed: can't drive")
        focus = self.baby
        for kid in list(self.kids):
            if kid.crying:
                from .baby import needs
                self.baby = kid
                out.append(f"{kid.name}: " + (", ".join(needs(self)) or "crying"))
        if focus in self.kids:
            self.baby = focus
        return out

    # ---- time ----------------------------------------------------------
    def advance(self, slots: int = 1) -> None:
        """Pass time: stats decay, conditions tick, days roll over."""
        from .events import maybe_spawn_event, tick_events  # local: avoids a cycle
        for _ in range(slots):
            if self.game_over:
                return
            self._tick()
            from .stocks import tick as market_tick
            market_tick(self)
            from .booze import tick as booze_tick
            booze_tick(self)
            self.slot += 1
            if self.slot == 3:
                from .baseball import simulate_if_missed
                simulate_if_missed(self)
            if self.slot >= len(TIME_SLOTS):
                self.slot = 0
                self._new_day()
            tick_events(self)
            maybe_spawn_event(self)

    def _tick(self) -> None:
        tired = 2 if self.is_carrier and self.visibly_pregnant else 0
        tired += max(0, self.fat_level - 1)
        if self.fat_level == 3:
            self.adjust(health=-1)
        if self.on_deployment:      # the military feeds you, waters you and gives you a cot between missions
            self.adjust(fullness=-1, hygiene=-3, energy=-1, hydration=-1)
        else:
            self.adjust(fullness=-6, hygiene=-4, energy=-4 - tired, hydration=-5)
        if self.fullness < 15:
            self.adjust(health=-5, mood=-4)
        # going without food, water or sleep eventually kills you
        if self.fullness <= 0:
            self.adjust(health=-10)
            self._danger("starvation", "You're STARVING. Eat something now or you'll die.")
        if self.hydration <= 0:
            self.adjust(health=-12)
            self._danger("dehydration", "You're severely DEHYDRATED. Drink water now!")
        elif self.hydration < 15:
            self.adjust(health=-3, mood=-3)
        if self.energy <= 0:
            self.adjust(health=-8)
            self._danger("exhaustion", "You're collapsing from EXHAUSTION. Sleep!")
        if self.hygiene < 15:
            self.adjust(health=-2, mood=-3)
            if self.infection is None and self.rng.random() < 0.08:
                self._infect("Yeast infection" if self.character.kind == "vagina" else "Irritation infection")
                self.say("Poor hygiene caught up with you. Something itches...")
        if self.piercing_heal:
            self.piercing_heal -= 1
            if self.hygiene < 40 and self.infection is None and self.rng.random() < 0.15:
                self._infect("Infected piercing")
                self.say("Your fresh ink/piercing is red and throbbing. Not the fun kind. (Shower more!)")
        if self.energy < 10:
            self.adjust(health=-3, mood=-4)
        if self.infection:
            self.adjust(health=-4, mood=-2)
        if self.mood < 10:
            self.adjust(health=-2)
        if self.craving:
            self.adjust(mood=-3)
        if self.is_carrier and self.visibly_pregnant and not self.in_labor:
            roll = self.rng.random()
            if roll < 0.12:
                self.adjust(fullness=-15, health=-2, mood=-5)
                self.say("Morning sickness hits. You lose your lunch in a bush.")
            elif roll < 0.18:
                self.adjust(energy=-8, mood=-3)
                self.say("Your back aches and your feet are swollen. Pregnancy is a lot.")
        from .cycle import tick as cycle_tick
        cycle_tick(self)
        self._tick_baby()
        from .pets import tick as pets_tick
        pets_tick(self)
        self._check_end()

    def _tick_baby(self) -> None:
        from .baby import tick
        tick(self)

    def _new_day(self) -> None:
        self.day += 1
        self.swipes_today = 0
        self.date = None  # dates don't wait overnight
        self.played_today = False
        from .military import new_day as mil_new_day
        mil_new_day(self)
        self.texts_today = 0
        self.muscle = clamp(self.muscle - 0.5)             # use it or lose it (slowly)
        if self.pending_reply:
            self.texts.append(("them", self.pending_reply))
            self.say(f"Morning text: \"{self.pending_reply}\"")
            self.pending_reply = ""
        self.talked_today = set()
        from . import bills, cycle
        cycle.new_day(self)
        bills.new_day(self)
        from .relationships import new_day as rel_new_day
        rel_new_day(self)
        from .food import new_day as food_new_day
        food_new_day(self)
        from .jobs import pension_day
        pension_day(self)
        from .upgrades import exterior_day
        exterior_day(self)
        from .body import new_day as body_new_day
        body_new_day(self)
        from .baby import new_day as baby_new_day
        baby_new_day(self)
        from .family import new_day as family_new_day
        family_new_day(self)
        from .booze import new_day as booze_new_day
        booze_new_day(self)
        self._pregnancy_day()
        self._check_end()
        if self.day % 12 == 1 and self.day > 1:
            self.say(f"Happy birthday to you! You're {self.age} now.")

    def _pregnancy_day(self) -> None:
        c = self.conception
        if not c:
            return
        days = self.day - c.day
        partner = c.partner
        if self.in_labor:
            self.labor_days += 1
            if self.labor_days >= 2:
                from .actions import deliver
                if self.is_carrier:
                    self.say("You couldn't make it to the clinic. The baby arrived at home! Ow.")
                    self.adjust(health=-20)
                else:
                    self.say(f"{partner} gave birth without you. \"You MISSED it.\" Ouch.")
                    self.adjust(mood=-20)
                deliver(self)
            return
        if days == PREGNANCY_SHOWS_AFTER + 1 and not self.is_carrier and self.rng.random() < 0.35:
            self.say(f"{partner} texts: \"I thought about it a lot. I've decided to end the pregnancy. "
                     f"Thank you for respecting my choice.\"")
            self.conception = None
            self.craving = None
            return
        if days == PREGNANCY_SHOWS_AFTER:
            c.revealed = True
            if self.is_carrier:
                self.say("Your period is late, you're queasy and your belly feels... rounder. You're pregnant!")
            else:
                self.say(f"{partner} texts: \"hey... my period is late. I took a test. we're having a baby. "
                         f"and you're going to be there for this kid, right?\"")
            self.adjust(mood=-10)
        if days >= PREGNANCY_SHOWS_AFTER and self.craving is None and self.rng.random() < 0.6:
            self.craving = self.rng.choice(CRAVINGS)
            if self.is_carrier:
                self.say(f"You NEED {self.craving}. Right now. The Diner might have it.")
            else:
                self.say(f"{partner} texts: \"bring me {self.craving}. no questions.\"")
        if days >= LABOR_AFTER:
            self.in_labor = True
            self.labor_days = 0
            if self.is_carrier:
                self.say("Your water broke! Get to the Clinic NOW!")
            else:
                self.say(f"{partner}: \"IT'S TIME!!! Meet me at the Clinic!!\"")

    def _danger(self, cause: str, warning: str) -> None:
        self.death_cause = cause
        if not self.log or self.log[-1] != warning:
            self.say(warning)

    def die(self, cause: str) -> None:
        self.health = 0
        self.death_cause = cause
        self._check_end()

    def _infect(self, name: str) -> None:
        self.infection = name
        self.infections_caught += 1

    DEATHS = {
        "starvation": "You starved to death. Genitopia mourns. (Eat something next time!)",
        "dehydration": "You died of dehydration. Water is free, friend.",
        "exhaustion": "You collapsed from exhaustion and never got up. Sleep is not optional.",
        "killed in action": "Killed in action defending Genitopia. Your name is on the memorial in the square.",
    }

    def _check_end(self) -> None:
        if self.health <= 0 and not self.game_over:
            self.game_over = True
            self.dead = True
            self.end_reason = self.DEATHS.get(self.death_cause,
                                              "Your health hit zero and you died. Look after yourself out there!")

    # ---- scoring -------------------------------------------------------
    def score(self) -> int:
        days = self.day
        baby = sum((k.happiness + k.fullness + k.health) / 3 for k in self.kids)
        return int(days * 10 + self.mood + self.health + self.money / 5 + self.charm + baby
                   + len(self.upgrades) * 20 + self.team_wins * 10 + len(self.pets) * 15
                   + {"": 0, "dating": 40, "engaged": 80, "married": 150}[self.relationship]
                   + self.protected_hookups * 15 - self.infections_caught * 40
                   + len(self.medals) * 40 + self.fg_made * 10 - (150 if self.dead else 0)
                   + self.portfolio_value() / 10 + sum(self.ranks.values()) * 25 + self.fish_caught * 5
                   + (60 if self.car else 0) + (self.rel_health if self.relationship else 0)
                   + self.pension_paid / 5)

    def portfolio_value(self) -> float:
        return sum(self.prices.get(sym, 0) * n for sym, n in self.portfolio.items())
