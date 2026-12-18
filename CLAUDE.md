# Brady (Genitopia) — project notes for Claude

Adults-only cartoon life sim in pygame-ce, set in the town of **Genitopia**. The player is a penis or vagina mascot
who lives an open-ended life (no day limit since request 18; 1 day = 1 month, you age a year every 12 days):
food, water, sleep, bills, work, date, raise kids, gamble, fight in wars, etc.
Owner plays on a Mac via the browser link; keep everything playable there.

## Ground rules agreed with the owner (keep honouring these)
- All characters are adults. Sexual content is **non-explicit**: hookups/threesomes fade to black.
- Pregnancy choices are framed as contraception (condom / pull out / finish inside), never explicit "where to finish".
- The baby is a normal cartoon baby (never a genital shape). Pets (testicles, ovaries, sperm) are fine.
- Violence is cartoonish: enemies vanish in a "POOF!". Abortion care is handled factually and supportively.
- No outlines in art; soft shading; keep new assets consistent with `art.py` / `scenery.py` style.

## How the owner plays / ships
- Web: https://kdn4zjbr88-stack.github.io/Brady-Lane/ (GitHub Pages serves `docs/index.html`).
- Also send them `Play Brady.html` (single file, opens in a browser) via SendUserFile after each update.
- Rebuild both with: `pip install pygbag && python tools/make_single_html.py` (bundles only `main.py` + `brady/`,
  embeds the archive, forces a 16:9 fullscreen canvas, writes `Play Brady.html` and `docs/index.html`).
- Verify in headless Chromium by loading the HTML from `file://`, waiting ~25s, clicking, screenshotting.
- Desktop: `python main.py` (F11 fullscreen). Mac launcher `Play Brady.command` (Gatekeeper blocks it; prefer HTML).
- Repo: github.com/kdn4zjbr88-stack/Brady-Lane, branch `main`. Commit + push after each feature batch.
- Tests: `python -m pytest -q` (logic tests + headless UI tests with SDL_VIDEODRIVER=dummy). Keep them green.

## Code map (`brady/`)
- `model.py` GameState: stats (health, hydration, hygiene, energy, fullness, mood), time (4 slots/day), death causes,
  pregnancy/baby, relationships, military ranks, stocks, body fat/muscle, etc. `advance()` drives everything.
- `actions.py` most player actions (eat, shower, sleep, hook_up, threesome, clinic, abortion, piercings, drinks...).
- `jobs.py` jobs (incl. mini-game jobs: cook→kitchen, soldier→range, pilot→flight), pay, raises, degrees,
  pensions (tenure per employer; army/navy count as one employer; vest at 30 shifts; paid Mondays after you
  leave/retire; AWOL forfeits).
- `military.py` deployments, missions (MISSION_PLAN: each of a deployment's 3 missions is a different activity),
  medals, KIA/wounded, ranks & promotions, insignia. Deployments add DEPLOY_SERVICE shifts to the pension tenure.
  Special forces: Delta Force (army, job "delta") and Navy SEALs (job "seal") need 3 deployments in that branch,
  6 medals and a 70% career mission success (gs.career_scores); ranks carry over via RANK_KEY.
- `relationships.py` going steady (residents or Spark/club partners), gifts, move-in, proposals, weddings, cheating,
  relationship health (gs.rel_health): daily wishes, quarrels/make-up, date nights, talk/chores/cook together,
  anniversaries, neglect, breakup/divorce at 0. Phone "Love" tab (key "texts") + home partner menu.
- `npcs.py` residents, daily/topical dialogue, gossip, romance (flirt/date/invite), decliners (Granny, Dr. Ova, Boss,
  Reverend, Professor). `texting.py` partner texts. `university.py` majors/quizzes/degrees.
- `body.py` tattoos (Ink & Steel tattoo chair, max 4, partner's-name tattoo, laser removal; drawn by art `_tattoo`)
  and pube styling at Short & Curlies barber (styles grow out, bush after 14 days, dye, rhinestones; art `_pubes`).
  During deployments `gs.on_deployment` slows stat decay (meals/rest provided).
- `baby.py` raising your kid: stages newborn/baby/toddler/kid by age (1 day = 1 month), feeding (formula, baby
  food jars, meals), diapers (buy at pharmacy/grocery; potty training ends them), happiness, health, sickness,
  pediatric checkups at the clinic every few days, milestones, birthdays/parties, babysitter, school at age 5,
  Family Services on neglect (hunger, dirty diapers, missed doctors). Partner only helps overnight. Art `_paint_kid`.
- Kids: teen stage at 13 (156 days). At 18 (baby.ADULT_AGE=216 days) `family.come_of_age` turns them into an adult
  penis or vagina (GrownKid in gs.grown), they move into a free lot in The Bushes; they may find a partner and have
  grandkids (family.new_day); visit their "kidhome" room (chat, dinner, help with money, babysit).
- Multiple kids: gs.kids list (max baby.MAX_KIDS=4 at home); gs.baby is a property = the focused kid (assigning a
  Baby focuses/adds it, assigning None removes the focused kid). baby.tick/new_day run per kid via for_each_kid.
  UI: one follower walker per kid (kid_walker), Family menu (B) picks a kid first, crib/clinic list every kid.
- `bushes.py` The Bushes neighborhood (town gate building "bushes" -> outdoor room "bushes" with 8 LOTS): buy (20%
  down + closing, 52 weekly mortgage payments incl. interest, property tax/HOA bills) or rent (deposit + weekly);
  gs.home_lot makes that house's door lead to the "home" room (old downtown home closed). Sell/end lease moves you
  back downtown; exits marked at both street ends + a Bushes bus stop (bushes.BUS_STOP), town bus goes there too;
  foreclosure after 5 days overdue, eviction from Bushes rent after 4.
- Driving (`ui_drive.py` DriveMixin): C at your parked car (gs.car_pos, default transport.HOME_PARKING) gets in;
  W/S gas/brake, A/D steer (smoothed, slower at speed, lane assist settles onto the street grid when you let go;
  car 400 / cruiser 540 / engine 340 px/s on roads), slides along solids; C parks where you are. Bus still teleports.
  DUI: drunk >= transport.DUI_LEVEL when you start -> dui_chance of being pulled over mid-drive ->
  transport.dui_arrest (night in jail, fine x priors, license suspended, insurance +50%, cops fired).
- `traffic.py` cars driving the town road grid (right-hand lanes, turn at intersections); drawn by ui_drive TrafficMixin.
  Police shift (v2, PATROL_SECONDS=150): free patrol in the cruiser with dispatch: tail speeders (red mph tag) to pull
  them over -> ticket / breathalyzer+arrest (drunk) / warning; stolen-car pursuits (stay within 140px for 3s);
  dispatch calls at buildings; perf = points/POINTS_FOR_PERFECT(10).
- Police & fire shifts are patrols ("patrol:police"/"patrol:fire"): drive the cruiser/engine to PATROL_CALLS real
  calls at town buildings (civic.POLICE_CALLS/FIRE_CALLS): stop out front and pick the right response, or hold
  SPACE to spray burning buildings; perf = calls handled well. SWAT (job "swat", shares PD rank/pension):
  40 police shifts + Sergeant + athletic+power >= 11, then a CQB selection course (65%); shifts = SWAT_DUTIES.
- Academies are graded on a curve (ui_jobs ACADEMY_CURVE, PASS_MARK 0.45); lineup suspects all wear different items.
- Trait training: `traits.train(gs, key, xp)` (gs.trait_xp, xp_needed grows per level, max 10); SESSIONS
  (tutor/library at university, lift/cardio/sprints at gym, facial at boutique, darts at bar) plus practice in
  existing activities and JOB_TRAINS per job. T key shows trait progress.
- `traits.py` innate traits (athletic, power, eye, speed, smarts, looks; 1-10, total 30-38) rolled at setup
  (re-roll button) into gs.traits; used by baseball (swing window/power/beat-out), tryouts, academies, charm.
- `booze.py` gs.drunk 0-110: bar drink/shots, ballpark beer; tipsy/drunk/wasted, sobers 14/slot, water helps,
  hangover next day, blackout at 100 (wake at home). UI `drunk_vision()` post-process + stumbling movement.
- `civic.py` Genitopia PD (job "police", room "police") & Fire Dept (job "firefighter", room "fire"): 3-session
  academy (one/day, 50% pass, training mat) before hiring; duty rotates daily (`duty_today`, 5 per dept, games in
  ui_jobs); ranks via civic_points (+1/shift, +1 if great), +$15/rank; public-service pension rate = military.
- Baseball: must make the Ballers at a home-plate tryout (8 pitches, TRYOUT_PASS points + athleticism) to play
  games; batting shows a strike/ball target and a timing meter with early/late feedback; season batting stats.
- `townsfolk.py` 30 ambient citizens (flirt -> your place / their place hookup via gs.date; once per person per day) walking sidewalk loops (clock-driven positions, "Say hi" hotspots, fewer at
  night). `scenery.crowd/crowd_surface` draw stadium stands as rows of little citizens.
- Medals: duplicates are kept in gs.medals; `military.medal_counts/medal_summary` ("Bronze Star x3"), repeat awards
  add gold stars on uniform ribbons and +1 charm each.
- `cycle.py` menstrual cycle · `bills.py` weekly bills · `pets.py` · `shops.py` (boutique accessories, gym)
- `baseball.py` Ballers + watchable GameSim · `football.py` college/pro teams, sim, kicking · `casino.py` slots,
  blackjack, roulette, sportsbook · `stocks.py` market · `events.py` random town events · `upgrades.py` house upgrades
- `transport.py` city bus (9 stops, $2) + cars you actually drive (financed: 10% down, 12 weekly loan payments + weekly insurance as
  bills; repo after 3 days overdue, insurance lapse blocks driving). `food.py` groceries/pantry, home cooking, fishing
  (rod/bait, cooler of fish that spoil after 3 days, sell at the market's fish counter).
- `world.py` town layout (3500x4100; south waterfront with bay, pier, bait shack, grocery, car dealer, Port Genitopia), buildings, interiors (furniture kinds, hotspots, upgrade-gated items).
- `art.py` supersampled cached mascot sprites (fat/muscle/uniform/medals/rank/belly/accessories), baby, pets.
- `scenery.py` town & room painters, lights, rain, stadiums, fort, etc.
- `ui.py` App (scenes, HUD, hotspot pop-ups via `options_for`, phone apps: Spark/Matches/Texts/Stocks/Bills/Cycle).
  Mixins: `ui_games.py` (watch baseball, casino), `ui_work.py` (kitchen/range/flight), `ui_war.py`
  (deploy/combat/dogfight + navy carrier/submarine/naval battles & Port Genitopia pop-ups), `ui_football.py`
  (watch/kick), `ui_life.py` (bus stops, bus ride cutscene, grocery/dealer/kitchen pop-ups, fishing),
  `ui_missions.py` (convoy, rescue, bombing/seastrike, landing, stealth, subhunt, antiair, shore missions, plus
  special forces: hvt/beachraid night raids, cqb/vbss shoot/no-shoot room & ship clearing, halo jumps, limpet mines).
  `ui_jobs.py` a ~40s mini-game for every other job (scenes "job_<game>", see GAMES); every job has `minigame`
  ("mission:<kind>" = special forces training via start_mission(shift=True); fisherman = "trawler" out at sea).
- `upgrades.py` interior + EXTERIOR upgrades (paint, garden, fence, patio swing, solar, garage, pool) drawn by
  `scenery.home_exterior`; `scenery.jet_side/jet_top/bomber_side` realistic jets.
- `tools/make_single_html.py` web build · `tools/serve_web.py` local server with /cdn relay.

## Owner's requests so far (in order, all implemented)
1. Start project "Brady"; sex-themed desktop management game; penis or vagina character (dark skin/black hair option).
2. Spicier (non-explicit), pregnancy risk via contraception choice, piercings, walkable town with buildings, pop-up
   choices, Spark swipe dating app.
3. Browser playable (pygbag), pushed to GitHub, Mac launcher, single-file HTML, GitHub Pages link.
4. Soft realistic art, legs, pregnancy belly/cravings/illness/labor, customizable baby, town events, NPC dialogue,
   town named Genitopia.
5. Daily-changing dialogue, date/hook up with residents, more jobs, bills, menstrual cycle, baseball + stadium,
   house upgrades.
6. Fullscreen/widescreen fix, abortion option, pets (testicles/ovaries/sperm), boyfriend/girlfriend, marriage,
   more buildings & shops.
7. Ask hookups to go steady; penis-player dads raise the baby.
8. Move in together, threesomes, watchable baseball, casino + sports betting.
9. Military base (soldier/pilot mini-games), instant move-in, texting partner (daytime replies), diner cook
   mini-game, fat/muscles/veins, university for better jobs.
10. Deployments + combat missions, medals, uniforms, college & pro football, death by hunger/thirst/exhaustion
    and in war.
11. Military promotions, stockbroker job + stock market, daytime hookups, 100-day game.
12. City bus, expensive cars with payments/insurance, fishing (keep & cook the catch), grocery store, Navy
    (sailor; officers with any degree: navy pilot / submarine captain / warship captain, each with its own deployment).
13. More realistic jets, every mission a different activity, job pensions, house exterior upgrades, bigger partner
    role with relationship health.
14. Deployments no longer drain all energy, tattoos, pube barber shop (Short & Curlies).
15. Deployments count toward military pensions, Delta Force & Navy SEALs (earned; realistic missions), fisherman
    job, and a mini-game activity for every job.
16. Sailor/warship missions retuned (hard but possible: fewer/slower enemy shots, bigger hit areas, shore bunkers open
    longer), repeat medals shown, townsfolk walking around, stadium crowds drawn as citizens.
17. Hook up with townsfolk, drunk vision, police & fire academies/departments (daily duties, promotions, pension),
    innate traits + more playable baseball (tryouts, timing meter).
18. Train traits (tutors, lifting, practice...), a baby that depends on you (diapers, feeding, checkups) and grows up,
    and no more 100-day limit: an open-ended normal life.
19. Police academy made passable, kids become teens then adults (penis/vagina) at 18 with their own homes, partners and
    grandkids to visit, and The Bushes neighborhood with real-house mortgages / rent.
20. Raise multiple kids at once; fisherman shifts are a trawler net-fishing trip out at sea.
21. Police/fire patrol real calls around town in the cruiser/fire engine, SWAT by selection for veteran cops, real
    car driving, and DUI stops with jail and consequences.
22. Clear ways out of The Bushes (marked exits, bus), and a real police patrol: town traffic, speeders, traffic stops,
    stolen-car pursuits and dispatch calls.
23. Much easier car/fire-engine handling, and less lag in the rain (scenery.rain uses a cached colorkeyed tile).

## Open notes
- The mother (NPC partner) can still choose to end a pregnancy ~35% of the time; owner was offered removal.
- Menstrual cycle is compressed to 10 days; could be lengthened now that the game is open-ended.
- Exterior house upgrades are still drawn on the downtown home only (not on a Bushes house).
