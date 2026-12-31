# a2-hideout-week: the hideout week on paper (12-31)

Base: branch a2-hideout-week at dde8a35c3 (join2's head: ca3e9cad0 + c11-blind + load-clock + footprints + b11 cures a/b/c +
wheel-all-guns + b9-prep 661994779). Reading only: no build, no game, no code changed.
Read: the Coordinator's four notes in C47-comms (hideout-week-walk.md, hideout-between-missions.md, hideout-courses.md,
course-shots-1231.md), our notes (a2-hideout*, hideout-week2-gaps, hideout-walk-11h, a2-read-course, a3-ending-standard,
ending-alley, b11-pile), the looking list (a2-look-runners: GAMES.md G4 and G10, a2-look-g4), reds_all_builds.txt,
b10_runlist.txt, b9_night_one_life.log and TO_A2 / FROM_A2 (read only), and the switches in mod/features.ini and the presets.

"SEEN" below = a named log or picture of a game run. Log paths with bN are A3's PC logs
J:/GameDev/C47-wt/join-11h2/tools/test-results/j11h2/bN/runs/ (named in hideout-week-walk.md and reds_all_builds.txt).
Every test wins its mission by a shortcut (debrief.end_well) except test_win_home_twice. Build 10 ran the new hideout cases
(b10_runlist rows 1-26); only two of their logs reached us (hideout_death, night_one_life, both with reds). Build 11 (this
head) has run nothing yet.

## For the Owner, in short

- The room works. 47 comes home in his suit, reads today's paper at the desk and old ones on the wall, saves and loads there.
- The trip works in tests. After C1_1 and C1_2 a won mission leads home and the laptop leads on. It has never been seen after
  a mission really played to its end: the one test that plays C1_1 by hand lost sight of the newspaper.
- The shooting course is built (a fast maze with dummies that shoot back, and the slow range). It has never been finished
  with real shots. The best real run hit 20 of 24 targets; most misses were the test's own aim.
- The standard ending (up the cellar stair, the doors open, into the sun) played in a game: 11 of 11 checks. At the campaign's
  end (after C5_2) the night hideout, the stair and the film each worked in some run, but never all in one green run.
- The playtest preset the Owner plays has the trip on, but the course, the rack, the desk page, the night ending and the film off.
  A player who plays C1_1 today comes home to a room with papers and a laptop, and nothing to shoot at.

## The four parts

| part | works and SEEN (log / picture) | built, never seen | missing for a player who plays C1_1 to the end and lives with it |
|---|---|---|---|
| 1 the room | Room loads, 3 doors open, stops at desk / bed / crate: hideout-b run 12-27, 15/16, pictures 0_overview_home.png, 3_gun_room.png (C47-comms). Arrival in his suit, arrival line once: b8 first_hour_game.log PASS. Desk paper, wall paper, F5 / F9, pause: b8 hideout_trip.log PASS 195/0. Wall: dbsp/r4_wall_cured.log 31/0 (12-29). Rack shows what he owns: b8 hideout_rack2.log, 74 checks, 0 FAIL. Desk page: b3 hideout_desk.log 165/0 | Rack and desk on b9 / b10 / b11 (not run since b8 / b3). The rack's line "this gun stays home" (c1d5c9406). Score page row on the desk (score_pages, ships no) | Rack and desk are off in the Owner's preset (playtest025_10p): the gun room holds the training's three pistols. Papers are cards, not things he picks up (Owner's wish, not built). Texts English only |
| 2 the trip there and back | Won C1_2 -> paper -> pages -> Go home -> room -> laptop -> C1_3: b8 hideout_trip.log 195/0. From C1_1: b6 new_player_e2e_desk.log 28/0. Next mission skips home: b8 hideout_trip skip. Death at home by day comes home: b8 hideout_death.log visit1 / visit2 rows. Menu load of a home save: b6 hideout_menu_load_en.log 61/0 | All on b10 / b11: home after the 10 other missions (--from all), keyboard and mouse on Go home (skip --keys), held Esc goes home (lean_route --between), death / respawn / F9 then home (died), gun bought after home (shop), second visit (twice), menu load of a mission save. Dead at home + F9: the curtain cure 80a99a921 (A3 reports green, no log named; b10 hideout_death.log still red without it) | **A mission played by hand has never reached the newspaper** (b8 win_home_twice.log: "the paper is up after the won end" red, cause open, likely the test's walk keys). The pay page's sounds red in every run; test_menu_gt_pay_rating never passed |
| 3 the shooting course | Maze run with dummies firing (49 shots), all 24 targets up, lap 2 passed with time and score (targets dropped by the test): b2 course_walk.log PASS (12-30). Real shots: b9 course_real_shots_bend1.log, 2 tries, the run ends, 20 of 24 hit, not passed; film tools/test-results/course_real_bend1/run.mp4 (b9). b7 / b8 logs in C47-comms (20 of 24 each) | One click = one round and the first-person edge start (first-bend-7, in b10 and here); the test shoots only with the eye's ray on a target that is up (1d5958bf7). The maze's 24 targets by the engine's byte (test_maze_course: red 12-29, not run since). Dummies on the built hideout (test_dummy_hideout_built: green only on a pre-merge build). Par / gold from the real chain, the range clock, the 3 moved targets | **No run has ever passed with real shots.** hideout_courses and dummy_shoots are off in the Owner's preset. Rounds for a full run come from the rack's boxes (rack off) or the training's pistols: a fresh profile's ammo for 24 targets is not proven. Records are seen only after a run and on the desk page |
| 4 the standard ending | Day stair film: test_ending_stair 11/11 in three runs (ending-alley.md rounds 3-5, 12-29 / 12-30; pictures tools/test-results/ending-stair-game/stair_film_*.png). Stair and leaves in the game: c51-status hideout-room-b-game/film_S3_15.5 ... film_9a_where_he_stopped.png (12-27). Night hideout after C5_2, F5 refused, a death there is the ending: b9_night_one_life.log (C47-comms) rows 1, 2, 5. Stair -> "Walked into the sun" -> film -> title: b4 epilogue_end.log, every row ok, verdict FAIL only on the test's own count | The film's own end (last_frame), the stuck-film cures (880deec2d) and b11 cure 4 (skip only by a fresh key after 0.5 s). The epilogue count cure. The white page with the case (b10 night_one_life.log: case and "Died at home" rows red) | epilogue, ending_film and ending_film_stair are off in every preset the Owner plays; died_page is off in playtest025_10p. With epilogue on but ending_film off the stair cuts straight to the menu. Nothing above the hatch but our alley; night is only a name (a3-ending-standard.md) |

## What is still red or never ran, in player order (from the Coordinator's notes, checked against this head)

1. W1: the paper after C1_1 won by hand (test_win_home_twice). A test fix is on paper (hideout-week-walk W1): the walk stops
   pressing keys when c47menu_paper bit 27 rises. Not written yet.
2. W2b, W4, W7, W13, W14, D5, D5b, D9: cases written (a2-hideout-tests d285ce7fa, in this head); run on b10, results not here.
3. W3: the pay page's sounds; test_menu_gt_pay_rating (--res 640x480) never passed.
4. D7: dead at home + F9: b10 red; the cure 80a99a921 is in this head, its log not named.
5. Course: never passed with real shots; test_maze_course and test_dummy_hideout_built not run since their cures.
6. Ending: test_ending_film_hideout (the film at the NIGHT stair) b1 VOID, never run since; test_epilogue_end last ran b4.

## The steps: "a player can use it from the first mission on"

Each step is half a day at most, has its test and ONE picture for the Owner, and the order shows something new every day.
All runs are A3's on the PC, on build 11 (this head), with the TEST install of a2-look-runners/TEST_BUILD.md (playtest025_10p
plus hideout_between, hideout_courses, dummy_shoots, epilogue, died_page, ending_film, ending_film_stair; add hideout_rack and
hideout_desk). Nothing here is new: each step is a test, cure or decision already on paper.

| day | step | what | test (command from tools/) | the one picture |
|---|---|---|---|---|
| 1 | 1 | The won way home on build 11: room, papers, laptop, from C1_1 | test_hideout_trip.py (old cases); test_new_player_e2e.py --desk 1 | 47 in his room on the first visit, the arrival line on screen |
| 1 | 2 | W1: the test fix in test_win_home_twice (walk stops at paper bit 27; A3's file), then the run | C47_AUTO_LAPTOP=0 test_win_home_twice.py | the front page after C1_1 won by hand |
| 2 | 3 | The trip's choices and the other missions: keyboard / mouse on the row, held Esc goes home, home after all 12 | test_hideout_trip.py skip --keys; test_menu_gt_lean_route.py --between; test_hideout_trip.py --from all | the Mission Rating row "Go home / Next mission" chosen with the arrow key |
| 2 | 4 | Deaths and loads, then home again (dead F9 with 80a99a921) | test_hideout_death.py visit1 visit2 dead_f9 dead_f9_one day_accept_nosave; test_hideout_trip.py died; test_hideout_menu_load.py mission | 47 standing in his room after F9 as a dead man (not the padded cell of dead_f9_b8.png) |
| 3 | 5 | Rack, desk and the shop after home; a second visit | test_hideout_rack.py none some; test_hideout_desk.py shop; test_hideout_trip.py shop twice; test_home_saves.py pro normal visits old_menu | the gun room's rack with the gun brought home from C1_1 |
| 3 | 6 | The course with real shots, with first-bend-7 and the eye-ray test cure in. If red: the per-click log line of course-shots-1231.md decides between test and mod | test_course_real_shots.py --bend 1 | the course's end line: time, score, best kept |
| 4 | 7 | The maze's lists and the dummies on the built hideout; one target timed (a2-read-course P1) and a look at the 3 moved targets (P5) | test_maze_course.py; test_dummy_hideout_built.py; test_course_walk.py | a dummy turning and firing in the maze (G4-6) |
| 4 | 8 | The Owner's look at the hideout, one command | python tools/look/g4_c1_2_hideout.py (branch a2-look-runners) | G4-5, the 3-2-1-GO at the maze door |
| 5 | 9 | The day stair film on build 11 (stuck-film cures, fresh-key skip) | test_ending_stair.py; test_stuck_film.py | stair_film_032.2.png: up the stair into the sun |
| 5 | 10 | The campaign's end: C5_2 won -> night hideout -> stair -> film -> title; a death there -> white page -> title | test_epilogue_end.py; test_ending_film_hideout.py; test_night_one_life.py campaign freeplay (or tools/look/g10_c5_ending.py) | the campaign page saying "Walked into the sun" |
| 6 | 11 | The Coordinator's decision: the switches whose tests went green go into the player's preset (the rule: a red game test = its line goes out; ending_film only after A3 has seen it) | test_plugin_defaults_static.py; test_playtest024_hideout_preset_static.py; test_features_help.py | the Owner's own: C1_1 played by hand, then home |

Order reason: days 1-2 make the trip sure from C1_1 (it is on for players already), day 3-4 give the room something to do
(rack, course), day 5 the ending, day 6 the preset. Step 2 is the one that proves the Owner's own case; if it stays red after
the test fix, it is a mod fault in the played win and goes first on day 2.

## Not in the steps (on paper, but more than half a day or a wish)
- Papers as things 47 picks up and holds (hideout-between-missions.md): cards today.
- The hub at the start (title -> profile -> hideout) and campaigns per profile: the mode page and Continue-home exist; the rest not.
- Course: a cheeky line after a bad run, a layout that changes with the record; loading tips are a separate feature.
- Ending: real sunlight in the engine, the night lit as night, the case held in the film.

## Proven / not proven
- Proven by reading: which logs and pictures name each SEEN row above; the switches of every preset; which cures are in this
  head (80a99a921, 891d1bf04, ae9687b9c, 1d5958bf7, 6c1f42d6e, 880deec2d, ca66746ac).
- Not proven: anything on build 10 or 11 that did not reach us; the b8 / b6 / b4 greens hold on build 11; the minutes of each
  step (guesses). Only a game can show: the played win's paper, a passed course with real shots, the film at the night stair.
