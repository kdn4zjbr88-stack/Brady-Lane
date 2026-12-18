import random

from brady import actions
from brady.model import Character, GameState, Partner


def new_game(seed=1, kind="penis"):
    return GameState(character=Character(kind=kind), rng=random.Random(seed))


def partner(anatomy="vagina", sti=0.0):
    return Partner("Sam", 30, anatomy, "Sweet", "bio", 1.0, sti)


def test_actions_advance_time_and_roll_days():
    gs = new_game()
    for _ in range(4):
        actions.shower(gs)
    assert gs.day == 2 and gs.slot == 0


def test_sleep_restores_energy_and_moves_to_morning():
    gs = new_game()
    gs.energy = 10
    actions.sleep(gs)
    assert gs.day == 2 and gs.slot == 0 and gs.energy == 100


def test_condom_hookup_uses_condom_and_needs_one():
    gs = new_game()
    p = partner()
    assert actions.hook_up(gs, p, "condom") is None
    assert gs.condoms == 0 and gs.protected_hookups == 1
    assert actions.hook_up(gs, p, "condom") is not None


def test_unprotected_with_risky_partner_infects_and_clinic_cures():
    gs = new_game()
    actions.hook_up(gs, partner(sti=1.0), "inside")
    assert gs.infection is not None
    actions.clinic(gs)
    assert gs.infection is None


def pay_all(gs):
    from brady import bills
    for b in gs.bills:
        if b.due_day - gs.day <= 1:
            bills.pay(gs, b.key)


def live_days(gs, until):
    gs.money = 10_000
    gs.formula = 99
    gs.period_supplies = 999
    while not until() and not gs.game_over:
        pay_all(gs)
        actions.drink_water(gs)
        actions.eat(gs)
        actions.shower(gs)
        if gs.baby:
            actions.feed_baby(gs)
            actions.cuddle_baby(gs)
        actions.sleep(gs)


def test_pregnancy_shows_then_labor_then_baby():
    gs = new_game(kind="vagina")
    gs.rng.random = lambda: 0.0  # every roll hits
    actions.hook_up(gs, partner("penis"), "inside")
    assert gs.conception is not None and gs.belly_stage == 0
    gs.rng.random = lambda: 0.5              # normal luck from here on (no morning sickness every turn)
    assert not any("regnant" in x for x in gs.symptoms())
    live_days(gs, lambda: gs.visibly_pregnant)
    assert gs.belly_stage >= 1 and any("Pregnant" in x for x in gs.symptoms())
    live_days(gs, lambda: gs.in_labor)
    assert gs.in_labor and not gs.game_over
    assert actions.deliver_at_clinic(gs) is None
    assert gs.baby is not None and gs.baby_needs_setup and gs.conception is None


def test_cravings_are_satisfied_at_diner():
    gs = new_game(kind="vagina")
    gs.rng.random = lambda: 0.0
    actions.hook_up(gs, partner("penis"), "inside")
    live_days(gs, lambda: gs.craving is not None)
    assert gs.craving
    actions.satisfy_craving(gs)
    assert gs.craving is None


def test_missed_labor_still_delivers():
    gs = new_game()
    gs.rng.random = lambda: 0.0
    actions.hook_up(gs, partner("vagina"), "inside")
    gs.rng.random = lambda: 0.5          # partner keeps the pregnancy
    live_days(gs, lambda: gs.baby is not None)
    assert gs.baby is not None and not gs.in_labor


def test_baby_needs_care_and_crib():
    gs = new_game()
    actions.deliver(gs)
    b = gs.baby
    b.fullness = b.happiness = 10
    gs.advance()
    assert b.crying
    assert actions.feed_baby(gs) is None and actions.cuddle_baby(gs) is None
    assert not b.crying
    actions.crib_baby(gs)
    assert b.in_crib and not gs.baby_with_you
    assert actions.feed_baby(gs) is not None


def test_no_drinking_while_pregnant():
    gs = new_game(kind="vagina")
    gs.rng.random = lambda: 0.0
    actions.hook_up(gs, partner("penis"), "inside")
    live_days(gs, lambda: gs.visibly_pregnant)
    assert actions.drink(gs) is not None


def test_no_pregnancy_with_same_anatomy():
    gs = new_game()
    gs.rng.random = lambda: 0.0
    actions.hook_up(gs, partner("penis"), "inside")
    assert gs.conception is None


def test_morning_after_pill_works_early():
    gs = new_game(kind="vagina")
    gs.rng.random = lambda: 0.0
    actions.hook_up(gs, partner("penis"), "inside")
    actions.morning_after_pill(gs)
    assert gs.conception is None


def test_piercings_cost_money_and_raise_charm():
    gs = new_game()
    before = gs.charm
    assert actions.get_piercing(gs, "Lip") is None
    assert gs.money == 90 and "Lip" in gs.piercings and gs.charm > before - 5
    assert actions.get_piercing(gs, "Lip") is not None


def test_swipe_limit_and_matching():
    gs = new_game()
    gs.rng.random = lambda: 0.0
    assert actions.swipe(gs, actions.new_profile(gs), True) is True
    assert len(gs.matches) == 1
    gs.swipes_today = 99
    assert isinstance(actions.swipe(gs, actions.new_profile(gs), True), str)


def test_dating_filter():
    gs = new_game()
    gs.show_me = "penis"
    assert all(actions.new_profile(gs).anatomy == "penis" for _ in range(20))


def test_text_match_works_any_time_of_day():
    gs = new_game()
    p = partner()
    assert gs.slot == 0
    actions.text_match(gs, p)
    assert gs.date is p and gs.date_place == "apartments"


def test_starvation_ends_game():
    gs = new_game()
    gs.money = 0
    while not gs.game_over:
        actions.shower(gs)
    assert gs.health <= 0


def test_life_goes_on_past_100_days():
    gs = new_game()
    gs.money = 100_000
    while gs.day <= 130:
        pay_all(gs)
        actions.drink_water(gs)
        actions.eat(gs)
        actions.shower(gs)
        actions.sleep(gs)
    assert not gs.game_over and gs.age == 21 + 130 // 12


def test_events_and_flash_sale():
    from brady import events
    gs = new_game()
    assert actions.piercing_price(gs, "Lip") == 60
    events.spawn(gs, "flashsale")
    assert actions.piercing_price(gs, "Lip") == 30
    ev = events.spawn(gs, "wallet", 700, 920)
    turn_in = events.options(gs, ev)[0]
    turn_in.fn(gs)
    assert ev not in gs.events and gs.money == 170


def test_events_spawn_over_time():
    gs = new_game(seed=3)
    gs.money = 10_000
    seen = set()
    for _ in range(40):
        actions.shower(gs)
        seen |= {e.key for e in gs.events}
        actions.eat(gs)
    assert len(seen) >= 3


def test_npc_dialogue():
    from brady import npcs
    gs = new_game()
    granny = npcs.NPC_BY_KEY["granny"]
    line = npcs.pick_line(gs, granny)
    npcs.respond(gs, granny, line, line.replies[1])
    assert gs.talks["granny"] == 1 and "Granny" in gs.log[-1]
    gs.hygiene = 10
    gs.day = 2                                    # a Tuesday: no weekday chatter first
    assert "shower" in npcs.pick_line(gs, npcs.NPC_BY_KEY["officer"]).text


# ---- jobs, bills, cycle, upgrades, baseball, romance ---------------------------------
def test_jobs_apply_work_and_raise():
    from brady import jobs
    gs = new_game()
    assert gs.job == "office"
    gs.slot = 3
    assert jobs.work(gs) is not None            # office is closed at night
    gs.mood, gs.hygiene = 0, 0
    assert jobs.apply(gs, "bartender") is not None and gs.job == "office"   # not charming enough
    gs.mood = 100
    gs.hygiene = 100
    assert jobs.apply(gs, "bartender") is None and gs.job == "bartender"
    gs.money = 0
    gs.slot = 2
    gs.energy = 100
    assert jobs.work(gs) is None and gs.money >= 40
    gs.shifts = jobs.RAISE_EVERY
    assert jobs.pay_for(gs) == 40 + jobs.RAISE


def test_bills_late_fees_shutoffs_and_eviction():
    from brady import bills
    gs = new_game()
    gs.money = 0
    while gs.day < 10 and not gs.game_over:
        actions.sleep(gs)
        gs.hygiene = gs.fullness = gs.health = 100
    assert gs.utilities_off and gs.phone_off
    assert actions.shower(gs) is not None
    gs.money = 1000
    assert bills.pay(gs, "utilities") is None and not gs.utilities_off
    rent = next(b for b in gs.bills if b.key == "rent")
    assert rent.late
    while not gs.game_over:
        actions.sleep(gs)
        gs.hygiene = gs.fullness = gs.health = 100
    assert "Evicted" in gs.end_reason


def test_menstrual_cycle_period_supplies_and_fertility():
    from brady import cycle
    gs = new_game(kind="vagina")
    gs.cycle_day = cycle.CYCLE_LEN          # tomorrow the period starts
    gs.period_supplies = 0
    actions.sleep(gs)
    assert cycle.phase(gs) == "period"
    hyg = gs.hygiene
    gs.advance()
    assert gs.leaked_today and gs.hygiene < hyg
    assert actions.buy_supplies(gs) is None and gs.period_supplies == 6
    gs.cycle_day = 5
    assert cycle.fertility(gs) > 1 and cycle.charm_bonus(gs) > 0
    gs.conception = __import__("brady.model", fromlist=["Conception"]).Conception(gs.day, "X")
    assert cycle.phase(gs) is None            # pregnancy pauses the cycle


def test_penis_character_has_no_cycle():
    from brady import cycle
    gs = new_game()
    assert cycle.phase(gs) is None


def test_house_upgrades():
    from brady import upgrades
    gs = new_game()
    gs.money = 2000
    assert upgrades.cook(gs) is None or "kitchen" not in gs.upgrades
    assert upgrades.buy(gs, "hottub") is None and "hottub" in gs.upgrades
    assert upgrades.buy(gs, "hottub") is not None
    util = next(b for b in gs.bills if b.key == "utilities")
    assert util.amount(gs) > util.base
    upgrades.buy(gs, "gym")
    gs.energy = 100
    upgrades.workout(gs)
    gs.hygiene, gs.mood = 100, 50
    assert gs.fitness == 2


def test_baseball_schedule_sim_and_batting():
    from brady import baseball
    gs = new_game()
    gs.money = 10_000
    while gs.day < 4:
        actions.eat(gs)
    assert gs.team_wins + gs.team_losses == 1 and gs.last_game      # day 3 game simulated
    ab = baseball.AtBat("game")
    ab.new_pitch(gs.rng)
    ab.is_strike = True
    assert baseball.judge_swing(ab, baseball.SWEET) == "homer"
    assert baseball.judge_swing(ab, 0.2) == "miss"
    for _ in range(4):
        baseball.resolve(ab, "homer")
    assert ab.done
    gs.day, gs.slot, gs.played_today = 6, 2, False
    baseball.finish(gs, ab)
    assert gs.team_wins + gs.team_losses == 2 and gs.fame > 0


def test_romance_flirt_date_invite_and_decline():
    from brady import npcs
    gs = new_game()
    gs.money = 1000
    gs.rng.random = lambda: 0.0
    coach = npcs.NPC_BY_KEY["coach"]
    npcs.flirt(gs, coach)
    assert npcs.affection(gs, coach) == 10
    assert npcs.flirt(gs, coach) is not None       # once a day
    assert npcs.go_on_date(gs, coach) is not None  # not enough affection yet
    gs.affection["coach"] = 70
    assert npcs.go_on_date(gs, coach) is None and npcs.affection(gs, coach) == 85
    gs.slot = 2
    assert npcs.invite_home(gs, coach) is None and gs.date.name == "Coach Rod" and gs.date_place == "home"
    assert coach not in npcs.npcs_in("ballpark", gs)
    actions.hook_up(gs, gs.date, "condom")
    assert npcs.affection(gs, coach) == 95 and gs.date is None
    granny = npcs.NPC_BY_KEY["granny"]
    gs.affection["granny"] = 90
    assert npcs.go_on_date(gs, granny) is None and npcs.affection(gs, granny) == 90


def test_dialogue_changes_day_to_day():
    from brady import npcs
    gs = new_game()
    mayor = npcs.NPC_BY_KEY["mayor"]
    seen = set()
    for d in range(1, 15):
        gs.day = d
        gs.talked_today = set()
        seen.add(npcs.say(npcs.pick_line(gs, mayor).text, gs))
    assert len(seen) >= 6
    gs.raining = True
    gs.talked_today = set()
    gs.day = 2
    assert "rain" in npcs.pick_line(gs, mayor).text


# ---- relationships, marriage, abortion, pets, boutique ----------------------------
def test_relationship_to_marriage():
    from brady import npcs, relationships as rel
    gs = new_game()
    gs.money = 5000
    jaz = npcs.NPC_BY_KEY["jaz"]
    gs.affection["jaz"] = 50
    rel.ask_out(gs, jaz)
    assert not gs.relationship                       # not ready yet
    gs.affection["jaz"] = 80
    assert rel.ask_out(gs, jaz) is None and gs.relationship == "dating" and gs.partner_key == "jaz"
    assert npcs.stage(gs, jaz) == "Girlfriend"
    assert rel.ask_out(gs, npcs.NPC_BY_KEY["coach"]) is not None     # already taken
    assert rel.propose(gs, jaz) is not None          # no ring
    rel.buy_ring(gs)
    assert rel.propose(gs, jaz) is not None          # too soon
    gs.day += 3
    gs.affection["jaz"] = 90
    assert rel.propose(gs, jaz) is None and gs.relationship == "engaged"
    assert rel.wedding(gs) is None and gs.relationship == "married"
    rent = next(b for b in gs.bills if b.key == "rent")
    assert rent.amount(gs) == 70
    money = gs.money
    actions.sleep(gs)
    assert gs.money >= money + rel.DAILY_SPOUSE_INCOME - 1
    gs.slot = 2
    assert jaz in npcs.npcs_in("home", gs) and jaz not in npcs.npcs_in("town", gs)


def test_gifts_raise_affection_more_for_partner():
    from brady import npcs, relationships as rel
    gs = new_game()
    gs.money = 500
    fern = npcs.NPC_BY_KEY["fern"]
    rel.buy_gift(gs, "Roses")
    assert rel.give_gift(gs, fern, "Roses") is None and npcs.affection(gs, fern) == 8
    assert rel.give_gift(gs, fern, "Roses") is not None


def test_cheating_gets_you_dumped():
    from brady import npcs
    gs = new_game()
    gs.partner_key, gs.relationship = "coach", "dating"
    gs.affection["coach"] = 90
    gs.rng.random = lambda: 0.0
    actions.hook_up(gs, partner("vagina"), "condom") if gs.condoms else None
    assert gs.relationship == "" and npcs.affection(gs, npcs.NPC_BY_KEY["coach"]) == 30


def test_abortion_options_and_limits():
    from brady.model import Conception
    gs = new_game(kind="vagina")
    gs.money = 1000
    assert actions.abortion(gs, "pill") is not None           # not pregnant
    gs.conception = Conception(gs.day - 5, "Andre", revealed=True)
    assert actions.abortion(gs, "pill") is None and gs.conception is None and gs.money == 850
    gs.conception = Conception(gs.day - 9, "Andre", revealed=True)
    assert actions.abortion(gs, "pill") is not None           # too far along for pills
    assert actions.abortion(gs, "procedure") is None and gs.conception is None
    gs.conception = Conception(gs.day - 11, "Andre", revealed=True)
    assert actions.abortion(gs, "procedure") is not None


def test_partner_may_choose_to_end_pregnancy():
    gs = new_game()
    gs.rng.random = lambda: 0.0
    actions.hook_up(gs, partner("vagina"), "inside")
    live_days(gs, lambda: gs.day > 8)
    assert gs.conception is None and gs.baby is None
    assert any("end the pregnancy" in m for m in gs.log)


def test_pets():
    from brady import pets
    gs = new_game()
    gs.money = 1000
    for kind in ("testicles", "ovaries"):
        assert pets.buy(gs, kind) is None
    assert pets.buy(gs, "sperm") is not None                  # max two
    p = gs.pets[0]
    p.fullness = p.happiness = 10
    assert pets.feed(gs, 0) is None and pets.play(gs, 0) is None
    assert p.fullness == 100 and p.happiness == 100
    gs.pet_food = 0
    assert pets.feed(gs, 1) is not None


def test_boutique_accessories_change_look_and_charm():
    from brady import shops
    gs = new_game()
    gs.money = 1000
    gs.mood = 50
    before = gs.charm
    assert shops.buy_or_wear(gs, "goldchain") is None
    gs.mood = 50
    assert gs.character.accessory == "goldchain" and gs.charm == before + 8
    shops.buy_or_wear(gs, "goldchain")                         # take it off
    assert gs.wearing == "" and gs.character.accessory == ""


def test_gym_and_trainer_job():
    from brady import jobs, shops
    gs = new_game()
    gs.energy = 100
    assert shops.gym_workout(gs) is None and gs.fitness == 2 and gs.money == 140
    gs.mood = gs.hygiene = 100
    assert jobs.apply(gs, "trainer") is None
    gs.energy, gs.slot = 100, 0
    assert shops.gym_workout(gs) is None and gs.money == 140


# ---- asking out after hooking up, and dads raising babies ---------------------------
def test_ask_spark_match_out_after_hookup_then_marry():
    from brady import relationships as rel
    gs = new_game()
    gs.money = 5000
    p = partner("vagina")
    gs.rng.random = lambda: 0.0
    actions.hook_up(gs, p, "condom")
    assert rel.can_ask(gs, p)
    rel.ask_after_hookup(gs, p)
    assert gs.relationship == "dating" and gs.partner_obj is p and gs.partner_key is None
    assert rel.title(p, gs.relationship) == "girlfriend" and rel.current(gs) is p
    assert not rel.can_ask(gs, partner("penis"))
    rel.buy_ring(gs)
    gs.day += 3
    gs.affection[f"p:{p.name}"] = 90
    assert rel.propose(gs, p) is None and gs.relationship == "engaged"
    assert rel.wedding(gs) is None and gs.relationship == "married"


def test_turned_down_after_hookup():
    from brady import relationships as rel
    gs = new_game()
    p = partner("penis")
    gs.rng.random = lambda: 0.99
    rel.ask_after_hookup(gs, p)
    assert gs.relationship == ""


def test_ask_resident_out_after_hookup():
    from brady import npcs, relationships as rel
    gs = new_game()
    gs.rng.random = lambda: 0.0
    rocco = npcs.NPC_BY_KEY["rocco"]
    rel.ask_after_hookup(gs, rocco)
    assert gs.partner_key == "rocco" and npcs.stage(gs, rocco) == "Boyfriend"


def test_dad_raises_the_baby():
    gs = new_game()                                  # penis character
    gs.rng.random = lambda: 0.0
    actions.hook_up(gs, partner("vagina"), "inside")
    gs.rng.random = lambda: 0.5                      # she keeps the pregnancy
    live_days(gs, lambda: gs.baby is not None)
    assert gs.baby and gs.baby.other_parent == "Sam" and gs.baby_with_you
    assert any("Dad" in m for m in gs.log)


def test_neglected_baby_goes_to_other_parent_with_child_support():
    gs = new_game()
    actions.deliver(gs)
    gs.baby.other_parent = "Sam"
    gs.money = 10_000
    for _ in range(2):
        gs.baby.fullness = 0
        gs.baby.hungry_ticks = 3
        gs.advance()
    assert gs.baby is None and any(b.key == "support" for b in gs.bills)


# ---- moving in, threesomes, watchable baseball, casino, sportsbook ------------------
def test_move_in_together_splits_rent():
    from brady import npcs, relationships as rel
    gs = new_game()
    jaz = npcs.NPC_BY_KEY["jaz"]
    gs.affection["jaz"] = 90
    rel.ask_out(gs, jaz)
    assert rel.move_in(gs, jaz) is None and gs.living_together   # they say yes right away
    assert rel.move_in(gs, jaz) is not None
    rent = next(b for b in gs.bills if b.key == "rent")
    assert rent.amount(gs) == 70
    gs.slot = 3
    assert jaz in npcs.npcs_in("home", gs)
    rel.caught_cheating.__globals__  # noqa: B018 (module loaded)
    gs.rng.random = lambda: 0.0
    rel.caught_cheating(gs, "Somebody")
    assert not gs.living_together and gs.relationship == ""


def test_threesome_consent_risks_and_partner_reaction():
    from brady import relationships as rel
    gs = new_game()
    a, b = partner("vagina"), Partner("Kai", 28, "penis", "Wild", "bio", 1.0, 1.0)
    gs.condoms = 2
    gs.rng.random = lambda: 0.0
    assert actions.threesome_consent(gs, a, b)
    assert actions.threesome(gs, a, b, "condom") is None and gs.condoms == 0
    assert a.times == 1 and b.times == 1
    gs2 = new_game(kind="vagina")
    gs2.rng.random = lambda: 0.0
    actions.threesome(gs2, partner("penis"), Partner("Kai", 28, "penis", "Wild", "bio", 1.0, 1.0), "none")
    assert gs2.conception is not None and gs2.infection is not None
    gs3 = new_game()
    gs3.partner_obj, gs3.partner_key, gs3.relationship = a, None, "dating"
    gs3.rng.random = lambda: 0.0
    actions.threesome(gs3, a, b, "none")
    assert gs3.relationship == "dating"                       # partner was part of it


def test_watchable_game_sim_finishes_and_settles_bets():
    from brady import baseball, casino
    gs = new_game()
    gs.day, gs.slot = 3, 2
    gs.money = 1000
    assert casino.place_bet(gs, "ballers", 100) is None and casino.place_bet(gs, "under", 50) is None
    sim = baseball.new_watch(gs)
    plays = []
    while not sim.over:
        plays.append(sim.next_play(gs.rng))
    assert plays and sim.score["ballers"] != sim.score["opp"]
    assert all(p.text for p in plays)
    money = gs.money
    baseball.finish_watched(gs, sim, "stadium")
    assert gs.bets == [] and gs.played_today and gs.team_wins + gs.team_losses == 1
    assert gs.money != money or gs.casino_net < 0


def test_slots_blackjack_roulette():
    from brady import casino
    gs = new_game()
    gs.money = 1000
    reels, win = casino.spin_slots(gs, 5)
    assert len(reels) == 3 and win == casino.slot_payout(reels, 5)
    assert casino.slot_payout(["seven"] * 3, 5) == 250
    bj = casino.Blackjack(bet=10)
    bj.deal(gs)
    while bj.state == "playing":
        bj.stand(gs)
    assert bj.state == "done" and bj.result
    assert casino.hand_value([("A", "hearts"), ("K", "spades")]) == 21
    assert casino.hand_value([("A", "hearts"), ("A", "spades"), ("9", "clubs")]) == 21
    n, win = casino.spin_roulette(gs, "red", 10)
    assert 0 <= n <= 36 and win in (0, 20)
    gs.money = 5
    assert isinstance(casino.spin_roulette(gs, "red", 10), str)


# ---- military, university, texting, body ------------------------------------------
def test_body_fat_and_muscle():
    gs = new_game()
    gs.money = 10_000
    assert gs.fat_level == 0 and gs.muscle_level == 0
    for _ in range(10):
        actions.eat(gs)
    assert gs.fat_level >= 2
    chubby_charm = gs.charm
    for _ in range(8):
        actions.salad(gs)
    assert gs.fat < 80
    from brady import shops
    for _ in range(10):
        gs.energy = 100
        shops.gym_workout(gs)
    assert gs.muscle_level >= 2
    assert "Body:" in actions.body_report(gs)
    gs.mood = 50
    assert gs.charm != chubby_charm


def test_university_degree_unlocks_pilot_and_manager():
    from brady import jobs, university
    gs = new_game()
    gs.money = 1000
    assert jobs.apply(gs, "pilot") is not None                 # no degree
    assert university.enroll(gs, "Aviation") is None and gs.major == "Aviation"
    q, answers, right = university.quiz_for(gs)
    assert q and len(answers) == 3 and 0 <= right < 3
    while "Aviation" not in gs.degrees:
        gs.slot, gs.energy = 0, 100
        assert university.attend(gs, aced=True) is None
    assert gs.major == "" and jobs.apply(gs, "pilot") is None and gs.job == "pilot"
    gs.slot, gs.energy = 0, 100
    money = gs.money
    assert jobs.work(gs, 1.0) is None and gs.money - money >= 130


def test_soldier_job_performance_pay_and_muscle():
    from brady import jobs
    gs = new_game()
    assert jobs.apply(gs, "soldier") is None
    gs.slot, gs.energy, gs.money = 0, 100, 0
    jobs.work(gs, 0.0)
    low = gs.money
    gs.slot, gs.energy, gs.money = 0, 100, 0
    muscle = gs.muscle
    jobs.work(gs, 1.0)
    assert gs.money > low and gs.muscle > muscle


def test_texting_partner_day_and_night():
    from brady import relationships as rel, texting
    gs = new_game()
    assert texting.send(gs, "miss") is not None              # nobody to text
    p = partner("vagina")
    gs.rng.random = lambda: 0.0
    rel.ask_after_hookup(gs, p)
    gs.slot = 1
    assert texting.send(gs, "doing") is None
    assert gs.texts[-1][0] == "them"
    gs.slot = 3
    assert texting.send(gs, "love") is None
    assert gs.texts[-1][0] == "info" and gs.pending_reply
    actions.sleep(gs)
    assert gs.texts[-1][0] == "them" and not gs.pending_reply
    gs.slot = 2
    texting.send(gs, "over")
    assert gs.date is not None and gs.date_place == "home"


def test_partner_moves_in_and_is_home():
    from brady import npcs, relationships as rel
    gs = new_game()
    gs.affection["coach"] = 90
    coach = npcs.NPC_BY_KEY["coach"]
    rel.ask_out(gs, coach)
    assert rel.move_in(gs, coach) is None and gs.living_together
    gs.slot = 1
    assert coach in npcs.npcs_in("home", gs)
    gs.slot = 0
    assert coach not in npcs.npcs_in("home", gs)


# ---- war, medals, death, football ------------------------------------------------
def test_deployment_orders_awol_and_medals():
    from brady import jobs, military
    gs = new_game()
    jobs.apply(gs, "soldier")
    gs.shifts = 3
    gs.rng.random = lambda: 0.0
    military.new_day(gs)
    assert gs.deploy_orders_day == gs.day
    gs.day += 2
    military.new_day(gs)
    assert gs.job is None and gs.discharged                      # AWOL
    jobs.apply(gs, "soldier")
    assert military.start_deployment(gs) is None
    gs.rng.random = lambda: 0.5
    assert military.resolve_mission(gs, 0.95, 80) == "ok" and "Silver Star" in gs.medals
    assert military.resolve_mission(gs, 0.7, 50) == "ok" and "Bronze Star" in gs.medals
    military.end_deployment(gs)
    assert "Deployment Ribbon" in gs.medals and gs.deployments == 1


def test_wounded_and_killed_in_action():
    from brady import jobs, military
    gs = new_game()
    jobs.apply(gs, "pilot") if False else jobs.apply(gs, "soldier")
    gs.rng.random = lambda: 0.5
    assert military.resolve_mission(gs, 0.6, 0) == "wounded" and "Purple Heart" in gs.medals
    gs2 = new_game()
    jobs.apply(gs2, "soldier")
    gs2.rng.random = lambda: 0.5
    assert military.resolve_mission(gs2, 0.1, 0) == "kia"
    assert gs2.game_over and gs2.dead and "Killed in action" in gs2.end_reason


def test_dying_of_thirst_hunger_and_exhaustion():
    gs = new_game()
    gs.money = 10_000
    while not gs.game_over:                     # eats and sleeps but never drinks
        actions.eat(gs)
        actions.sleep(gs)
    assert gs.dead and "dehydration" in gs.end_reason
    gs2 = new_game()
    while not gs2.game_over:                    # drinks but never eats
        actions.drink_water(gs2)
        actions.sleep(gs2)
    assert gs2.dead and "starved" in gs2.end_reason
    gs3 = new_game()
    gs3.money = 10_000
    while not gs3.game_over:                    # never sleeps
        actions.drink_water(gs3)
        actions.eat(gs3)
    assert gs3.dead and "exhaustion" in gs3.end_reason
    assert any("STARVING" in m or "DEHYDRATED" in m or "EXHAUSTION" in m for m in gs2.log + gs3.log)


def test_football_schedule_sim_kicks_and_roles():
    from brady import casino, football
    gs = new_game()
    gs.day, gs.slot = 6, 1                      # day 6 is a Saturday
    assert football.game_on(gs) == "college"
    sim = football.new_sim(gs, "college")
    drives = []
    while not sim.over:
        drives.append(sim.next_drive(gs.rng))
    assert drives and sim.score["home"] != sim.score["away"] and all(d.text for d in drives)
    assert football.kick_result(0.0, 1.0, 30) and not football.kick_result(0.9, 1.0, 30)
    assert not football.kick_result(0.0, 0.2, 50)
    assert football.walk_on(gs) is not None      # not a student
    gs.major = "Business"
    assert football.walk_on(gs) is None and gs.football_role == "college"
    assert football.tryout(gs) is not None
    gs.money = 500
    casino.place_football_bet(gs, "college", "home", 50)
    home, away = football.play_result(gs, "college", 4, 4)
    football.finish_game(gs, "college", home, away, played=True)
    assert gs.fg_made == 4 and not gs.bets and sum(gs.football_record["college"]) == 1
    assert football.tryout(gs) is None and gs.football_role == "pro"


# ---- promotions, stocks, 100 days ------------------------------------------------
def test_military_promotions_raise_pay():
    from brady import jobs, military
    gs = new_game()
    jobs.apply(gs, "soldier")
    assert military.rank_title(gs) == "Private" and military.insignia(gs) is None
    base = jobs.pay_for(gs)
    military.add_service(gs, 14)
    assert military.rank_title(gs) == "Sergeant" and military.insignia(gs) == ("chevron", 3)
    assert jobs.pay_for(gs) == base + 2 * military.RANK_PAY
    gs.slot, gs.energy = 0, 100
    jobs.work(gs, 0.9)
    assert gs.service["soldier"] == 16
    military.add_service(gs, 200)
    assert military.rank_title(gs) == "General" and military.next_rank(gs) is None
    gs.degrees.append("Aviation")
    jobs.apply(gs, "pilot")
    assert military.rank_title(gs) == "Second Lieutenant"         # separate branch, separate ranks


def test_stock_market_moves_and_trading():
    from brady import stocks
    gs = new_game()
    start = dict(gs.prices)
    assert set(start) == set(stocks.STOCKS)
    gs.money = 10_000
    assert stocks.buy(gs, "SPRK", 10) is None and gs.portfolio["SPRK"] == 10
    for _ in range(20):
        gs.advance()
    assert gs.prices != start and len(gs.price_history["SPRK"]) > 10
    value = gs.portfolio_value()
    money = gs.money
    assert stocks.sell(gs, "SPRK") is None and "SPRK" not in gs.portfolio
    assert abs(gs.money - money - value) <= 1
    assert stocks.sell(gs, "SPRK") is not None
    assert stocks.buy(gs, "GENH", 10_000) is not None


def test_stockbroker_tip_and_team_stocks():
    from brady import jobs, stocks
    gs = new_game()
    gs.mood = gs.hygiene = 100
    assert jobs.apply(gs, "broker") is None
    gs.slot, gs.energy = 0, 100
    jobs.work(gs)
    assert gs.tip in stocks.STOCKS and "Insider tip" in gs.log[-2] + gs.log[-1]
    before = gs.prices["BALL"]
    stocks.team_result(gs, "BALL", True)
    assert gs.prices["BALL"] > before


def test_you_age_a_year_every_12_days():
    gs = new_game()
    assert gs.age == 21
    gs.day = 13
    assert gs.age == 22


# ---- transport, groceries, fishing, navy ----------------------------------------------
def test_car_financing_payments_and_repossession():
    from brady import bills, transport
    gs = GameState(rng=random.Random(1))
    gs.money = 100
    assert transport.buy_car(gs, "sedan")            # can't afford the down payment
    gs.money = 5000
    assert transport.buy_car(gs, "sedan") is None
    car = transport.CARS["sedan"]
    assert gs.car == "sedan" and gs.money == 5000 - car.down
    loan = next(b for b in gs.bills if b.key == "car_loan")
    assert loan.left == transport.LOAN_WEEKS and loan.base == car.weekly
    assert any(b.key == "insurance" for b in gs.bills)
    gs.money = 10 ** 6
    bills.pay(gs, "car_loan")
    assert loan.left == transport.LOAN_WEEKS - 1
    # skip payments long enough and it gets towed
    loan.due_day = gs.day - transport.REPO_AFTER
    bills.new_day(gs)
    assert gs.car == "" and not any(b.key in ("car_loan", "insurance") for b in gs.bills)


def test_insurance_lapse_blocks_driving_and_cash_purchase_has_no_loan():
    from brady import bills, transport
    gs = GameState(rng=random.Random(2))
    gs.money = 50000
    assert transport.buy_car(gs, "beater", cash=True) is None
    assert not any(b.key == "car_loan" for b in gs.bills)
    assert transport.drive(gs, "Home") is None and gs.car_trips == 1
    ins = next(b for b in gs.bills if b.key == "insurance")
    ins.due_day = gs.day - transport.LAPSE_AFTER
    assert transport.insurance_lapsed(gs) and transport.can_drive(gs)
    bills.pay(gs, "insurance")
    assert not transport.insurance_lapsed(gs)
    assert transport.sell_car(gs) is None and gs.car == ""


def test_bus_fare():
    from brady import transport
    gs = GameState(rng=random.Random(3))
    gs.money = 1
    assert transport.ride_bus(gs, 2)
    gs.money = 10
    assert transport.ride_bus(gs, 2) is None and gs.money == 10 - transport.BUS_FARE


def test_groceries_and_home_cooking():
    from brady import food
    gs = GameState(rng=random.Random(4))
    gs.money = 100
    assert food.cook_pantry(gs, "kit")               # nothing in the pantry yet
    assert food.buy(gs, "kit") is None and gs.pantry["kit"] == 3
    gs.fullness = 20
    assert food.cook_pantry(gs, "kit") is None
    assert gs.fullness > 50 and gs.pantry["kit"] == 2
    gs.utilities_off = True
    assert food.cook_pantry(gs, "kit")


def test_fishing_keep_cook_sell_and_spoil():
    from brady import food
    gs = GameState(rng=random.Random(5))
    gs.money = 100
    assert food.can_fish(gs)                         # no rod
    food.buy_rod(gs)
    assert food.can_fish(gs) is None
    food.keep(gs, "Salmon", 6.0)
    food.keep(gs, "Bass", 2.0)
    gs.fullness = 10
    assert food.cook_fish(gs, "Salmon") is None and gs.fullness > 40
    assert [f[0] for f in gs.fish] == ["Bass"]
    money = gs.money
    assert food.sell_fish(gs) is None and gs.money > money and not gs.fish
    food.keep(gs, "Trout", 2.0)
    gs.day += food.FISH_KEEPS_DAYS
    food.new_day(gs)
    assert not gs.fish                               # it went bad
    rng = random.Random(1)
    catches = [food.roll_catch(gs, rng) for _ in range(200)]
    assert any(c and c[0] == "Sunfish" for c in catches)


def test_navy_officers_need_a_degree():
    from brady import jobs, military
    gs = GameState(rng=random.Random(6))
    assert jobs.apply(gs, "sub_captain")
    assert jobs.apply(gs, "sailor") is None and military.in_navy(gs)
    assert military.rank_title(gs) == "Seaman Recruit"
    gs.degrees.append("Business")
    for job, kind in (("sub_captain", "submarine"), ("ship_captain", "naval"), ("navy_pilot", "carrier")):
        assert jobs.apply(gs, job) is None
        assert military.mission_kind(gs) == kind and military.rank_title(gs) == "Ensign"
        assert military.insignia(gs) == ("goldbar", 1)
    assert military.base_name(gs) == "Port Genitopia"


def test_navy_deployment_and_promotion():
    from brady import jobs, military
    gs = GameState(rng=random.Random(7))
    gs.degrees.append("Nursing")
    jobs.apply(gs, "ship_captain")
    assert military.start_deployment(gs) is None
    military.resolve_mission(gs, 0.95, 80)
    assert "Navy Cross" in gs.medals
    money = gs.money
    military.end_deployment(gs)
    assert gs.money == money + military.DEPLOY_PAY["ship_captain"]
    assert "Sea Service Ribbon" in gs.medals
    military.add_service(gs, 20)
    assert military.rank_index(gs) >= 2


# ---- pensions, relationship health, exterior upgrades, mission variety ---------------------
def test_pension_vests_and_pays_after_you_leave():
    from brady import jobs
    gs = GameState(rng=random.Random(8))
    gs.job = "office"
    for _ in range(jobs.PENSION_VEST - 1):
        gs.energy, gs.slot = 100, 0
        jobs.work(gs)
    assert jobs.pension_for(gs, "office") == 0
    assert jobs.retire(gs)                                  # not vested yet
    gs.energy, gs.slot = 100, 0
    jobs.work(gs)
    weekly = jobs.pension_for(gs, "office")
    assert weekly > 0 and jobs.pension_income(gs) == 0      # still working there
    jobs.apply(gs, "cook")
    assert jobs.pension_income(gs) == weekly
    money = gs.money
    gs.day = 8                                              # Monday: pension day
    jobs.pension_day(gs)
    assert gs.money == money + weekly and gs.pension_paid == weekly


def test_promotion_keeps_pension_tenure_and_awol_forfeits_it():
    from brady import jobs, military
    gs = GameState(rng=random.Random(9))
    jobs.apply(gs, "soldier")
    gs.tenure["army"] = 40
    assert jobs.employer("pilot") == "army" and jobs.pension_for(gs, "army") > 0
    gs.shifts, gs.deploy_orders_day, gs.day = 3, 1, 3
    military.new_day(gs)                                    # never reported: AWOL
    assert gs.job is None and jobs.pension_for(gs, "army") == 0


def _couple(seed=10, live=True):
    from brady import relationships as R
    gs = GameState(rng=random.Random(seed))
    p = partner()
    R._set_partner(gs, p)
    if live:
        R.move_in(gs, p)
    return gs, p


def test_relationship_health_wishes_and_date_night():
    from brady import relationships as R
    gs, p = _couple()
    assert 60 <= gs.rel_health <= 100
    gs.rel_health = 50
    gs.wish, gs.wish_day = "date", gs.day
    assert R.date_night(gs)                                 # it's morning
    gs.slot, gs.money = 2, 100
    assert R.date_night(gs) is None
    assert gs.rel_health >= 70 and gs.wish == ""
    assert R.date_night(gs)                                 # once a day


def test_neglect_quarrels_and_breakup():
    from brady import relationships as R
    gs, p = _couple(11)
    gs.rel_health = 30
    R._start_quarrel(gs, p)
    assert gs.quarrel
    assert R.make_up(gs, "apologize") is None and not gs.quarrel
    gs.relationship = "married"
    gs.money = 1000
    gs.rel_health = 3
    gs.last_quality = gs.day - 5
    gs.day += 1
    R.new_day(gs)
    assert not gs.relationship and gs.money < 1000          # divorce


def test_exterior_upgrades():
    from brady import bills, upgrades
    gs = GameState(rng=random.Random(12))
    gs.money = 10000
    util = next(b for b in gs.bills if b.key == "utilities")
    before, charm = util.amount(gs), gs.charm
    for k in ("paint", "fence", "solar", "pool"):
        assert upgrades.buy(gs, k) is None
    assert util.amount(gs) < before                         # solar halves it, exterior adds nothing
    assert gs.charm >= charm + 4
    assert upgrades.exterior_solids(gs)
    gs.energy = 80
    assert upgrades.swim(gs) is None and gs.fitness >= 1


def test_each_mission_in_a_deployment_is_different():
    from brady import military
    gs = GameState(rng=random.Random(13))
    for job, plan in military.MISSION_PLAN.items():
        gs.job = job
        kinds = [military.mission_kind(gs, i) for i in range(military.MISSIONS_PER_DEPLOYMENT)]
        assert len(set(kinds)) == 3 and kinds == plan
        assert all(military.mission_name(gs, i) for i in range(3))


# ---- deployments keep you rested, tattoos, the pube barber ---------------------------------
def test_deployment_does_not_drain_all_energy():
    from brady import jobs, military
    gs = GameState(rng=random.Random(14))
    jobs.apply(gs, "soldier")
    gs.energy = 60
    military.start_deployment(gs)
    for _ in range(3):                                     # 3 missions, a day in the field each
        military.resolve_mission(gs, 0.7, 80)
        gs.adjust(energy=-8, hygiene=-20, fullness=-4)
        gs.advance(4)
    assert gs.energy >= 40 and gs.fullness > 30 and not gs.game_over
    military.end_deployment(gs)
    assert not gs.on_deployment


def test_tattoos_charm_limit_and_removal():
    from brady import body, relationships
    gs = GameState(rng=random.Random(15))
    gs.money = 2000
    charm = gs.charm
    assert body.get_tattoo(gs, "Partner's name")           # no partner to name
    assert body.get_tattoo(gs, "Rose") is None
    assert gs.tattoos == ["Rose"] and gs.charm > charm and gs.piercing_heal
    relationships._set_partner(gs, partner())
    h = gs.rel_health
    assert body.get_tattoo(gs, "Partner's name") is None and gs.rel_health > h
    assert gs.tattoos[-1] == "Name:Sam"
    body.get_tattoo(gs, "Skull")
    body.get_tattoo(gs, "Star")
    assert body.get_tattoo(gs, "Heart")                    # out of skin
    assert body.remove_tattoo(gs) is None and len(gs.tattoos) == 3


def test_pube_barber_styles_grow_out():
    from brady import body
    gs = GameState(rng=random.Random(16))
    gs.money = 500
    charm = gs.charm
    assert body.style(gs, "heart") is None and gs.pube_style == "heart"
    assert body.dye(gs, "Pink") is None and body.bedazzle(gs) is None
    assert gs.charm > charm and body.look(gs)[1] == body.DYES["Pink"] and body.look(gs)[2]
    gs.day += body.STYLES["heart"][2]
    body.new_day(gs)
    assert gs.pube_style == "natural" and not gs.pube_gems
    gs.day += body.BUSH_AFTER
    body.new_day(gs)
    assert gs.pube_style == "bush"
    assert body.style(gs, "smooth") is None
    assert body.dye(gs, "Blue")                            # nothing left to dye


# ---- deployments count toward pensions, special forces ---------------------------------------
def test_deployments_count_toward_military_pension():
    from brady import jobs, military
    gs = GameState(rng=random.Random(17))
    jobs.apply(gs, "soldier")
    military.start_deployment(gs)
    military.end_deployment(gs)
    assert gs.tenure["army"] == military.DEPLOY_SERVICE and gs.branch_deployments["army"] == 1


def test_special_forces_need_deployments_medals_and_success():
    from brady import jobs, military
    gs = GameState(rng=random.Random(18))
    jobs.apply(gs, "soldier")
    err = jobs.apply(gs, "delta")
    assert err and "deployments" in err and "medals" in err
    gs.branch_deployments["army"] = 3
    gs.medals = ["Bronze Star"] * 6
    gs.career_scores = [0.5, 0.5]
    assert "success" in jobs.apply(gs, "delta")
    gs.career_scores = [0.9, 0.8]
    gs.service["soldier"] = 30
    assert jobs.apply(gs, "seal")                         # wrong branch: no Navy deployments
    assert jobs.apply(gs, "delta") is None and gs.job == "delta"
    assert "Delta Force Tab" in gs.medals and military.rank_index(gs) >= 3
    assert military.mission_kind(gs, 0) == "hvt" and military.uniform_for(gs) == "delta"
    assert jobs.employer("delta") == "army"               # same pension as the rest of the Army


def test_fisherman_job():
    from brady import jobs
    gs = GameState(rng=random.Random(19))
    assert jobs.apply(gs, "fisherman") is None
    gs.slot = 0
    money = gs.money
    assert jobs.work(gs, 0.9) is None and gs.money > money
    assert all(j.minigame for j in jobs.JOBS.values())    # every job has an activity


def test_repeat_medals_are_counted():
    from brady import military
    gs = GameState(rng=random.Random(20))
    gs.job = "sailor"
    for _ in range(3):
        military.award(gs, "Bronze Star")
    military.award(gs, "Navy Cross")
    assert gs.medals.count("Bronze Star") == 3
    assert "Bronze Star x3" in military.medal_summary(gs)
    assert "3rd" in gs.log[-2]
    single = military.MEDALS["Bronze Star"][1] + military.MEDALS["Navy Cross"][1]
    assert military.medal_charm(gs) == single + 2


def test_townsfolk_walk_the_sidewalks():
    from brady import townsfolk
    folk = townsfolk.make_townsfolk()
    assert len(folk) == townsfolk.COUNT
    for w in folk:
        a, b = townsfolk.position(w, 0), townsfolk.position(w, 20000)
        assert a != b
        x, y = b
        assert y in townsfolk.YS or x in townsfolk.XS
    gs = GameState(rng=random.Random(21))
    gs.slot = 3
    assert 0 < sum(townsfolk.out_now(w, gs) for w in folk) < len(folk)
    townsfolk.greet(gs, folk[0])
    assert folk[0].name in gs.log[-1]


# ---- traits, drinking, townsfolk hookups, police & fire, baseball tryouts -------------------
def test_traits_are_rolled_and_matter():
    from brady import baseball, traits
    for seed in range(20):
        t = traits.roll(random.Random(seed))
        assert set(t) == set(traits.TRAITS) and 30 <= sum(t.values()) <= 38
        assert all(1 <= v <= 10 for v in t.values())
    gs = GameState(rng=random.Random(22))
    assert gs.traits
    gs.traits["looks"] = 5
    c = gs.charm
    gs.traits["looks"] = 9
    assert gs.charm == c + 8
    gs.traits["eye"] = 9
    wide = baseball.window(gs)
    gs.traits["eye"] = 2
    assert baseball.window(gs) < wide


def test_drinking_hangover_and_blackout():
    from brady import actions, booze
    gs = GameState(rng=random.Random(23))
    gs.money = 500
    actions.drink(gs)
    assert booze.level_name(gs.drunk) == "Tipsy" and "Tipsy" in gs.symptoms()
    actions.drink(gs)
    assert gs.drunk >= 50
    d = gs.drunk
    actions.drink_water(gs)
    assert gs.drunk < d
    day = gs.day
    for _ in range(3):
        actions.shots(gs)
    assert gs.day == day + 1 and gs.slot == 0                # blacked out until morning
    gs.blackout = False
    gs.advance(4)
    assert not gs.hangover


def test_hook_up_with_a_townsperson():
    from brady import townsfolk
    gs = GameState(rng=random.Random(24))
    w = townsfolk.make_townsfolk()[0]
    gs.rng.random = lambda: 0.0
    assert townsfolk.flirt(gs, w) is True
    assert townsfolk.flirt(gs, w)                            # once a day
    townsfolk.go_home_with(gs, w, "home")
    assert gs.date.name == w.name and gs.date_place == "home" and gs.date.age >= 21


def test_police_and_fire_academy_duties_and_promotions():
    from brady import civic, jobs
    gs = GameState(rng=random.Random(25))
    assert jobs.apply(gs, "police")                          # academy first
    assert civic.duty_today(gs, "police") != civic.duty_today(
        type("G", (), {"day": gs.day + 1})(), "police")      # a different duty tomorrow
    civic.academy_done(gs, "police", 0.1)
    assert gs.academy.get("police", 0) == 0
    for _ in range(3):
        gs.academy_day = {}
        civic.academy_done(gs, "police", 0.9)
    assert civic.graduated(gs, "police") and jobs.apply(gs, "police") is None
    for _ in range(8):
        gs.energy, gs.slot = 100, 0
        jobs.work(gs, 0.9)
    assert civic.rank_index(gs) >= 2 and civic.uniform(gs) == "police"
    assert jobs.pay_for(gs) > jobs.JOBS["police"].pay
    gs.tenure["police"] = 40
    assert jobs.pension_for(gs, "police") == int(40 * jobs.PENSION_PER_SHIFT * jobs.MILITARY_PENSION)
    assert all(d in civic.DUTY_NAMES for dept in civic.DEPTS.values() for d in dept["duties"])


def test_baseball_tryout():
    from brady import baseball
    gs = GameState(rng=random.Random(26))
    gs.traits["athletic"] = 5
    ab = baseball.AtBat("tryout", pitches_left=baseball.TRYOUT_PITCHES)
    ab.hits = ["single"]
    baseball.finish(gs, ab)
    assert not gs.on_ballers and baseball.can_tryout(gs)
    gs.day += 1
    ab = baseball.AtBat("tryout", pitches_left=baseball.TRYOUT_PITCHES)
    ab.hits = ["homer", "double"]
    baseball.finish(gs, ab)
    assert gs.on_ballers


# ---- training traits, raising a kid ------------------------------------------------------------
def test_training_levels_up_traits():
    from brady import traits
    gs = new_game(30)
    gs.money, gs.traits["smarts"] = 1000, 4
    for _ in range(4):                                      # 4 tutor sessions = 16 xp, level 4 needs 14
        gs.energy = 100
        assert traits.do_session(gs, "tutor") is None
    assert gs.traits["smarts"] == 5 and "LEVEL UP" in " ".join(gs.log)
    gs.traits["power"] = 10
    traits.train(gs, "power", 50)
    assert gs.traits["power"] == 10                          # capped
    from brady import shops
    gs.traits["athletic"], gs.energy = 5, 100
    shops.gym_workout(gs)
    assert gs.trait_xp.get("athletic", 0) >= 1


def _parent(seed=31):
    from brady.model import Baby
    gs = new_game(seed)
    gs.baby = Baby(name="Pip", born_day=gs.day, last_checkup=gs.day)
    gs.formula, gs.diapers, gs.money = 5, 5, 1000
    return gs, gs.baby


def test_baby_needs_diapers_food_and_checkups():
    from brady import baby
    gs, b = _parent()
    gs.advance(3)
    assert b.diaper > 40 and b.fullness < 80
    assert baby.change(gs) is None and b.diaper == 0 and gs.diapers == 4
    assert baby.feed(gs) is None and b.fullness == 100 and gs.formula == 4
    gs.diapers = 0
    assert baby.change(gs)                                    # out of diapers
    b.sick = True
    b.in_crib = True
    assert baby.checkup(gs)                                  # bring them along
    b.in_crib = False
    day = gs.day
    assert baby.checkup(gs) is None and not b.sick and b.last_checkup == day


def test_dirty_diapers_get_family_services_involved():
    from brady import baby
    gs, b = _parent(32)
    for _ in range(2):
        b.diaper, b.diaper_ticks = 100, 5
        b.fullness = 100
        baby.tick(gs)
    assert gs.baby is None and any(x.key == "support" for x in gs.bills)


def test_baby_grows_up_potty_trains_and_goes_to_school():
    from brady import baby
    gs, b = _parent(33)
    gs.day = b.born_day + 12
    baby.new_day(gs)
    assert b.stage == 2 and any("BIRTHDAY" in line for line in gs.log[-4:])
    gs.baby_food = 2
    assert baby.feed(gs) is None and gs.baby_food == 1         # toddlers eat jars
    for _ in range(baby.POTTY_SESSIONS):
        baby.potty(gs)
    assert baby.potty_trained(b) and baby.change(gs)
    assert baby.party(gs) is None and baby.party(gs)           # one party per birthday
    gs.day = b.born_day + 36
    b.last_checkup = gs.day
    baby.new_day(gs)
    assert b.stage == 3
    gs.day = b.born_day + baby.SCHOOL_AGE
    b.last_checkup = gs.day
    baby.new_day(gs)
    while gs.weekday in ("Saturday", "Sunday"):
        gs.day += 1
    gs.slot = 0
    assert baby.in_school(gs) and baby.feed(gs)                 # they're at school


def test_babysitter_covers_the_crib():
    from brady import baby
    gs, b = _parent(34)
    b.in_crib = True
    assert baby.hire_sitter(gs) is None
    b.fullness, b.diaper = 10, 90
    baby.tick(gs)
    assert b.fullness >= 70 and b.diaper == 0


# ---- growing up, grown kids, The Bushes -------------------------------------------------------
def test_kid_becomes_a_teen_then_an_adult_who_moves_out():
    from brady import baby
    gs, b = _parent(40)
    gs.day = b.born_day + 156
    b.last_checkup = gs.day
    baby.new_day(gs)
    assert b.stage == 4
    gs.day = b.born_day + baby.ADULT_AGE
    baby.new_day(gs)
    assert gs.baby is None and len(gs.grown) == 1
    kid = gs.grown[0]
    assert kid.name == "Pip" and kid.kind in ("penis", "vagina") and kid.lot


def test_grown_kids_find_partners_and_have_kids():
    from brady import baby, family
    gs, b = _parent(41)
    gs.day = b.born_day + baby.ADULT_AGE
    baby.new_day(gs)
    kid = gs.grown[0]
    gs.rng.random = lambda: 0.0
    for _ in range(family.PARTNER_AFTER + family.GRANDKID_AFTER + 2):
        gs.day += 1
        family.new_day(gs)
    assert kid.partner and kid.grandkids
    assert family.chat(gs, kid) is None and family.chat(gs, kid)       # once a day
    assert family.babysit(gs, kid) is None


def test_buying_renting_selling_and_foreclosure_in_the_bushes():
    from brady import bills, bushes
    gs = new_game(42)
    lot = bushes.LOT_BY_KEY["willow"]
    assert bushes.buy(gs, "willow")                                  # can't afford the down payment
    gs.money = 50_000
    assert bushes.buy(gs, "willow") is None and gs.home_lot == "willow"
    assert gs.money == 50_000 - bushes.down_payment(lot) - bushes.CLOSING_COSTS
    assert not any(b.key == "rent" for b in gs.bills)
    m = next(b for b in gs.bills if b.key == "mortgage")
    assert m.left == bushes.MORTGAGE_WEEKS and m.base == bushes.mortgage_weekly(lot)
    assert bushes.rent(gs, "maple")                                  # own one already
    money = gs.money
    assert bushes.move_out(gs) is None and not gs.home_lot
    assert gs.money == money + bushes.sale_value_of(lot) - int((lot.price - bushes.down_payment(lot)))
    assert any(b.key == "rent" and b.base == bushes.DOWNTOWN_RENT for b in gs.bills)
    gs.money = 50_000
    bushes.buy(gs, "aspen")
    next(b for b in gs.bills if b.key == "mortgage").due_day = gs.day - 5
    bills.new_day(gs)
    assert not gs.home_lot and not any(b.key == "mortgage" for b in gs.bills)   # foreclosed
    gs.money = 50_000
    assert bushes.rent(gs, "oak") is None and gs.home_mode == "rent"


def test_raising_several_kids_at_once():
    from brady import baby
    from brady.model import Baby
    gs, b = _parent(43)
    gs.rng.random = lambda: 0.0
    actions.hook_up(gs, partner(), "inside")
    assert gs.conception is not None                          # a sibling is on the way
    gs.conception = None
    second = Baby(name="Dot", born_day=gs.day, last_checkup=gs.day)
    gs.baby = second
    assert gs.kids == [b, second] and gs.baby is second
    gs.rng.random = lambda: 0.99
    gs.advance(2)
    assert b.diaper > 0 and second.diaper > 0                 # both kids need care
    gs.baby = b
    baby.change(gs)
    assert b.diaper == 0 and second.diaper > 0                # care goes to the kid you picked
    gs.diapers = 0
    second.diaper, second.diaper_ticks, gs.family_warnings = 100, 5, 1
    baby.tick(gs)
    assert gs.kids == [b] and gs.baby is b                    # Family Services took only that one
    while len(gs.kids) < baby.MAX_KIDS:
        gs.baby = Baby(name=f"K{len(gs.kids)}", born_day=gs.day, last_checkup=gs.day)
    gs.rng.random = lambda: 0.0
    actions.hook_up(gs, partner(), "inside")
    assert gs.conception is None                              # a full house


def test_dui_consequences_and_swat_requirements():
    from brady import civic, jobs, transport
    gs = new_game(50)
    gs.money = 20000
    transport.buy_car(gs, "sedan", cash=True)
    ins = next(b for b in gs.bills if b.key == "insurance")
    base, day = ins.base, gs.day
    gs.drunk = 20
    assert transport.dui_chance(gs) == 0
    gs.drunk = 60
    assert transport.dui_chance(gs) > 0
    gs.job = "police"
    transport.dui_arrest(gs)
    assert gs.day == day + 1 and gs.job is None                # night in jail, fired from the force
    assert ins.base > base and gs.license_until > gs.day and gs.money < 20000
    assert jobs.apply(gs, "swat")
    gs.job = "police"
    assert civic.swat_missing(gs)
    gs.tenure["police"], gs.civic_rank["police"] = 40, 3
    gs.traits["athletic"] = gs.traits["power"] = 6
    assert not civic.swat_missing(gs) and civic.swat_can_try(gs) is None
    civic.swat_selection_result(gs, 0.4)
    assert gs.job == "police" and civic.swat_can_try(gs)        # failed: wait a few days
    gs.swat_try_day -= 5
    civic.swat_selection_result(gs, 0.9)
    assert gs.job == "swat" and jobs.employer("swat") == "police"
