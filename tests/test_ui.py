import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from brady import actions, events  # noqa: E402
from brady.ui import App  # noqa: E402
from brady.world import BUILDING_BY_KEY, ROOMS  # noqa: E402


def stand_on(app, key):
    spot = next(h for h in app.hotspots() if h.key == key)
    app.me.x, app.me.y = spot.zone.center


def new_app(seed=2):
    app = App(seed=seed)
    app.start_game()
    return app


def test_walk_into_home_and_shower():
    app = new_app()
    stand_on(app, "door:home")
    app.choose(0)
    assert app.room == "home"
    app.gs.hygiene = 10
    stand_on(app, "shower")
    app.choose(0)
    assert app.gs.hygiene > 90
    stand_on(app, "exit")
    app.choose(0)
    assert app.room == "town"
    app.frame([])


def test_walls_block_movement():
    app = new_app()
    b = BUILDING_BY_KEY["home"]
    app.me.x, app.me.y = b.rect.centerx - 80, b.rect.bottom + 15
    for _ in range(30):
        app.step(0, -1, 1 / 60)
    assert app.me.y > b.rect.bottom


def test_club_to_bedroom_flow():
    app = new_app(5)
    gs = app.gs
    gs.slot = 2
    gs.rng.random = lambda: 0.0
    stand_on(app, "door:club")
    app.choose(0)
    assert app.room == "club" and app.goers
    stand_on(app, "goer:0")
    app.choose(0)              # chat up -> match
    app.choose(0)              # go home with them
    assert app.room == "apartments" and gs.date
    stand_on(app, "bed")
    app.frame([])
    app.choose(1)              # no condom -> follow-up choice if pregnancy possible
    if app.popup:
        assert len(app.popup.options) == 2
        app.choose(0)
    assert gs.total_hookups == 1 and gs.date is None


def test_talk_to_npc_in_town():
    app = new_app()
    stand_on(app, "talk:granny")
    app.choose(0)                       # "Talk"
    assert app.popup and app.popup.text
    app.choose(0)                       # first reply
    assert app.popup is None and "Granny Muffin" in app.gs.log[-1]


def test_shopkeeper_chat_option():
    app = new_app()
    app.warp("pharmacy")
    stand_on(app, "pharmacy")
    popup = app.active_popup()
    assert popup.options[-1].label.startswith("Chat")


def test_delivery_opens_baby_setup_and_baby_follows():
    app = new_app()
    gs = app.gs
    actions.deliver(gs)
    app.frame([])
    assert app.scene == "baby_setup"
    app.draft.name = "Lulu"
    app.draft.accessory = "Bow"
    app.frame([])
    app.finish_baby()
    assert app.scene == "world" and gs.baby.name == "Lulu" and gs.baby.accessory == "Bow"
    app.me.x += 300
    for _ in range(60):
        app.follow_baby(1 / 60)
    assert abs(app.kid_walker(0).x - app.me.x) < 80
    stand_on(app, "door:club")
    gs.slot = 2
    assert app.active_popup().options[0].fn is None   # no babies in the club
    app.baby_menu()
    assert app.popup.title == "Family" and "Lulu" in app.popup.text
    app.frame([])


def test_event_hotspot():
    app = new_app()
    events.spawn(app.gs, "puppy", 1100, 700)
    stand_on(app, "event:0")
    mood = app.gs.mood
    app.choose(0)
    assert app.gs.mood > mood


def test_phone_and_render_everything():
    app = new_app(3)
    app.phone_open = True
    app.frame([])
    app.gs.rng.random = lambda: 0.0
    app.do_swipe(True)
    assert app.gs.matches
    app.phone_tab = "matches"
    app.frame([])
    app.phone_open = False
    app.gs.raining = True
    app.gs.slot = 3
    for key in events.CATALOGUE:
        events.spawn(app.gs, key, 1100, 700)
    app.frame([])
    for room in ROOMS:
        app.warp(room)
        app.frame([])


def test_hardware_upgrade_appears_at_home():
    app = new_app()
    gs = app.gs
    gs.money = 1000
    app.warp("hardware")
    stand_on(app, "hardware")
    app.choose(0)                                        # inside the house
    labels = [o.label for o in app.active_popup().options]
    app.choose(labels.index("Hot tub"))
    assert "hottub" in gs.upgrades
    app.warp("home")
    assert any(h.key == "hottub" for h in app.hotspots())
    assert not any(h.key == "gym" for h in app.hotspots())
    app.frame([])


def test_townsperson_date_at_your_place():
    app = new_app()
    gs = app.gs
    gs.slot = 2
    gs.affection["jaz"] = 80
    stand_on(app, "talk:jaz")
    app.choose(0)                                        # Talk
    labels = [o.label for o in app.popup.options]
    assert "Flirt" in labels and "Ask on a date" in labels and "Come over to my place?" in labels
    app.choose(labels.index("Come over to my place?"))
    assert gs.date.name == "Jaz" and gs.date_place == "home"
    assert not any(h.key == "talk:jaz" for h in app.hotspots())
    app.warp("home")
    app.frame([])
    stand_on(app, "sleep")
    assert app.active_popup().title.startswith("Get frisky with Jaz")
    app.choose(0)                                        # with a condom
    assert gs.total_hookups == 1 and gs.date is None


def test_stadium_and_batting_minigame():
    app = new_app()
    gs = app.gs
    gs.day, gs.slot = 3, 1
    app.warp("ballpark")
    app.frame([])
    stand_on(app, "plate")
    app.choose(0)                                        # not on the team yet: tryout
    assert app.scene == "batting" and app.ab.mode == "tryout"
    for _ in range(4):                                   # four homers in the tryout
        app.bat_phase, app.pitch_t = "pitch", 0.93
        app.ab.is_strike, app.ab.swung, app.swing_t0 = True, False, None
        app.swing()
    app.frame([])
    app.draw_timing_meter()
    app.end_batting()
    assert gs.on_ballers and gs.tryout_day == 3
    gs.slot = 2
    stand_on(app, "plate")
    app.choose(0)
    assert app.scene == "batting" and app.ab.mode == "game"
    app.frame([])
    app.bat_phase, app.pitch_t = "pitch", 0.93
    app.ab.is_strike = True
    app.swing()
    assert app.ab.hits == ["homer"]
    app.frame([])
    app.end_batting()
    assert app.scene == "world" and gs.played_today and gs.team_wins + gs.team_losses == 1
    stand_on(app, "cage")
    app.choose(0)
    assert app.scene == "batting" and app.ab.mode == "practice"
    app.end_batting()


def test_phone_bills_and_cycle_apps():
    app = new_app()
    gs = app.gs
    gs.character.kind = "vagina"
    app.phone_open = True
    for tab in ("bills", "cycle", "swipe", "matches"):
        app.phone_tab = tab
        app.frame([])
    app.phone_tab = "bills"
    pay = app.phone_buttons()[("pay", "rent")]
    money = gs.money
    app.click_phone(pay.rect.center)
    assert gs.money == money - 140
    gs.phone_off = True
    app.phone_tab = "swipe"
    app.frame([])
    assert "nope" not in app.phone_buttons()


def test_job_options_at_diner():
    app = new_app()
    app.warp("diner")
    stand_on(app, "eat")
    labels = [o.label for o in app.active_popup().options]
    assert any(l.startswith("Apply: Line cook") for l in labels)


def test_new_shops_render_and_sell():
    app = new_app()
    gs = app.gs
    gs.money = 5000
    for room, spot in (("jeweler", "jeweler"), ("florist", "florist"), ("petshop", "petshop"),
                       ("boutique", "boutique"), ("chapel", "chapel"), ("gym", "workout")):
        app.warp(room)
        app.frame([])
        stand_on(app, spot)
        assert app.active_popup().options
    app.warp("petshop")
    stand_on(app, "petshop")
    app.choose(0)                                 # adopt testicles
    assert app.scene == "pet_name"
    app.name_entry["name"] = "Nutty"
    app.frame([])
    app.finish_pet_name()
    assert gs.pets[0].name == "Nutty" and app.scene == "world"
    app.warp("town", (1000, 700))
    app.frame([])
    app.baby_menu()
    assert app.popup.title == "Family"


def test_clinic_offers_pregnancy_options():
    from brady.model import Conception
    app = new_app()
    gs = app.gs
    gs.character.kind = "vagina"
    gs.money = 1000
    gs.conception = Conception(gs.day - 4, "Andre", revealed=True)
    app.warp("clinic")
    stand_on(app, "clinic")
    labels = [o.label for o in app.active_popup().options]
    app.choose(labels.index("Talk about ending the pregnancy"))
    assert app.popup.title == "Your options" and "Dr. Ova" in app.popup.text
    app.choose(0)
    assert gs.conception is None


def test_boyfriend_option_in_conversation():
    app = new_app()
    gs = app.gs
    gs.affection["coach"] = 75
    app.warp("ballpark")
    stand_on(app, "talk:coach")
    app.choose(0)
    labels = [o.label for o in app.popup.options]
    assert "Be my boyfriend?" in labels
    app.choose(labels.index("Be my boyfriend?"))
    assert gs.relationship == "dating" and gs.partner_key == "coach"


def test_afterglow_offers_to_make_it_official():
    app = new_app(5)
    gs = app.gs
    gs.slot = 2
    gs.rng.random = lambda: 0.0
    stand_on(app, "door:club")
    app.choose(0)
    stand_on(app, "goer:0")
    app.choose(0)              # chat up -> match
    app.choose(0)              # go home with them
    stand_on(app, "bed")
    app.choose(0)              # with a condom
    assert app.popup and app.popup.title == "Afterglow"
    assert app.popup.options[0].label.startswith("Ask ")
    app.choose(0)
    assert gs.relationship == "dating" and gs.partner_obj is not None
    app.phone_open, app.phone_tab = True, "matches"
    app.frame([])


def test_watch_live_game_from_bleachers():
    app = new_app()
    gs = app.gs
    gs.day, gs.slot = 3, 2
    app.warp("ballpark")
    stand_on(app, "bleachers")
    app.choose(0)
    assert app.scene == "watch"
    for _ in range(3):
        app.update_watch()
        app.frame([])
    app.play_t0 -= 10_000
    app.update_watch()
    app.frame([])
    app.end_watch()
    assert app.scene == "world" and gs.played_today


def test_casino_games_render_and_play():
    app = new_app()
    gs = app.gs
    gs.money, gs.slot = 1000, 2
    stand_on(app, "door:casino")
    app.choose(0)
    assert app.room == "casino"
    app.frame([])
    for spot, scene in (("slots", "slots"), ("blackjack", "blackjack"), ("roulette", "roulette")):
        stand_on(app, spot)
        app.choose(0)
        assert app.scene == scene
        app.frame([])
    app.start_casino("slots")
    app.spin()
    app.frame([])
    app.start_casino("blackjack")
    app.bj_do("deal")
    app.frame([])
    app.start_casino("roulette")
    app.r_spin()
    app.frame([])
    app.leave_casino_game()
    assert app.scene == "world" and gs.slot == 3
    stand_on(app, "sportsbook")
    app.choose(0)
    app.choose(1)
    assert gs.bets and gs.bets[0].amount == 25


def test_threesome_invite_flow():
    app = new_app(5)
    gs = app.gs
    gs.slot = 2
    gs.rng.random = lambda: 0.0
    a = actions.new_profile(gs)
    b = actions.new_profile(gs)
    b.name = a.name + "ie"                  # make sure they're two different people
    gs.matches += [a, b]
    gs.date, gs.date_place = a, "apartments"
    gs.condoms = 4
    app.warp("apartments")
    stand_on(app, "bed")
    labels = [o.label for o in app.active_popup().options]
    app.choose(labels.index("Invite a third person"))
    app.choose(0)                     # invite b
    assert app.popup.title.startswith("You,")
    app.choose(0)                     # condoms for everyone
    assert gs.condoms == 2 and gs.date is None


def test_cook_shift_kitchen_minigame():
    from brady import jobs
    app = new_app()
    gs = app.gs
    jobs.apply(gs, "cook")
    app.warp("diner")
    stand_on(app, "eat")
    labels = [o.label for o in app.active_popup().options]
    app.choose([i for i, l in enumerate(labels) if l.startswith("Work a shift")][0])
    assert app.scene == "kitchen"
    app.next_order = 0
    app.update_kitchen()
    order = app.orders[0]
    for item in order["items"]:
        app.kitchen_add(__import__("brady.ui_work", fromlist=["MENU"]).MENU.index(item))
    app.kitchen_serve(0)
    assert app.served == 1 and app.tips > 0
    app.frame([])
    money = gs.money
    app.shift_t0 -= 100_000
    app.update_kitchen()
    assert app.scene == "world" and gs.money > money and gs.shifts == 1


def test_range_and_flight_practice_and_pilot_shift():
    from brady import jobs
    app = new_app()
    gs = app.gs
    app.warp("base")
    app.frame([])
    stand_on(app, "range")
    app.choose(0)
    assert app.scene == "range" and app.shift_practice
    app.next_target = 0
    app.update_range()
    t = app.targets[0]
    app.shoot((t["x"], t["y"]))
    assert app.hits == 1 and app.score_pts == 10
    app.frame([])
    app.shift_t0 -= 100_000
    app.update_range()
    assert app.scene == "world"
    gs.degrees.append("Aviation")
    jobs.apply(gs, "pilot")
    gs.slot, gs.energy = 0, 100
    stand_on(app, "jet")
    app.choose(0)
    assert app.scene == "flight" and not app.shift_practice
    for _ in range(40):
        app.update_flight()
    app.frame([])
    money = gs.money
    app.shift_t0 -= 100_000
    app.update_flight()
    assert app.scene == "world" and gs.money > money


def test_university_class_with_pop_quiz():
    app = new_app()
    gs = app.gs
    gs.money = 1000
    app.warp("university")
    app.frame([])
    stand_on(app, "class")
    app.choose(0)                                         # enroll in Business
    assert gs.major == "Business"
    stand_on(app, "class")
    app.choose(0)                                         # attend -> quiz
    assert app.popup.title == "Pop quiz!"
    app.choose(0)
    assert gs.credits >= 1


def test_partner_at_home_and_texts_app():
    from brady import npcs, relationships as rel
    app = new_app()
    gs = app.gs
    gs.affection["jaz"] = 90
    rel.ask_out(gs, npcs.NPC_BY_KEY["jaz"])
    rel.move_in(gs, npcs.NPC_BY_KEY["jaz"])
    gs.slot = 2
    app.warp("home")
    app.frame([])
    stand_on(app, "partner")
    labels = [o.label for o in app.active_popup().options]
    assert "Kiss" in labels and "Go to bed together" in labels
    app.choose(labels.index("Go to bed together"))
    stand_on(app, "sleep")
    assert app.active_popup().title.startswith("Get frisky with Jaz")
    app.phone_open, app.phone_tab = True, "texts"
    app.frame([])
    send = app.phone_buttons()[("send", "miss")]
    app.click_phone(send.rect.center)
    assert gs.texts and gs.texts[-1][0] == "them"
    app.frame([])


def test_deployment_flow_combat_and_dogfight():
    from brady import jobs
    app = new_app()
    gs = app.gs
    jobs.apply(gs, "soldier")
    gs.deploy_orders_day = gs.day
    app.warp("base")
    stand_on(app, "recruit")
    assert app.active_popup().options[0].label == "REPORT FOR DEPLOYMENT"
    app.choose(0)
    assert app.scene == "deploy"
    app.frame([])
    app.deploy_continue()                          # begin mission 1
    assert app.scene == "combat"
    app.m["next_enemy"] = 0
    app.update_combat()
    e = app.m["enemies"][0]
    for _ in range(2):
        app.m["last_shot"] = 0
        app.fire((e["x"], e["y"] - 30))
        for _ in range(60):
            app.update_combat()
    app.frame([])
    app.m["t0"] -= 100_000
    app.update_combat()
    assert app.scene == "deploy" and app.dep["phase"] == "debrief"
    app.frame([])
    gs.degrees.append("Aviation")
    jobs.apply(gs, "pilot")
    app.start_mission("dogfight")
    for _ in range(80):
        app.update_dogfight()
    app.frame([])


def test_uniform_drawn_and_death_screen():
    from brady import jobs
    app = new_app()
    gs = app.gs
    jobs.apply(gs, "soldier")
    gs.medals += ["Bronze Star", "Purple Heart"]
    assert app.uniform() == "soldier"
    app.frame([])
    gs.die("killed in action")
    app.after_action()
    app.frame([])
    assert app.scene == "over"


def test_football_watch_and_kick_scenes():
    from brady import football
    app = new_app()
    gs = app.gs
    gs.day, gs.slot, gs.money = 7, 1, 100        # Sunday afternoon: the pros
    app.warp("bowl")
    app.frame([])
    stand_on(app, "fb_stands")
    app.choose(0)
    assert app.scene == "fbwatch"
    for _ in range(3):
        app.update_fbwatch()
        app.frame([])
    app.end_fbwatch()
    assert sum(gs.football_record["pro"]) == 1
    stand_on(app, "fb_field")
    labels = [o.label for o in app.active_popup().options]
    app.choose(labels.index("Practice field goals"))
    assert app.scene == "kick"
    app.kick["aim"] = 0.0
    app.kick["phase"] = "aim"
    app.kick_press()
    app.kick["power"] = 1.0
    app.kick_press()
    assert app.kick["made"] == 1
    app.frame([])
    app.end_kick()
    assert app.scene == "world"


def test_drink_water_spots():
    app = new_app()
    gs = app.gs
    gs.hydration = 10
    stand_on(app, "fountain")
    app.choose(0)
    assert gs.hydration > 40
    app.warp("home")
    gs.hydration = 10
    stand_on(app, "sink")
    app.choose(0)
    assert gs.hydration > 50


def test_exchange_and_stocks_app():
    app = new_app()
    gs = app.gs
    gs.money = 1000
    app.warp("exchange")
    app.frame([])
    stand_on(app, "trade")
    app.choose(0)
    assert app.phone_open and app.phone_tab == "stocks"
    app.frame([])
    pick = app.phone_buttons()[("pick", "WRAP")]
    app.click_phone(pick.rect.center)
    buy = app.phone_buttons()[("buy", "WRAP", 10)]
    app.click_phone(buy.rect.center)
    assert gs.portfolio.get("WRAP") == 10
    sell = app.phone_buttons()[("sell", "WRAP", None)]
    app.click_phone(sell.rect.center)
    assert "WRAP" not in gs.portfolio
    app.frame([])


def test_daytime_hookup_by_text():
    app = new_app()
    gs = app.gs
    assert gs.slot == 0
    p = actions.new_profile(gs)
    gs.matches.append(p)
    app.phone_open, app.phone_tab = True, "matches"
    btn = app.phone_buttons()[("text", 0)]
    app.click_phone(btn.rect.center)
    assert gs.date is p
    stand_on(app, "door:apartments")
    assert app.active_popup().options[0].fn is not None


def test_bus_ride_and_driving():
    app = new_app()
    gs = app.gs
    gs.money = 60000
    stand_on(app, "bus:0")
    app.choose(6)                    # -> Waterfront & Pier
    assert app.scene == "ride"
    app.frame([])
    app.finish_ride()
    assert app.room == "town" and app.me.y > 3400
    stand_on(app, "door:dealer")
    app.choose(0)
    stand_on(app, "showcar:pickup")
    app.choose(0)
    assert gs.car == "pickup"
    stand_on(app, "exit")
    app.choose(0)
    from brady import transport
    app.warp("town", transport.HOME_PARKING)
    app.toggle_car()                     # get in
    assert app.drive and app.drive["vehicle"] == "pickup"
    start = (app.me.x, app.me.y)
    app.drive["angle"], app.drive["speed"] = 0.0, 300.0
    for _ in range(20):
        app.update_drive(1 / 60)
    assert app.me.x > start[0]           # rolling east along the street
    app.frame([])
    app.toggle_car()                     # park
    assert not app.drive and gs.car_pos and abs(gs.car_pos[0] - app.me.x) < 120


def test_fishing_minigame_and_cooking_the_catch():
    app = new_app(3)
    gs = app.gs
    gs.money = 200
    app.warp("town", (1700, 3600))
    stand_on(app, "bait")
    app.choose(0)
    assert gs.has_rod
    stand_on(app, "pier")
    app.choose(0)
    assert app.scene == "fishing"
    fi = app.fishing
    fi["until"] = 0
    app.frame([])
    assert fi["state"] == "bite"
    gs.rng.seed(1)
    fi["rng"].random = lambda: 0.5
    app.fishing_press()
    assert fi["state"] == "reel"
    fi["progress"] = 0.999
    fi["zone"] = fi["fy"]
    app.frame([])
    assert gs.fish and fi["caught"] == 1
    app.end_fishing()
    assert app.scene == "world"
    app.warp("home")
    stand_on(app, "snack")
    labels = [o.label for o in app.active_popup().options]
    assert any(label.startswith("Cook your") for label in labels)
    app.choose(len(labels) - 1)
    assert not gs.fish


def test_navy_station_and_missions_render():
    app = new_app()
    gs = app.gs
    gs.degrees.append("Business")
    app.warp("navy")
    stand_on(app, "navy_recruit")
    app.choose(2)                    # apply: submarine captain
    assert gs.job == "sub_captain"
    app.frame([])
    for kind in ("submarine", "naval", "carrier"):
        app.start_mission(kind, practice=True)
        for _ in range(5):
            app.frame([])
        app.m["t0"] -= 120000
        app.frame([])
        assert app.scene == "world"
    stand_on(app, "navy_recruit")
    app.choose(0)                    # volunteer for deployment
    assert app.scene == "deploy"
    app.frame([])
    app.deploy_continue()
    assert app.scene == "submarine"
    app.frame([])


def test_every_mission_activity_runs():
    from brady import military
    app = new_app()
    kinds = {k for plan in military.MISSION_PLAN.values() for k in plan}
    for kind in sorted(kinds):
        app.gs.energy = app.gs.health = 100
        app.scene = "world"
        app.start_mission(kind, practice=True)
        assert app.scene == kind
        for _ in range(20):
            app.frame([])
        app.m["t0"] -= 120000
        app.frame([])
        assert app.scene == "world", kind


def test_exterior_and_partner_menus():
    from brady import relationships, upgrades
    from brady.model import Partner
    app = new_app()
    gs = app.gs
    gs.money = 10000
    app.warp("hardware")
    stand_on(app, "hardware")
    app.choose(1)                                        # outside the house
    app.choose(list(upgrades.EXTERIOR).index("pool"))
    assert "pool" in gs.upgrades
    app.warp("town", (330, 300))
    stand_on(app, "pool")
    app.choose(0)
    app.frame([])
    p = Partner("Sam", 30, "vagina", "Sweet", "bio", 0.9, 0.0)
    relationships._set_partner(gs, p)
    relationships.move_in(gs, p)
    app.warp("home")
    stand_on(app, "partner")
    labels = [o.label for o in app.active_popup().options]
    assert "Talk about your day" in labels
    app.choose(labels.index("Talk about your day"))
    assert gs.talk_day == gs.day
    app.phone_open, app.phone_tab = True, "texts"
    app.frame([])


def test_tattoo_chair_and_barber_shop():
    app = new_app()
    gs = app.gs
    gs.money = 1000
    app.warp("studio")
    stand_on(app, "tattoo")
    app.choose(0)                    # get a tattoo -> design list
    app.choose(0)                    # heart
    assert gs.tattoos == ["Heart"]
    app.frame([])
    app.popup = None                 # walking away closes the menu
    stand_on(app, "exit")
    app.choose(0)
    stand_on(app, "door:barber")
    app.choose(0)
    assert app.room == "barber"
    stand_on(app, "barber")
    app.choose(0)                    # styles
    labels = [o.label for o in app.popup.options]
    app.choose(labels.index("Heart shape"))
    assert gs.pube_style == "heart"
    app.warp("town", (2440, 1820))
    app.frame([])


def test_every_job_shift_is_a_mini_game():
    from brady import jobs
    for key, job in jobs.JOBS.items():
        app = new_app()
        gs = app.gs
        gs.job, gs.slot, gs.energy = key, job.slots[0], 100
        app.begin_shift()
        if app.patrol:                                   # police & fire: calls out in town
            for _ in range(5):
                app.frame([])
            if app.patrol["dept"] == "police":
                app.patrol["points"] = 10
                app.finish_police_patrol()
            else:
                for _ in range(4):
                    app.resolve_call(True, "handled")
            assert app.scene == "world" and gs.shifts == 1 and not app.drive, key
            continue
        assert app.scene != "world", key
        for _ in range(5):
            app.frame([])
        scene = app.scene
        if scene.startswith("job_") or scene in ("kitchen", "range", "flight"):
            app.shift_t0 -= 100000
        elif scene == "fishing":
            app.fishing["t0"] -= 100000
            app.frame([])
            app.fishing["until"] = 0
        else:
            app.m["t0"] -= 100000
        for _ in range(3):
            app.frame([])
        assert app.scene == "world", key
        assert gs.shifts == 1, key


def test_job_game_inputs():
    app = new_app()
    gs = app.gs
    gs.slot, gs.energy = 0, 100
    gs.job = "office"
    app.begin_shift()
    import pygame
    tray = app.jg["doc"]["tray"]
    app.jg_key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_1 + tray))
    assert app.jg["score"] == 1
    gs.job = "dealer"
    app.scene = "world"
    app.start_shift("count")
    i = app.jg["opts"].index(app.jg["total"])
    app.jg_key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_1 + i))
    assert app.jg["score"] == 1


def test_town_has_walkers_and_stadium_crowds_render():
    app = new_app()
    assert len(app.folk()) > 10
    spot = app.folk_spots()[0]
    app.me.x, app.me.y = spot.zone.center
    app.popup = app.folk_popup(int(spot.key[5:]))
    app.choose(0)
    app.frame([])
    app.batting_bg("game")
    app.warp("ballpark")
    app.frame([])
    gs = app.gs
    gs.job, gs.medals = "soldier", ["Bronze Star", "Bronze Star"]
    app.warp("town", (400, 760))
    app.frame([])


def test_drunk_vision_civic_desks_and_flirting():
    app = new_app()
    gs = app.gs
    gs.drunk = 80
    app.frame([])                                        # drunk post-processing runs
    gs.drunk = 0
    for room, desk, mat in (("police", "pd_desk", "pd_academy"), ("fire", "fd_desk", "fd_academy")):
        app.warp(room)
        stand_on(app, desk)
        assert app.active_popup().text.startswith("Today's duty")
        stand_on(app, mat)
        app.choose(0)
        assert app.scene.startswith("job_")
        app.jg["score"] = 99
        app.shift_t0 -= 100000
        app.frame([])
        assert app.scene == "world" and gs.academy[room] == 1
    app.warp("town", (900, 780))
    spot = app.folk_spots()[0]
    app.me.x, app.me.y = spot.zone.center
    gs.rng.random = lambda: 0.0
    app.popup = app.folk_popup(int(spot.key[5:]))
    app.choose(1)                                        # flirt -> success
    assert app.popup.title.endswith("wants you")
    app.choose(0)
    assert gs.date and gs.date_place == "home"


def test_the_bushes_buy_a_house_and_visit_a_grown_kid():
    from brady import baby
    from brady.model import Baby
    app = new_app()
    gs = app.gs
    gs.money = 100_000
    stand_on(app, "door:bushes")
    app.choose(0)
    assert app.room == "bushes"
    stand_on(app, "lot:maple")
    app.choose(0)                                        # buy
    assert gs.home_lot == "maple"
    app.choose(0)                                        # go inside
    assert app.room == "home"
    stand_on(app, "exit")
    app.choose(0)
    assert app.room == "bushes"
    gs.baby = Baby(name="Pip", born_day=gs.day - baby.ADULT_AGE, last_checkup=gs.day)
    baby.new_day(gs)
    kid = gs.grown[0]
    stand_on(app, f"lot:{kid.lot}")
    app.choose(0)
    assert app.room == "kidhome"
    app.frame([])
    stand_on(app, "kid:chat")
    app.choose(0)
    assert kid.last_visit == gs.day
    stand_on(app, "exit")
    app.choose(0)
    stand_on(app, "exit")
    app.choose(0)
    assert app.room == "town"
    stand_on(app, "door:home")
    assert app.active_popup().title == "Your old place"


def test_several_kids_follow_you_and_the_family_menu_lets_you_pick():
    from brady.model import Baby
    app = new_app()
    gs = app.gs
    gs.formula, gs.diapers = 4, 4
    for name in ("Ana", "Ben"):
        gs.baby = Baby(name=name, born_day=gs.day, last_checkup=gs.day)
    app.me.x += 300
    for _ in range(90):
        app.follow_baby(1 / 60)
    assert all(abs(app.kid_walker(i).x - app.me.x) < 140 for i in range(2))
    app.frame([])
    app.baby_menu()
    assert app.popup.title == "Family" and [o.label for o in app.popup.options] == ["Look after Ana", "Look after Ben"]
    app.choose(1)
    assert app.popup.title == "Ben" and gs.baby.name == "Ben"
    app.choose(0)                                    # feed Ben
    assert gs.kids[1].fullness == 100 and gs.formula == 3
    app.warp("home")
    stand_on(app, "crib")
    labels = [o.label for o in app.active_popup().options]
    assert "Put Ana in the crib" in labels and "Put Ben in the crib" in labels
    app.choose(0)
    assert gs.kids[0].in_crib and not gs.kids[1].in_crib
    app.frame([])


def test_police_patrol_calls_and_swat_selection():
    from brady import civic, traffic
    app = new_app()
    gs = app.gs
    gs.academy["police"], gs.job, gs.slot, gs.energy = 3, "police", 0, 100
    app.begin_shift()
    assert app.drive["vehicle"] == "cruiser" and app.patrol["dept"] == "police"
    # a speeder: tail them and they pull over
    car = traffic.spawn(gs.rng, "speeder")
    car.drunk = False
    app.traffic_cars().append(car)
    app.me.x, app.me.y = car.pos
    car.stopped = True
    app.traffic_stop(car)
    assert app.popup.title.startswith("Traffic stop")
    app.choose(0)                                        # write a ticket
    assert app.patrol["points"] == 1 and app.patrol["tickets"] == 1
    # a stolen-car pursuit
    thief = traffic.spawn(gs.rng, "stolen")
    app.traffic.append(thief)
    import pygame
    app.patrol["call"] = {"name": "Stolen car", "place": "the streets", "pos": thief.pos, "car": thief,
                          "deadline": pygame.time.get_ticks() + 60000, "spray": False}
    for _ in range(200):
        app.me.x, app.me.y = thief.pos
        app.update_police_patrol(1 / 60)
        if not app.patrol["call"]:
            break
    assert app.patrol["pursuits"] == 1 and app.patrol["points"] == 4
    app.frame([])
    app.patrol["t0"] -= 10 ** 6                          # end of the shift
    app.update_police_patrol(1 / 60)
    assert not app.patrol and gs.shifts == 1
    gs.tenure["police"], gs.civic_rank["police"] = 50, 3
    gs.traits["athletic"] = gs.traits["power"] = 7
    app.warp("police")
    stand_on(app, "pd_desk")
    assert app.active_popup().options[0].label == "Try out for SWAT"
    app.choose(0)
    assert app.scene == "cqb" and app.m["selection"] == "swat"
    app.m["kills"] = 99
    app.m["t0"] -= 100000
    app.frame([])
    assert gs.job == "swat" and civic.rank_index(gs) == 3


def test_leaving_the_bushes():
    app = new_app()
    gs = app.gs
    gs.money = 100
    app.warp("bushes")
    exits = [h for h in app.hotspots() if h.key == "exit"]
    assert len(exits) == 2
    app.me.x, app.me.y = exits[1].zone.center              # the east end works too
    app.choose(0)
    assert app.room == "town"
    stand_on(app, "bus:0")
    labels = [o.label for o in app.active_popup().options]
    app.choose(labels.index("Ride to The Bushes"))
    app.finish_ride()
    assert app.room == "bushes"
    stand_on(app, "bushes_bus")
    app.choose(0)
    app.finish_ride()
    assert app.room == "town"


def test_drunk_driving_gets_you_arrested():
    from brady import transport
    app = new_app()
    gs = app.gs
    gs.money = 20000
    transport.buy_car(gs, "sedan", cash=True)
    gs.drunk = 80
    gs.rng.random = lambda: 0.0
    app.warp("town", transport.HOME_PARKING)
    app.toggle_car()
    assert app.drive["dui_at"]
    app.drive["dui_at"] = 1
    app.update_drive(1 / 60)
    assert not app.drive and app.room == "police" and gs.dui_count == 1
    assert transport.can_drive(gs) and "suspended" in transport.can_drive(gs)


def test_driving_is_forgiving_and_rain_is_cheap(monkeypatch):
    import math
    import pygame
    from brady import scenery
    app = new_app()
    keys = {pygame.K_w}

    class K:
        def __getitem__(self, k):
            return k in keys
    monkeypatch.setattr(pygame.key, "get_pressed", lambda: K())
    app.me.x, app.me.y = 1000, 1724
    app.drive = {"vehicle": "sedan", "angle": 0.0, "speed": 0.0, "patrol": None, "bump_until": 0, "dui_at": None}
    for _ in range(120):
        app.update_drive(1 / 60)
    assert app.drive["speed"] <= 400
    keys.add(pygame.K_d)
    for _ in range(40):
        app.update_drive(1 / 60)
    keys.discard(pygame.K_d)
    for _ in range(90):
        app.update_drive(1 / 60)
    deg = math.degrees(app.drive["angle"]) % 90
    assert min(deg, 90 - deg) < 6          # lane assist finished the turn onto the street grid
    app.gs.raining = True
    app.frame([])
    scenery.rain(app.screen, 12345)
