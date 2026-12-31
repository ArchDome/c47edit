# Owner's wishes: where each one stands (2026-12-31)

One row per wish from the Owner's chat, in our own words. Reading only: no game was run.

Refs used:
- 045 = 615173dbb with tools/presets/playtest/playtest023.ini.
- 046 = b9-prep e516fe40d (mod/features.ini) with playtest025_10p.ini (11656ec7a) on top, plus pro_reload yes,
  died_page no, look_after_load no. "fi L<n>" = line n of e516fe40d:mod/features.ini; "(preset)" = the 046 preset sets it.
- b11 = the join a2-b11-join (at 25d90766b while this was written). "b11 only" = not in e516fe40d, so not in 046.
- States: IN 045 / IN 046 / BUILT, SWITCH OFF, NEVER SEEN / HALF BUILT (what is missing) / NOT BEGUN / DROPPED.
  A row counts by the part that matters most; parts still off are named in the evidence.
- Paper plans (notes, no code) count as NOT BEGUN.

## A. Level design and parkour

| W# | what is wanted | state | evidence |
|---|---|---|---|
| W1 | Use the jump in level design, e.g. new jump paths in Lee Hong's garden (C1_4) | IN 045 | garden_route = yes (fi L684, also yes at 615173dbb); tools/rr_garden_route.py |
| W2 | C1_1 roof fire escapes; guards go down to the lift and wait there | IN 046 | fire_escape = yes (fi L695); not in 615173dbb; tools/rr_fire_escape.py |
| W3 | A stone path behind pillars where only a precise spot keeps 47 hidden | IN 045 | part of garden_route; ef8e9a0b0 (a pillar hides 47 from the dock guard) |
| W4 | Keep the cliff open, no thin pole, many rocks under the mansion | IN 045 | 045 garden_route with 24 small rocks; the rock count was later replaced by W5 |
| W5 | Fewer rock jumps under the mansion, bigger rocks | IN 046 | a2-garden-rocks-2 1afaf1260 + a2-garden-rocks-look d2853d923: 7 big rocks. The fi L684 label still says 24 rocks (stale text) |
| W6 | C1_4 right side: a gate and a ladder that climbs both ways | IN 045 | lei_gate = yes (fi L191); fd5b17a06 (both ladders up and down) |
| W7 | A spot beside Lee Hong's door where he cannot see 47 | IN 045 | mansion_patrols = yes (fi L152): he turns his back to the door for 20 s |
| W8 | Doors stay open after Lee Hong dies; leave in his car; arrive in a black car | IN 045 | house_stays_open = yes (fi L155), own_car_exit = yes (fi L158). The arrival car's colour was not checked |
| W9 | C1_4 basement guard relief with a code phrase, open to a timed coin throw | IN 045 | basement_shift (fi L173), basement_way (fi L176), coin (fi L513), all yes |
| W10 | No blank sky from the C1_4 rooftop pass | IN 045 | roof_view = yes (fi L200); a2-c14-gate 1ab2c87a7 adds houses. roof_water_fog built, no (fi L204) |
| W11 | Climbable C2_1 cranes and C2_2 silo ladders; the world must not vanish atop the C2_1 crane | BUILT, SWITCH OFF, NEVER SEEN | silo_ladders = no (fi L714); high_places = no (fi L1227, crane-top view, 3896b2a68). Crane walkway a2-c2-1-ladders 9727fdf61 is paper only |
| W12 | Buoy jumps: fewer docks, buoys spread out, a natural look | BUILT, SWITCH OFF, NEVER SEEN | water_route = no (fi L718); 75fd516c0 (two docks, a chain of buoys). Barge variant dd4bb2f42 not wired |
| W13 | Jungle: trucks, a suit-only valley route, a hole in the wall, patrols, jump into a truck | HALF BUILT (truck ride code is not in this repo; no valley route; no truck in any jungle script) | fence_shortcut = yes (fi L1060, in 045); jungle_radio = yes (fi L1041); C4_3 suit route only on paper (c4-3-suit e8db7bb1f) |
| W14 | Mansion guards patrol back and forth; a dock guard patrol | IN 045 | mansion_patrols = yes (fi L152); dock guard stops in 615173dbb:tools/rr_mansion_patrols.py. dock_guard_alert, patrol_again built, no |
| W15 | Make the search for the U'wa tribe interesting, e.g. a bridge crossing | NOT BEGUN | a2-c4-1-bridge 04afa1bd1: three designs on paper, not joined |
| W16 | C2_2 suit-only way; teach the main gate better; far gate seen from the first | HALF BUILT (gate teaching and far-gate view not begun; suit-only parts all off) | water_route, shadow_stealth, stern_ladder, ship_guard_shift = no (fi L718-730); gate_lines = yes (fi L739, in 045) |
| W17 | C2_2 overheard password said with a bad accent; guards question 47 | BUILT, SWITCH OFF, NEVER SEEN | gate_password = no (fi L743); gate_pw.rs; game test a2-gate-try 0b3b032d7 |
| W18 | Never tell players how to solve a puzzle; give clues instead | BUILT, SWITCH OFF, NEVER SEEN | key_tips = no (fi L1205): names the key, never the way. A rule more than a feature; loading tip texts not checked against it |
| W19 | Level ideas around Pablo and Boris, a boat, a police raid, fire axes | HALF BUILT (boat and SWAT raid not begun in code) | pablo_fight = no (fi L965), boris_storage = no (fi L733), fire_axe = no (fi L663); boat storyboard a2-boat-film fa27a5de4 |
| W20 | Pablo takes a line and charges; one blow from behind kills him; prove it in real play | BUILT, SWITCH OFF, NEVER SEEN | pablo_fight = no (fi L965), on the coordinator's off list (preset). Real-play test not done |
| W21 | Ivan in C4_2: an engine-room mini boss fight with his crew | NOT BEGUN | git log --all for engine room / Ivan boss: nothing |
| W22 | C1_2 grown to cover all of C1_4's map; a mansion key opens a hideout door (easter egg) | BUILT, SWITCH OFF, NEVER SEEN | c1_2_whole_map = no (fi L292), hong_kong_key = no (fi L296). The room behind the door is still empty |
| W23 | C1_1 chopper sweep after the kill, air-con units as cover, then a search | BUILT, SWITCH OFF, NEVER SEEN | helicopter_hunt = no (fi L700); tools/rr_heli_units.py (18 roof units) |
| W24 | C2_2 alarm heli with searchlight and gunner; C4_1 heli; Professional doubles helis | NOT BEGUN | a2-searchlight-read ba2321be4, paper only |
| W25 | C3_1: drop a weapon over the red divider past security; guards just take it | HALF BUILT (needs one game run) | a2-divider-drop 643056cec: the stock drop should already land past the rope; test_divider_drop.py written, nothing built |
| W26 | Training: no auto-mantle on the half wall; a manual jump with a tip | BUILT, SWITCH OFF, NEVER SEEN | training_jump default yes (fi L1201) but no in 046 (preset off list); not in 045 |
| W27 | Say where else the wall-mantle animation is used | HALF BUILT (no full list of mantle spots written) | plugins/c47menu/src/training_wall.rs L6-18 names the balcony rails and C5_2's copy of the wall |
| W28 | C2_1 intro film: boat arrival, landing, ladder, intro lines | NOT BEGUN | a2-boat-film fa27a5de4, a2-boat-film-2 3574a8f63: storyboards only |
| W29 | C5_2 laptop message from cut lines; use all cut finds | HALF BUILT (letters on bodies, deja vu lines, C1_4 laptop updates not found) | c52_laptop = no (fi L366, abort_page.rs) |
| W30 | The 100,000 is bait, so that mission pays nothing | IN 046 | economy = yes (preset); econ_pure.rs L98 (C5_1 pays nothing) |

## B. Guards, AI, suspicion

| W# | what is wanted | state | evidence |
|---|---|---|---|
| W31 | Footsteps make a guard turn toward 47 | IN 045 | footstep_turn = yes in both presets; footstep_turn.rs |
| W32 | Study Blood Money guard AI and bring it in | HALF BUILT (no study note of the BM rules; parts only) | hear_bark (fi L558), noise_lure (fi L334), hunt_ai (fi L1002) yes; throw_any yes (preset); tasks/SPEC_BEST_OF_IOI.md |
| W33 | A manhunt that never ends | BUILT, SWITCH OFF, NEVER SEEN | target_manhunt = no (fi L805): searches until 47 leaves; C1_4 and C3_1 only |
| W34 | Only guards reached by word of it join a manhunt | BUILT, SWITCH OFF, NEVER SEEN | target_manhunt (fi L805): word passes man to man; manhunt.rs |
| W35 | Noticing and suspicion gestures, random idle gestures | BUILT, SWITCH OFF, NEVER SEEN | suspicion_gestures = no (fi L787); gestures.rs |
| W36 | A suspicion memo with staged guard escalation, fixed | HALF BUILT (the staged ladder never shipped) | suspicion = yes in 045 and 046 (meter); suspicion_stages = no (fi L768; stages.rs) |
| W37 | No shortcut "guard recognises him" paths; build things properly | HALF BUILT (a same-outfit shortcut still ships) | stg_pure.rs L39-42 avoids it, but recognise_disguise = yes (fi L342) in 045 and 046 |
| W38 | Guards warn at gunpoint first, shoot once 47 points a gun at them | BUILT, SWITCH OFF, NEVER SEEN | suspicion_stages = no (fi L768) |
| W39 | Dropping the gun on demand calms them and they take it; holstering is not enough | BUILT, SWITCH OFF, NEVER SEEN | stg_pure.rs R_GUN (only a dropped gun ends it); stages.rs fetch step; under suspicion_stages = no. No voice line yet |
| W40 | Guard density by difficulty | HALF BUILT (no difficulty split; C4_2 only) | guard_density = no (fi L323); proposals a2-guard-density-c41/-c42/-c43 not joined |
| W41 | Guards follow blood trails to bodies | BUILT, SWITCH OFF, NEVER SEEN | blood_trail = no (fi L580; off list in preset) |
| W42 | Tower guards carry binoculars, the patrol leader a compass | BUILT, SWITCH OFF, NEVER SEEN | osp_carry = no (fi L1015); aed858b2e |
| W43 | Patrols find crashed supply crates and carry them back over the bridge | BUILT, SWITCH OFF, NEVER SEEN | stash_recovery = no (fi L1049); stash.rs |
| W44 | Jungle bonus as a simulated war between soldiers and natives | HALF BUILT (no switch, no wiring, no level) | war_pure.rs in e516fe40d, called by nothing; a2-jungle-war3 a4b869cf4 not joined |
| W45 | Being spotted by a guard should not break off the keyhole peek | IN 045 | 46a48a7b3; keyhole = yes (fi L530) |
| W46 | Guard voice and mouth always in step | BUILT, SWITCH OFF, NEVER SEEN | mouth_sync = no (fi L976, off list). What ships is the older talk_anims = yes |

## C. Combat, weapons, aiming

| W# | what is wanted | state | evidence |
|---|---|---|---|
| W47 | Real inertia; ragdolls that flail their arms | NOT BEGUN | search for flail / inertia / arm swing: nothing. Only air_speed (fi L1210) keeps run speed in a jump |
| W48 | Shadow stealth; no "you were hit" text; first person; gun feel like a modern shooter | IN 045 | first_person yes, recoil yes, keyhole EndOnHurt=0 (615173dbb build_mod.py). shadow_stealth = no (fi L721) |
| W49 | Gunshot blood on walls, seen from every angle | IN 045 | wall_blood = yes (fi L568); the angle fix (LiftMm 4, wall_blood.rs) is new in 046 |
| W50 | Bloody footprints out of blood pools | BUILT, SWITCH OFF, NEVER SEEN | footprints = no (fi L587, preset off list) |
| W51 | A wound left bare by a new disguise stays visible and suspicious | HALF BUILT (wound tracking, suspicion wiring, switch, test) | a2-bloody-outfit 1da37cb30: outfit table + rules, called by nothing |
| W52 | Wipe blood trails with a napkin, two at most | BUILT, SWITCH OFF, NEVER SEEN | napkin = no (fi L582); needs blood_trail (off) |
| W53 | Firing from the free camera locks it until aim drops; limit the back twist | IN 046 | aim_lock_camera = yes (fi L1317). Twist limit c47turn [Turn] BackSnap=0, no switch, never on |
| W54 | Close over-the-shoulder aim camera, same view both sides, gun shifted left | IN 046 | preset [c47menu.ini Menu] AimCamera=1, AimGunLeft=16 |
| W55 | Right click raises the gun, in first person too; no automatic first-person aim | IN 046 | right_mouse_aim = yes (fi L1309); first_person_aim_hold, first_person_gun_view yes (preset) |
| W56 | Reload visible in first person | BUILT, SWITCH OFF, NEVER SEEN | first_person_reload_view = no (fi L502); three versions wait for a pick |
| W57 | The first shot goes where aimed (bug) | BUILT, SWITCH OFF, NEVER SEEN | the fix first_shot_bend = no (fi L1222); first_shot_accuracy in 045 did not cure it |
| W58 | Pistol whip when too close to shoot | IN 046 | pistol_whip = yes (preset); uses 47's own stock chop (a2-whip-finish), not another game's |
| W59 | R93 loud, WA2000 silenced | IN 046 | sniper_swap = yes (fi L71) |
| W60 | Casings as physics objects; left casings show in the report and cost score | HALF BUILT (no charge to money or score; never on) | clean_scene = no (fi L371; casings.rs); count reaches the paper (paper.rs); prices only in clean_report_pure.rs |
| W61 | Damage to the level is counted and taken off the score | HALF BUILT (no counter, no price, no charge) | clean_report_pure.rs has a Damage row (rules only); furniture_break yes but uncounted |
| W62 | Bullets pass through soft materials (Pablo's couch) | BUILT, SWITCH OFF, NEVER SEEN | bullet_penetration = no (fi L574, preset off list) |
| W63 | A snappy overhand knife throw; free the old code limits | HALF BUILT (no overhand animation, no plugin change, no switch) | probes 502d67354, 560906b2a, 8c3f8be99; old knife throw yes (knives) |
| W64 | Blowpipe held the right way | BUILT, SWITCH OFF, NEVER SEEN | blowpipe_hold = no (fi L670) |
| W65 | Professional: no automatic reload, only the reload key | IN 046 | pro_reload = yes (046 definition; dual_reload.rs) |
| W66 | On Professional a detonator in hand is suspicious | BUILT, SWITCH OFF, NEVER SEEN | first reason in suspicion_stages = no (fi L768) |
| W67 | A modern tranquilliser rifle, one C4_2 guard carries it, the only SA way to stop animals | HALF BUILT (item, sleep effect, carrier, SA rule, switch) | a2-tranq-mesh 2e5902b91: mesh and texture only |
| W68 | Bring weapons home to the safehouse | IN 045 | armory = yes in both presets. hideout_rack = no (fi L850) |

## D. Instinct, second wind, difficulty

| W# | what is wanted | state | evidence |
|---|---|---|---|
| W69 | Second wind on, all off features on, door-sound feature cut, pain grunts off, revive at 40 | IN 045 | 045 preset: second_wind yes, ReviveHealth 40; hitman_pain_voice = no; 5045ad680 removed door_notice |
| W70 | Focus renamed Instinct; spotted on Easy starts it; Easy triple; Mom at most 2 min; spend it to stay unseen | IN 046 | instinct = yes (preset; default no, fi L1114). mom = no (fi L1107), blend_in = no (fi L1121) |
| W71 | Hold E to drain Instinct and blend in, game not slowed | BUILT, SWITCH OFF, NEVER SEEN | blend_in = no (fi L1121; blend.rs, bl_pure.rs) |
| W72 | Second wind song: short after a win, third headshot on the drop heals fully, window by difficulty, extra loop on Mom/Easy, a miss stops it, the punchier drop | IN 046 | second_wind_beat = yes in the preset's [fixes] (base has it no under [levels], fi L413; build_mod reads by key, last wins = yes) |
| W73 | Low-health music: first too loud, then cut | DROPPED | 22dfb40c2 cut it whole; no fight_music switch in e516fe40d |
| W74 | Sounds distort more as 47 nears death, music stays good | BUILT, SWITCH OFF, NEVER SEEN | dying_sound = no (fi L421): only the second wind song distorts, not all sounds |
| W75 | Campaign stakes grow from easy learning to high stakes, same rules | NOT BEGUN | no plan or code for a mission-by-mission ramp |
| W76 | On Easy, a jump tip near parkour and other control reminders | BUILT, SWITCH OFF, NEVER SEEN | key_tips = no (fi L1205) |
| W77 | Pad default: free camera that follows when the stick rests; aim help on Easy | BUILT, SWITCH OFF, NEVER SEEN | pad_follow_cam = no (fi L1298), pad_aim_help = no (fi L1333) |
| W78 | Pad dynamic camera; crosshair over 47's head when zoomed out | IN 046 | crosshair fix c3cbafb95 / c38ddec2c (no switch). dynamic_camera = no (fi L1304) |
| W79 | Sprint jumps go farther | IN 046 | air_speed = yes (fi L1210) |

## E. Controls and menus

| W# | what is wanted | state | evidence |
|---|---|---|---|
| W80 | Space (or another key) skips a menu where Esc clashes | IN 045 | laptop_space = yes (fi L1131) |
| W81 | [ and ] for draw distance again | IN 045 | draw_distance_keys = yes (fi L911) |
| W82 | Holding H recentres the camera; the laptop opens on F2 or I | IN 046 | mouse_keys = yes (preset; fi L1187) |
| W83 | Pad: full stick in sneak hunches, half stick crouch-walks; new pad binds | BUILT, SWITCH OFF, NEVER SEEN | pad_new_layout = no (preset off list; fi L1329) |
| W84 | Full keyboard and pad mapping; two keys per bind | IN 045 | NativeKeys=1 (615173dbb build_mod.py:1775). second_keys = no (fi L1191) |
| W85 | Hold F1 for a cinematic camera | IN 046 | mouse_keys = yes (preset; fi L1187) |
| W86 | Leave the time speed-up alone for now | IN 045 | fast_forward = yes (fi L1180), untouched |
| W87 | Bigger HUD and menu text for TV play; credits on the left | BUILT, SWITCH OFF, NEVER SEEN | hud_couch = no (fi L1070), menu_tv = no (fi L1288) |
| W88 | "Codename 47" under "Hitman" in the logo lettering | IN 046 | menu_codename = yes (fi L1284) |
| W89 | Pause menu hides the detection HUD and meter | IN 046 | e44a179ab (meter.rs), runs with suspicion = yes |
| W90 | Loading-screen tips with an in-game toggle | HALF BUILT (no in-game toggle) | loading_tips = yes (preset; fi L1341) |
| W91 | Level select shows each mission's loading picture | HALF BUILT (no features.ini switch or label; never on) | 646094ee6 a2-level-pictures; build_mod writes LevelPictures=0 |
| W92 | Boot, pick profile, land in the safehouse; laptop leads to the mode menu; new profile starts mission 1 | HALF BUILT (mode page sits on the title, not behind the home laptop; booting into the hideout not built) | hideout_hub, hideout_between, straight_in, profiles yes (046); hideout_desk = no (fi L864) |
| W93 | Quit to the mode screen; campaign list with name, last save, progress | IN 046 | hideout_hub = yes: campaign_page_pure.rs, quit_pure.rs |
| W94 | Weapon wheel with a large spinning 3D model | IN 045 | weapon_wheel yes (both presets); item_wheel yes (046, Tab held); its rework is in work on a2-ioi-wheel. wheel_3d = no (fi L634), one model only |
| W95 | Stylish SA stats text; stats inside the laptop | IN 046 | StatsFont=1 (045); rating_laptop = yes (fi L355) |
| W96 | Re-open any mission's score page; leaderboards across profiles; one total score | HALF BUILT (leaderboards and total score not begun) | run_book.rs 586acb7ac (in 046); score_pages = no, b11 only (a2-score-page 01a720b6d) |
| W97 | Playstyle pie on the main screen; global stats; tries per mission, hardest mission | IN 046 | hideout_hub = yes: stats_page.rs pie on the mode page (a2-stats-page 42e45180a). b11 only: play_stats_page = no, a pie with a legend too (a2-play-stats-2 e62c1f90b, play_page_pure.rs) |
| W98 | The bring-two (2x) option back, not covering shop text | IN 045 | dual_pistols = yes (fi L84) |
| W99 | Context menu on hold E, since right click aims | IN 045 | HoldContext=1 (615173dbb build_mod.py:1758, ctx_hold.rs); right_mouse_aim = yes in 046 |

## F. Laptop, economy, shop

| W# | what is wanted | state | evidence |
|---|---|---|---|
| W100 | Coin in the laptop shop, unlimited | IN 045 | coin = yes (fi L513) |
| W101 | Clickable TIME; balanced economy; notoriety; cleaners; weapon-unlocked page | HALF BUILT (TIME click and unlock page never on) | notoriety yes (045); economy yes (046); laptop_dates = no (fi L1156); armory_unlock_page = no (fi L95) |
| W102 | Kim Bo profile: full armory and a very full purse | BUILT, SWITCH OFF, NEVER SEEN | armory_kimbo = no (fi L98) |
| W103 | Bankrupt means the mission is failed and redone | IN 046 | economy = yes (preset; fi L823) |
| W104 | Drop the scolding line from the bankrupt page | IN 046 | 413405289 removed it |
| W105 | Respawn item in the shop, at the game's safe respawn points | BUILT, SWITCH OFF, NEVER SEEN | respawn_item = no (fi L519); C5_1 shop only |
| W106 | Fill buttons click; a second fill stays visible | IN 046 | 1c097dd02; shop_fill_one = yes (fi L109) |
| W107 | Live laptop map on a key, no pause, NPC dots by colour, bodies, nobody on Professional | HALF BUILT (drawing, compile, join, test) | a2-live-map fc6918771, not joined; map_whole = yes is only the stock map |
| W108 | A time bonus for fast missions | HALF BUILT (no payout code, no switch, no Owner yes on the rule) | a2-time-bonus e2d961da3: model numbers only |
| W109 | Death costs all weapons and half the money; only showdowns end the run; a knife always at home | HALF BUILT (Run::died not wired; knife only with the rack, off) | ol_pure.rs Run::died, no caller; hideout_rack = no (fi L850) |
| W110 | Every mission beatable without buying; on-site guns and a melee weapon everywhere; stashes hold weapons | HALF BUILT (C1_2 without the bought bomb is off) | world_weapons = yes (preset; fi L711); limo_wait = no (preset) |
| W111 | Except: the GPS tracker and the car bomb must be bought | IN 046 | tools/rr_world_weapons.py:9 keeps both shop-only. C2_2's stock car bomb in a truck can still be found |
| W112 | Old unlocked weapons stay buyable later | IN 046 | old_gear = yes (fi L119) |
| W113 | One long gun at the start, the rest in an ICA drop box marked on the map; C3_1 flower box carrier | BUILT, SWITCH OFF, NEVER SEEN | ica_box = no (fi L857). Map mark not done; flower box carrier not begun |
| W114 | Weapon skins (gold Deagle, banana gun with toy sounds) bought in freelance, used anywhere, picked from the close-up | HALF BUILT (only the gold Deagle; no purchase, no banana skin, no sounds, no locked preview) | weapon_skins = no (fi L488), gold_deagle_skin = no (fi L483) |
| W115 | Animal fees; a jaguar fine from a believable council; the jaguar costs SA; its film unskippable and deadly if it lives | IN 046 | economy yes: mod/economy.txt sacred / animal rows; rating.rs (jaguar = no SA). c4_2_escape = no (fi L326) |

## G. Cleanup, cleaners, report, newspaper

| W# | what is wanted | state | evidence |
|---|---|---|---|
| W116 | A cleanup mode (name still open) | HALF BUILT (no mode, no switch, nobody cleans) | clean_scene = no (fi L371); clean_report_pure.rs; ghost_pure.rs (units only) |
| W117 | Newspaper before the rating, local late-90s style, native text fading to English, toggle | IN 046 | newspaper = yes (preset); paper_fade = yes (fi L378); paper.rs, mod/paper/*.txt |
| W118 | (empty slot in the list) | - | - |
| W119 | Past papers lie in the hideout as items you pick up (flyer model) | IN 046 | hideout_between = yes; hideout_flow.rs: read on the desk and wall, not picked up; flyer version a2-paper-object PLAN only |
| W120 | Everyone dead: an ICA cleaner van arrives with a film and a quip; all cleaned: a ghost-town rating | HALF BUILT (no switch, no wiring, no film; rating not joined) | ghost_pure.rs; a2-van-mesh; a2-vanish-rating 09f2eaf75 not joined |
| W121 | One cleaner cleans nearly all; more on big missions; last items on the map after a notice | HALF BUILT (rules only, nothing compiled into the plugin) | ghost_pure.rs crew and notice rules |
| W122 | Calm music in clean mode; the mission timer never stops | HALF BUILT (nothing plays it; the timer stops for the van film) | clean_music = no (fi L417); ghost_pure.rs:20 |
| W123 | Payout: reward first, then each cut one by one | IN 046 | economy = yes; payout.rs; a2-payout-sound e5a0f7f03 |
| W124 | Cleaning costs halved on a BA run | IN 046 | mod/economy.txt [rule] badass = 50 (a2-badass-half 8ea8096d0). The list called it overruled by W126; see NOTE |
| W125 | Cleaners never refuse; civilian deaths cost a lot and break BA | IN 046 | no refusal rule anywhere; economy.txt civilian row; badass.rs:6 |
| W126 | No cap: cleaning costs scale with par guard kills; Easy always profits | IN 046 | economy.txt par_a / par_b / keep rows (par values marked provisional) |

## H. Ratings, challenges, rewards

| W# | what is wanted | state | evidence |
|---|---|---|---|
| W127 | Challenges: SA/BA per mission and difficulty, mission ones, shown at the end, a pause page | IN 046 | hideout_hub = yes; chal_page.rs. challenges_more = no (fi L351) |
| W128 | Name, text and picture per challenge; locked ones grey and blurred; sky drawn; one shared picture for SA, SO SA, BA | IN 046 | challenge_thumbs = yes (preset); each rating card has its own view, not one shared picture |
| W129 | Rating names: "Suit Only" instead of "Own Suit", plus a "Silent Assassin Suit Only" card | IN 046 | chal_pure.rs:115-116 |
| W130 | BA needs at least par guard kills | IN 046 | rating = yes; badass.rs; 33eb42cd8 |
| W131 | Weapon prizes along the SA and BA tracks, shown as silhouettes | HALF BUILT (in work, a2-track-prizes) | b11 only: free_play_pure.rs PRIZES texts (a25f326da); no thresholds, award or drawing yet |
| W132 | A challenge to duel Lee Hong with blades once his sword is unlocked | NOT BEGUN | no sword in chal_pure.rs or features.ini |
| W133 | Find-the-weapon challenges, counted where the weapon turns up | BUILT, SWITCH OFF, NEVER SEEN | b11 only: weapon_collection = no (a2-weapon-collection 6fb450603) |
| W134 | One document with each mission's intended paths | HALF BUILT (12 separate notes, not one document) | tasks/notes/walkthrough-c1_1.md .. walkthrough-c5_2.md, tasks/notes/walkthroughs.md |

## I. Modes, campaign, story

| W# | what is wanted | state | evidence |
|---|---|---|---|
| W135 | Freelance mode: random targets, hidden assassins, random goals, theft, mixed patrols, own rating, hideout with rack, range, dealer, bomb, laptop | HALF BUILT (one level only; no hidden assassins, no rating, no dealer or bomb) | one_life = no (fi L526), C3_1 only; hideout_rack, hideout_desk = no |
| W136 | Hideout shooting range: two timed courses, dummies that shoot back, best score kept | BUILT, SWITCH OFF, NEVER SEEN | hideout_courses = no (fi L470), dummy_shoots = no (fi L280) |
| W137 | Jungle as one stretch with no home stop, loadout kept, each mission still scored with a paper | IN 046 | hideout_between = yes; hideout_flow_pure.rs (no stop after C4_1, C4_2) |
| W138 | A three-level Kim Bo arc set in Copenhagen | NOT BEGUN | a2-kimbo-places 4c50253e9: paper only |
| W139 | Three bonus missions with similar names | NOT BEGUN | surveys a2-bonus-hospital, -jungle, -roofs: notes only |
| W140 | Free play: start bare, unlock with challenge money, purse = best ever, epilogue redone from saves | HALF BUILT (no buy or unlock page in the game) | b11 only: free_play_money = no |
| W141 | Ending: leave home with the money, up stairs into daylight; enough money unlocks a secret Italy ending; then mode select | BUILT, SWITCH OFF, NEVER SEEN | epilogue = no (fi L885), ending_film = no (fi L870). Italy secret not joined; film shows shutters, not a pavement hatch |
| W142 | Italy retirement after the credits (other-game map, raid escape, tease, friends) | HALF BUILT (not joined; other-game map dropped by W143; raid, tease, friends not begun) | pc/retirement b0f8eb724, a2-fix-retirement 077c067de |
| W143 | Only Codename 47 needed to play; Italy film may be prerendered | HALF BUILT (crouch_walk, leehong_voice still use Contracts by default) | new work uses only C47 files; crouch_walk = yes (fi L1092), leehong_voice = yes (fi L1293), contracts_walk yes (preset) |
| W144 | Epilogue opening by play style (paper outside or police raid); no saves, one life | HALF BUILT (no film, no raid in the game) | epilogue_pure.rs, not wired |
| W145 | White death page with the insignia in blood, bursting case, money blowing; insignia trophy | BUILT, SWITCH OFF, NEVER SEEN | died_page = no in 046 (default yes, fi L890); a2-real-insignia 1a54798bb, a2-died-briefcase 3c2c964d1. No trophy |
| W146 | Agent 48 in the epilogue: sees through disguises, real wire attack, takes the suit, missing pistol, stripped cop, escape film | HALF BUILT (rules only; no 48 in any level) | epilogue_pure.rs Where48 |
| W147 | White suit details: slanted striped tie, white gloves | NOT BEGUN | a2-epilogue-levels PLAN only; tie not mentioned |
| W148 | A spoken monologue over the escape | NOT BEGUN | nothing found |
| W149 | A British female briefing voice | NOT BEGUN | nothing found |
| W150 | A Die Hard style cheat with 80s one-liners | NOT BEGUN | no such cheat in the list |
| W151 | The original run back | IN 046 | 73ce8e25f; contracts_walk keeps the original run (fi L1094) |
| W152 | Our own crouch, inspired, not copied | NOT BEGUN | what ships instead: crouch_walk = yes in 045 and 046 plays Contracts' clips from the player's own install (crouch_legs.rs) |
| W153 | 47 missing from the death film (bug) | IN 046 | the 044 case (C2_1 fall) was cured by 19306ab15, proved by test_fall_death 0053855d4; a first-person head case found and cured on a2-death-film-47 1d009dfe2 (build 11) |
| W154 | A launch trailer storyboard | HALF BUILT (no beat-drop montage, no video; only a test starts the film) | tools/re/c1_4_trailer_film.json, tools/re/trailer_film.py |
| W155 | Keep storyboards, an architecture explainer and recordings for a making-of | HALF BUILT (no making-of folder, explainer or recordings) | storyboards kept in the comms out folder |
| W156 | A bird's-eye map of guard posts and logic, viewable on a tablet | HALF BUILT (pictures and gifs only, no tablet viewer) | tools/levelmap.py, tasks/notes/levelmap.md (a tool, not a game feature) |

## J. Process (not game features)

Standing rules kept: use the whole usage window; reports per window; disk and deletion care; quiet, windowless
background tests; privacy (no names); keep improving the process. Still open: daily reports with videos, daily
off-site backups without bloat, writing down the Owner's design reasons.
