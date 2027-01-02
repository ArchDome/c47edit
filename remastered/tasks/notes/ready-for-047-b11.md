# What 047 can turn on: b11's own additions

Written 2027-01-01 18:2x by A3, by reading only (coordinator 18:1x). This is the companion of A2's page
(J:/GameDev/C47/tasks/notes/ready-for-047.md, join13 only); nothing on that page is repeated here. laptop_news and
searchlight came into b11 too (join11), but they are on A2's page (lines 11 and 10).

What is listed: switches that ship "no" (or that the 10p preset has no) and whose work b11-j12 carries beyond the bundle base
83e2f24a1, or whose rows A3 ran on b11 builds. Same reading as A2's page:
- Minutes: the test's cases at about 3 minutes a game ("guess"), or from the logs named.
- Build: B13 = b11's build 13 TEST install (mod/features.ini with b11's 12 local test switches; DeathLoad=0 there, so a
  row that loads or dies runs with C47_FULL_INI=1 C47_PLAYER_PRESET=1 = playtest047, tools/re/full_ini.py).
- A switch goes "yes" in tools/presets/playtest/playtest047.ini only with a green row on build 13 or later and the player's
  road (the ROAD line says "the player's road"); one commit per switch naming the row's log (FORTY7_DIFF in
  tests/test_playtest024_preset_static.py grows with it).

## Status now: no b11 switch has such a row yet

Rows found on this PC (a3-keysrow/tools/test-results) are on build 10 (3dd677be5, b11j10/rows) or statics. None is on
build 13 with the player's road, so nothing goes into playtest047 today.

## The list (cheapest first)

1. hideout_desk (needs hideout_between, hideout_hub: no in features.ini, hideout_hub yes in 10p)
   - Player gets: at home a desk laptop opens the next mission's briefing on its Equipment page and leads on to it; the
     title's Continue comes back to the room.
   - Test: test_hideout_desk.py (one game at home). About 3 minutes, guess.
   - Last green: b11j10/rows/home_desk.log, PASS, build 10 (3dd677be5), 01-01 06:27. Due again on build 13/14.

2. hideout_hub + hideout_between (the trip home and the room)
   - Player gets: the mode page (Campaign / Free Play / one life); between missions 47 goes home.
   - Test: test_hideout_trip.py (OP build on A2's page line 15 names its old row); the home rows of b11j10 (home_trip,
     home_wall, home_menu_load, home_death) ran through test_lib.py.
   - About 12 minutes for the four, from runs (b11j10, 06:0x-06:3x).
   - Last green: home_trip / home_wall / home_menu_load PASS (build 10, 3dd677be5), home_death PASS (38779a701).
   - The lifts at home (a2-lift-locked, no switch of its own): lift_locked13b on build 13: H1-H7, T2, M2 ok; T3 (training:
     47 died from a fall with god on after car B came down) and M3 (C5_1 LiftB_201: the car did not move in 10 s) red,
     cause open. The 15p control of M3 (lift15p) runs now.

3. hideout_rack (needs hideout_between and armory)
   - Player gets: at home a rack with every gun the profile brought home, ammunition beside it, a knife always.
   - Test: test_hideout_rack.py (one game at home). About 3 minutes, guess.
   - Last: b11j10/rows/home_rack.log has no verdict line (stopped); no green row.

4. dummy_shoots + hideout_courses (the courses at home)
   - Player gets: timed courses at home; dummies that shoot back (a hit costs 2 s), fall and get up.
   - Tests: test_dummy_shoots.py, test_courses.py. About 6 minutes, guess.
   - Last: b11j10/rows/home_dummy.log FAIL (build 10), cause not read here. Red stays red until shown the player's way.

5. armory (10p: yes already; needs profiles + rating)
   - Player gets: a weapon brought home is for sale in every later shop that has it.
   - Tests: test_armory.py, test_armory_groups.py (+ statics). About 6 minutes, guess.
   - In 10p / 047 already: listed only because b11's TEST install has it off; the home rows above lean on it.

6. c11_start_back (no line in features.ini yet: build 14 commits it, held/commit13/stage_features.sh)
   - Player gets: the C1_1 start spots put back (start spots m1, build 14's closed list).
   - Tests: test_c11_start_game.py (rows a..), patches/patch_test_limo_once.py's limo row. About 9 minutes, guess.
   - Last green: none yet (build 14 not built).

7. elevator_body_ride (10p: no; two ini lines hang on it: [Elevator] BodyRide and c47turn [Physics] KeepMoved)
   - Player gets: a dragged body rides the lift with 47 and stays where it was put.
   - Test: test_elevator_body_ride.py. About 6 minutes, guess.
   - Known (features.ini): BodyRide=0 with KeepMoved=1 drops the body down the shaft - switch it only here or in a preset.
   - Last green: none found on this PC.

8. helicopter_hunt (C1_1; needs the plugin sight of build 15)
   - Player gets: the helicopter searches the roofs and the park, attacks only after its gunner has seen 47 for about 2 s.
   - Tests: test_heli_hunt_game.py, test_heli_units_game.py (+ statics). About 15 minutes, guess, plus build 15.
   - Not ready: the script sight (cure v) is held, not committed; the plugin sight (heli.rs, review in A3's held
     heliplug/REVIEW.md: HULL_BOTTOM_LOCAL still a placeholder, hull() must not count a cut scan) goes into build 15.

9. bloody_outfit (needs suspicion; joined as join12 d0e390245 "off")
   - Player gets: wounds on 47 and blood on what he wears; guards within 10 m who see blood grow suspicious faster.
   - Test: test_bloody_outfit.py. About 6 minutes, guess.
   - Last green: none; the join note says WIP. First a static + one game.

10. pablo_fight, high_places (both on the coordinator's 10p off list; b11 tests them locally)
   - pablo_fight: Pablo fights back, runs to his desk low on health (needs script_size_limit). test_pablo_fight.py
     (+ static). "Not seen in the game yet" (features.ini). About 6 minutes, guess.
   - high_places: the world stays drawn up to the level's boxes; room boxes at C2_1, C2_2 and C1_1's east road edge.
     test_high_places.py (+ static, probe_high_places_cost.py). About 6 minutes, guess. G26 (the sky at C1_1's east
     edge) is parked: the placed look of 01-01 proved nothing (a roof spot, fence colours).
   - Off in 047 unless the coordinator takes them off that list and a row is green.

## Sums (guesses)
- Lines 1-5 (home): about 30 minutes of game on B13 with the player's preset, 7 switches (armory already on).
- Lines 6-10: about 48 minutes, plus build 14 (c11_start_back) and build 15 (helicopter_hunt).

## Proven / not proven
- Proven by reading: b11's features.ini against 83e2f24a1, the tests on disk, the logs named (verdict lines read).
- Not proven: every minute marked guess; any of these on build 13 with the player's road.

## Update 01-01 20:5x (A3, after build 14; reading only)
- Build 14 (b11-j12 9d87571ab + the closed list, playtest047 preset) exists; its rows (b11j14/rows) were the load rows, not
  switch rows. So still no b11 switch has a green row with the player's road on build 13 or later: nothing for 047 yet.
- Line 6, c11_start_back: test_c11_start_game.py on build 14's install died at start twice (3.8 s and 3.6 s, 0xc0000005,
  ExitProcess from hitman.exe+0x021bf, before any step). It repeats: red, cause open. The test starts in its own private copy
  of C1_1.zip with a stub script; whether the stub or the level is at fault is the next read (a crash-catcher run in build
  15's rows).
- Line 8, helicopter_hunt: HULL_BOTTOM_LOCAL baked from the levelmap = [2, -198, -217] (the cabin's bottom centre in
  Helicopter_HighPoly's own frame; C4_1's Helicopter_02_HighPoly is the same model); hull() no longer counts a cut scan.
  Both in A3's held draft (heliplug/heli.rs); not in build 15 (b15-kept carries the kept print, the load lines, the
  briefing cure). Wiring after build 15 leaves the tree.
- Minutes unchanged.
