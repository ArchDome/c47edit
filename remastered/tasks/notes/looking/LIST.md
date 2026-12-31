# Looking list: built features the Owner has never seen (2026-12-31)

Reading and planning only: no game was run, nothing was built. Source: the wishes table on branch a2-wishes
(tasks/notes/a2-wishes/TABLE.md at 5180f6119). The games that show these features are in GAMES.md (same folder).

What is in this list:
- all 37 rows marked BUILT, SWITCH OFF, NEVER SEEN;
- 5 of the 41 HALF BUILT rows whose only missing step is being seen in a game: W25 (divider drop), W36 (the stage
  ladder, suspicion_stages), W101 (TIME click and the Weapon Unlocked page), W110 (limo wait), W131 (track prizes: built
  in build 11 after the table was written; the silhouettes are still missing, see the end).
- 42 wish rows in all. Rows with two switches get one line per switch, and W18 / W76 share one line (the same switch and
  picture): 48 feature lines.
- At the end, a short "riders" list: half-built rows whose built part can be filmed in the same games for free, but whose
  wish is not complete. They are not counted in the 48.

Words used:
- Build: "b9" = in b9-prep e516fe40d and so also in build 11; "b11" = only in build 11 (a2-b11-join ca3e9cad0).
  Every game in GAMES.md runs on build 11, because it holds everything.
- Switch line numbers are mod/features.ini at ca3e9cad0. The base for every game is the 046 preset
  (tools/presets/playtest/playtest025_10p.ini), which turns on suspicion, instinct, profiles, armory, economy, hideout_hub,
  hideout_between and the rest; "on top" switches are named per game.
- Game test: under tools/tests at ca3e9cad0. "static only" = no game test exists, only a no-game check.
- Warmth: the table has NO stars (checked: TABLE.md and NOTE.md at 5180f6119 carry none). Warmth here is my reading of
  each row's words: 3 = a bug or complaint the Owner raised, or the Owner asked to see it proven; 2 = a named, detailed
  wish; 1 = a side wish or a prototype. The Coordinator may correct these.
- Game: the group in GAMES.md (G1 .. G10).

## The 48 feature lines

| # | W | warmth | feature | switch (fi line) | build | game test | the ONE picture or 10 s film: level, place, moment | what must be right in it | same game, also shown | game |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | W11a | 3 | C2_2 silo ladders | silo_ladders (720) | b9 | test_silos_climb, test_silos_saves | Film, C2_2, silo C (the sniper's post): 47 climbs the low ladder, walks the balcony, climbs the high ladder onto the roof and looks over the yard | both ladders take him up and down; he stands on the roof, no health lost, no fall through | W12, W76, riders W16, W19 | G6 |
| 2 | W11b | 3 | world stays drawn high up (crane top) | high_places (1263) | b9 | test_high_places, test_room_holes | Film, C2_1, the tip of crane 4 (21.6 m): the camera turns a full circle, third person, then first person | the harbour and sea stay drawn in every direction; no black or empty sky where the harbour was | (C1_1 east road room box in G3) | G9 |
| 3 | W12 | 3 | C2_2 buoy jumps (water route) | water_route (724) | b9 | test_c22_water_route | Film, C2_2 start pier: down the ladder left of the door, then the jumps from buoy to buoy round the first gate's fence, up the second ladder | each jump lands on a buoy or pontoon; the buoys look spread out and natural, only two landings; he ends on the quay behind the gate | W11a, W76, riders W16, W19 | G6 |
| 4 | W17 | 2 | C2_2 "Say the password" at a gate | gate_password (749); needs suspicion_stages | b9 | test_gate_password | Film, C2_2, a gate guard: 47 in disguise, turned away, picks "Say the password"; the guard draws and aims, 47 backs off and is let go | the action appears only after the password was overheard; gun out but no shot; walking off in his sight ends it | W35 (gestures), rider W19 fire axe | G11 |
| 5 | W18 + W76 | 2 | jump key tip on Mom / Easy (names the key, never the way) | key_tips (1241) | b9 | test_key_tips | Picture, C1_1 west sniper roof on Easy, 47 in front of the fire escape: the line "Jump: hold Left Alt and let go" | the line names the key as bound (or the pad button), says nothing about where to go; 6 s; not on Normal | W23, W113, W101a | G3 (also C2_2 buoys in G6) |
| 6 | W20 | 3 | Pablo's fight: charge, a line of coke, one blow from behind kills | pablo_fight (1001) | b9 | test_pablo_fight | Film, C4_3, Pablo's office: hurt, he runs to the desk, takes a line, comes out at 47; 47 gets behind him and one blow ends it | his lines are spoken in the fight, no dialog camera; the blow from behind kills at once | W62, W102, W74 | G5 |
| 7 | W22a | 2 | C1_2 on the whole Hong Kong map | c1_2_whole_map (292) | b9 | test_c1_2_whole_map | Film, C1_2: 47 walks from the C1_2 street into the C1_4 garden and up to Lee Hong's house door | the rooms of C1_4 are there and can be walked into; nobody new is there; C1_2's goals still work | W22b, W136a, W136b, W57, W56 | G4 |
| 8 | W22b | 2 | the Hong Kong key opens a hideout door | hong_kong_key (296); needs W22a, hideout_between | b9 | test_hk_key | Film, the hideout after C1_2 is won: 47 walks to the once-locked door and it opens | the key was taken in the storeroom off Lee Hong's lobby; the door stays open for that profile | W22a, W136, W57, W56 | G4 |
| 9 | W23 | 3 | C1_1 helicopter hunt after the kill | helicopter_hunt (706) | b9 | test_heli_hunt_game, test_heli_units_game | Film, C1_1 west roof after a loud shot: the helicopter comes in low (Easy 35 s), sweeps the roof; 47 crouched behind an air-con unit is passed by | it circles roof by roof, his roof first; it attacks only after its gunner has seen him about 2 s; an air-con unit hides him | W76, W113, W101a, W11b room box | G3 |
| 10 | W26 | 2 | training: no auto-mantle on the half wall, a manual jump with a tip | training_jump (1237; 046 preset sets no) | b9 | test_training_wall | Film, C0_1 movement room: 47 walks into the low wall and stops; the tip names the jump key; hold and let go, he jumps over | he no longer climbs it by himself; the tip shows at once, with the key as bound | W83, W77a, W87a, W87b | G8 |
| 11 | W33 | 3 | a manhunt that never ends | target_manhunt (811) | b9 | test_target_manhunt | Film, C1_4, 3 or more minutes after Lee Hong's body was found: pairs of guards still walk place to place | the search is still on long after the find, until 47 leaves; the ways out are not held | W34, W41, W50, W52, W35, W36, W38, W39, W71 | G1 |
| 12 | W34 | 3 | only guards told by word join the manhunt | target_manhunt (811) | b9 | test_target_manhunt | Film, C1_4: a guard finds the body ("found dead"), a few seconds later turns to the men near him; they leave their posts in pairs | word passes man to man; a guard nobody near has told stays at his post | as W33 | G1 |
| 13 | W35 | 2 | suspicion gestures | suspicion_gestures (793) | b9 | test_suspicion_gestures | Film, C1_4, a guard at his post, 47 in a guard's suit 5 m in front: the guard turns head and shoulders, then stands with his hand on his chin; it passes, he shakes his head | the gesture follows the stage: stage 1 turn, stage 2 chin, nothing of its own at 3 / 4; it never changes what he does | W36, W38, W39, W71, W33, W34 | G1 (also G11) |
| 14 | W36 | 3 | the staged guard ladder (memo) | suspicion_stages (774) | b9 | test_sus_stages, test_sus_stages_laptop | Film, C1_4: the bar fills, the guard walks up (stage 3), then draws and aims without firing (stage 4) | stage 3 comes before any gun; at stage 4 he does not fire within its time if 47 obeys | W38, W39, W35, W71 | G1 |
| 15 | W38 | 3 | warn at gunpoint first, fire once 47 aims at someone | suspicion_stages (774) | b9 | test_sus_stages | Film, C1_4: a guard holds 47 at gunpoint; 47 raises his gun at him; he fires | warning first, no shot while 47 does nothing; a shot as soon as 47 aims at somebody | W36, W39 | G1 |
| 16 | W39 | 3 | dropping the gun calms the guard, he takes it | suspicion_stages (774) | b9 | test_sus_stages (drop4, carry4) | Film, C1_4: at gunpoint 47 drops his gun; the guard lowers his, walks over, takes it and carries it to the guards' place | only dropping ends it, holstering does not; no attack after the drop | W36, W38 | G1 |
| 17 | W41 | 2 | guards follow blood trails to bodies | blood_trail (580; preset off) | b9 | test_blood_trail, test_blood_trail_load | Film, C1_4, after a blade kill: 47 drags the body; a dark wet trail is left; an idle guard sees it and follows it to the body | a trail only after a violent kill, at most 10 m; the guard walks the trail, not straight to the body | W50, W52, W33, W34 | G1 |
| 18 | W42 | 1 | tower guards carry binoculars, the patrol leader a compass | osp_carry (1051) | b9 | test_osp_carry_game | Picture, C4_1, the front watchtower: the dead tower guard with binoculars lying at his feet | the item falls at his feet when he dies; his gun is unchanged | W43, W64, W102 | G12 |
| 19 | W43 | 1 | patrols carry crashed crates back over the bridge | stash_recovery (1085) | b9 | test_stash_recovery | Film, C4_1, the steel bridge: a patrol carries guns in their hands over the bridge to the camp by the back tower | they take guns first, then ammo; one soldier stays as guard; an alarm makes them put things down | W42, W64, W102 | G12 |
| 20 | W46 | 3 | guard voice and mouth always in step | mouth_sync (1012; preset off) | b9 | test_mouths | Film, close on a C1_2 restaurant door guard saying "Restricted area - leave immediately." | the mouth opens and shuts with the voice from first to last sound, rests in pauses, stops when the line is cut | W66, W110, W101b, W133, W131 | G2 |
| 21 | W50 | 2 | bloody footprints out of blood pools | footprints (587; needs blood_trail) | b9 | test_footprints | Picture, C1_4: 47 has stepped out of the pool under a body; a chain of red prints, each smaller, the last one faint | 12 prints, left and right, getting smaller; a guard who sees them follows | W41, W52, W33 | G1 |
| 22 | W52 | 2 | wipe blood trails with a napkin, two at most | napkin (582; needs blood_trail) | b9 | test_blood_trail, test_blood_trail_load | Film, C1_4: 47 crouches at the trail and wipes it mark by mark | the marks go; after two trails no more wiping; a save keeps the wiped marks | W41, W50 | G1 |
| 23 | W56 | 2 | reload visible in first person (three versions to pick) | first_person_reload_view (502) + c47menu.ini FirstPersonReloadView 1 / 2 / 3 | b9 | test_fp_guns_reload | Three 10 s films, the hideout range, first person, the same pistol reload with view 1, 2 and 3 | gun and both hands in the picture through the reload; the view itself does not jump; reload as long as before | W57, W136a, W136b, W22 | G4 |
| 24 | W57 | 3 | the first shot goes where aimed (bug) | first_shot_bend (1258) | b9 | test_first_bend_hits, test_first_bend_one_round, test_first_bend_turn | Picture, the hideout range, first person, standing still: the bullet hole sits on the crosshair point on the wall | every bullet goes to the crosshair point, in classic, over the shoulder and first person; first shot too | W56, W136a, W136b | G4 |
| 25 | W62 | 2 | bullets through soft things (Pablo's couch) | bullet_penetration (574; preset off) | b9 | test_penetration, test_pablo_fight (couch) | Film, C4_3 office: a soldier behind the couch is shot through its back rest and falls | the shot goes through the couch with less damage; never through walls, floors or stone | W20, W102 | G5 |
| 26 | W64 | 2 | blowpipe held the right way | blowpipe_hold (670) | b9 | test_blowpipe_hold_game | Film, C4_2: 47 carries the blowpipe in both hands, raises it to his mouth and fires a dart | the left hand is on the pipe, the mouthpiece at his lips; natives keep their own pose | W42, W43, W102, rider W40 | G12 |
| 27 | W66 | 2 | on Professional a detonator in hand is suspicious | suspicion_stages (774), [Stages] Detonator=1 | b9 | test_sus_stages | Film, C1_2 on Professional: 47 walks with the detonator in hand; the guard comes over; at gunpoint 47 puts it down and the guard takes it away | put away at stage 3 is enough; at stage 4 only putting it down helps; no shot | W110, W46, W101b, W133, W131 | G2 |
| 28 | W71 | 3 | hold E to drain Instinct and blend in | blend_in (1157) | b9 | test_blend_in_hold | Film, C1_4, 47 in a guard's suit, a guard eyes him: E held, his bar stops and falls while the Instinct bar drains | the game is not slowed; a lean-E from the pad never counts; with nobody looking E opens the action menu as before | W35, W36, W38, W39 | G1 |
| 29 | W74 | 1 | sounds distort near death (second wind song) | dying_sound (421); needs second_wind_beat | b9 | static only (test_dying_sound); no game test | 10 s film WITH SOUND, C4_3 Pablo's fight: 47 near death, the second wind song gets dirtier up to the drop, clean at the drop | bass stays clean, never louder; clean at once on the drop | W20, W62 | G5 |
| 30 | W77a | 2 | pad follow camera | pad_follow_cam (1334) | b9 | test_pad_follow_run (game), test_pad_follow (static) | Film, C0_1 with the pad: right stick let go, 47 walks a square; the camera swings behind him | the camera starts after about 0.8 s, eases in, no jerk; running too | W83, W26, W77b, W87a, W87b | G8 |
| 31 | W77b | 2 | pad aim help on Easy | pad_aim_help (1369) | b9 | static only (test_pad_magnet, test_pad_snap); no game test | Film, C1_2 on Easy with the pad: a hip shot a little beside an attacking gang man hits him | help only on Mom / Easy, only on dangers, never an innocent, never through a wall | W77a, W83, W87a | G8 |
| 32 | W83 | 2 | pad new layout: full stick hunched sneak, half stick crouch walk | pad_new_layout (1365; preset off) | b9 | test_pad_layout | Film, C0_1 with the pad: left stick click into sneak, full push hunched, half push crouch walk; Y held jumps the wall | the binds as written; half stick needs the player's own Contracts, else always the sneak | W26, W77a, W87 | G8 |
| 33 | W87a | 2 | bigger HUD for TV play | hud_couch (1106) | b9 | test_hud_tv | Picture, C1_2 at 1920x1080, HUD size TV: the ACTION panel, a subtitle and the item list | text 1.5x; nothing covers anything; menus and laptop keep their size | W87b, W83, W77 | G8 |
| 34 | W87b | 2 | menu text for TV, credits at the left | menu_tv (1324) | b9 | test_menu_tv | Picture, the main menu at 1920x1080: big title row with Credits at the left end | Credits left in line with Start game; letters sharp; nothing overlaps | W87a, W83 | G8 |
| 35 | W102 | 1 | Kim Bo profile: full armory, full purse | armory_kimbo (98); profile named Kim Bo Kastekniv | b9 | test_armory_kimbo | Picture, the C4_3 briefing shop as Kim Bo: every weapon for sale, 800000 in the purse | every weapon listed at normal price; purse full again at every shop; another profile sees the stock shop | W20, W62 (G5); W42, W43, W64 (G12) | G5, G12 |
| 36 | W105 | 2 | respawn item in the C5_1 shop | respawn_item (519) | b9 | test_respawn_item | Film, C5_1: 47 dies, the game stops and asks; Enter; he stands up at a safe place he passed, full health | price 5000 then 10000 (Easy 4000 ..); not on Professional; 4 s no harm after | W141a, W141b, rider W29 | G10 |
| 37 | W113 | 2 | ICA drop box: one long gun carried, the rest in a case | ica_box (886) | b9 | test_ica_box | Film, C1_1 just after the start: the dark grey case; E lifts the lid, taps step through, a hold swaps the R93 into 47's hands | one long gun on him, the other bought one in the case; the case is out of guards' sight | W23, W76, W101a | G3 |
| 38 | W133 | 2 | find-the-weapon challenges | weapon_collection (867) | b11 | test_weapon_collection | Picture, the rating screen after C1_2 is won: the weapons page with a found gun in colour and unfound ones as outlines with a clue | found = colour and name; not found = outline and a clue, never where it lies; a bought gun does not count | W66, W110, W46, W101b, W131 | G2 |
| 39 | W136a | 2 | hideout shooting course, timed, best score kept | hideout_courses (470) | b9 | test_maze_course, test_courses (static) | Film, the hideout maze: 3, 2, 1, GO, 47 runs the course, the end shows time and score | 21 targets counted; best time and score kept in the profile | W136b, W57, W56, W22 | G4 |
| 40 | W136b | 2 | dummies that shoot back | dummy_shoots (280); needs W136a | b9 | test_dummy_course, test_dummy_shoots (static part) | Film, the hideout maze: a dummy turns, fires slowly, is hit, falls, and is up again for the next run | first shot 0.5 s after he sees 47, then every 1.5 s; a hit on 47 costs 2 s | W136a, W57 | G4 |
| 41 | W141a | 3 | the ending: leave home with the money, up the stair | epilogue (921) | b9 | test_epilogue_end, test_night_one_life | Film, the night hideout after C5_2: 47 picks up the money case and goes up the cellar stair | no saves there; the campaign page then says "Walked into the sun" (or "Left with nothing") | W141b, W145, W105 | G10 |
| 42 | W141b | 3 | the ending film | ending_film (906) + ending_film_stair (912) | b9 | test_ending_film_hideout, test_ending_stair, test_epilogue_end | Film, at the cellar stair: the film plays, the floor shutters open, the burn to white | it plays to the end, Esc skips, then the mode screen | W141a, W145 | G10 |
| 43 | W145 | 3 | white death page with the insignia in blood | died_page (926; default yes, 046 preset no) | b9 | test_night_one_life (part 7), test_stuck_white_page | Film, the night hideout: 47 dies; the picture turns white and the insignia spreads in blood, drops fly, runs creep down | 4 s; a key only after the set time; then the title; the campaign page says "Died at home" | W141a | G10 |
| 44 | W25 | 3 | C3_1: drop a gun over the red divider, guards just take it | none (the game as shipped) | b9 (test from a2-divider-drop, in b11) | test_divider_drop | Film, C3_1 front door: 47 drops a gun over the red rope, walks round through security, picks it up on the far side | the gun lands past the rope; nobody attacks for the gun; a guard who finds it just takes it | riders W114 skins | G7 |
| 45 | W101a | 2 | clickable TIME on the laptop shows the date | laptop_dates (1192) | b9 | test_laptop_dates | Picture, the C1_1 briefing laptop: TIME clicked, black, the mission date DD/MM/YY where the money stands | a click on MERCERS brings the money back; each mission its own date | W113, W23, W76 | G3 |
| 46 | W101b | 2 | the Weapon Unlocked page after the rating | armory_unlock_page (95); needs armory, rating_laptop | b9 | test_unlock_page | Picture, the laptop after the C1_2 rating: page 3 names the Desert Eagle with its model | only when the mission unlocked something its shop does not sell; Enter goes on; money as without it | W66, W110, W133, W131 | G2 |
| 47 | W110 | 2 | C1_2 without the car bomb: the negotiator waits at the limo | limo_wait (302; preset no) | b9 | test_limo_wait | Film, C1_2 street at the end of the meeting: the negotiator walks to the limo, waits at its door, talks to the driver, looks round | waits Easy 14 / Normal 10 / Pro 6 s; a placed bomb or an alarm: no wait; the chauffeur's suit is greeted | W66, W46, W101b, W133 | G2 |
| 48 | W131 | 2 | weapon prizes along the SA and BA tracks | track_prizes (853) | b11 | test_track_prizes | Picture, the rating screen after the won mission that reaches half the SA track: "Unlocked: ..." naming the prize | given once per profile; named on the rating screen; Free Play's unlock page says WON | W133, W101b, W66 | G2 |

## Riders: built parts of half-built rows (film them in passing; the wish stays open)

| W | built part, switch (fi line) | game test | what is still missing | where it can ride |
|---|---|---|---|---|
| W16 | C2_2 suit way parts 2-4: shadow_stealth (727), stern_ladder (733), ship_guard_shift (736) | test_c22_shadow, test_c22_quiet_way_game | gate teaching and the far-gate view not begun | G6 (patrol passes 47 in the dark strip; rope ladder at the stern; guard change) |
| W19 | fire_axe (663), boris_storage (739) | test_fire_axe, test_c22_quiet_way_game | the boat and the police raid not begun | G6 or G11 (axe off the wall; Boris looks at his crates) |
| W29 | c52_laptop (366): the Agency's cut message before C5_2 | test_c52_laptop | letters on bodies, deja vu lines, C1_4 laptop updates | G10 (after C5_1's rating) |
| W40 | guard_density (323): new soldiers in C4_2 | test_guard_density | no split by difficulty; C4_2 only | G12 |
| W60 | clean_scene (371): casings stay on the floor and are counted | test_clean_scene | no charge to money or score | G4 (casings on the range floor) |
| W96 | score_pages (680, b11): every mission's score page again | test_score_page | leaderboards and one total score not begun | G2 (title, campaign list, S) |
| W114 | gold_deagle_skin (483), weapon_skins (488) | test_gold_deagle, test_skins_choice | no purchase, no banana skin, no sounds | G7 (pick Gold on the C3_1 close-up, drop the gold gun over the divider) |
| W135 | one_life (526): a drawn job in C3_1 | test_one_life | one level only; no hidden assassins, rating, dealer | G7, a second take |
| W140 | free_play_money (846, b11) | test_free_play_money | no buy or unlock page in the game | none here |
| W91 | level pictures (c47menu.ini LevelPictures, no switch) | test_level_pictures_static only | no features.ini switch or label, so it does not count yet | none until it has a switch |

## Features that cannot be shown without something missing

- W11b crane top: the crane cannot be climbed (the crane walkway is paper only, a2-c2-1-ladders), so the picture needs 47
  put on the crane by a test lever (teleport). The C2_1 ground spot behind the warehouse fence (same switch) needs none.
- W74 dying sound: it is a sound; test games are silent by rule, and there is no game test. Only the Owner's own play, or a
  sound run with the Owner's yes (DSOAL route, AGENTS.md Q56), can record it.
- W77b pad aim help: no game test exists (static checks only). A game test should be written before the Owner's game.
- W145 white page: nothing can kill 47 in the night hideout in normal play (the test kills him through the plugin). It
  needs a test lever or a danger placed at home. The insignia trophy is not built.
- W131 track prizes: reaching half the SA track takes many won missions, so a planted stats file is needed; the five
  prize weapons do not exist in the game and the silhouettes are not drawn: only the "Unlocked: ..." line can be shown.
- W113 ICA box: the briefing laptop's ON YOU / ICA BOX marks are on a2-ica-box-2; the map mark and the C3_1 flower box
  carrier are not built. The picture shows only the case.
- W22b: the room behind the door is empty.
- W39: no voice line for "put it down".
- W43: the patrol starts "given time"; for a 10-minute game the [Stash] FirstS lever (as the test sets it) is needed.
- W141: the film opens floor shutters into white, not a pavement hatch into sunlight; no Italy ending.
- W56: the Owner picks one of three views; three films are needed, not one.
- W102: the profile must be named exactly Kim Bo Kastekniv.
- W18: the rule part (loading tip texts never give the way) is a text check, not a picture.
- W141 / W145 / W105: need a campaign profile standing at C5_1 (planted or saved), else the whole campaign first.
