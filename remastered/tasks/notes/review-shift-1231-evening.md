# Second reading, 12-31 evening: wind-third-mark and ammo-film

Read only: no game, no build, no tests run. Read at wind-third-mark cf9db8b8a (diff from 212d31f43), ammo-film 8ac1b6b42.
Line numbers are those of the two branches. PROVEN = follows from the code (or the clean DLL); nothing here was seen in the game.

**Verdict: one real fault, in wind-third-mark (point 1, one-line cure). ammo-film: no fault a player would meet found; one missing guard (point 2).**

## Findings, worst first

1. **The live mission box comes back under the won box.** PROVEN (code + the two layouts calculated), wind-third-mark
   - Where: `plugins/c47menu/src/badass.rs:248` (a caller the change did not touch). With hud_couch on, `ba_live_draw` stays away while
     `sw_open()`. After the win the state is 2, so `sw_open()` is false, but the box now stands 1 s longer (`second_wind.rs:122` won_draw).
     The two other callers (clear.rs:299, overlay.rs:140) ask `sw_sign_up()`, which was extended; this one was missed.
   - The player sees: in the second after the third headshot the time / statistics box pops up half behind the "SECOND WIND" box (it is drawn
     first, `rt_draw` before `sw_draw`), its upper edge sticking out, its lower lines covered; then the won box goes.
   - When: second_wind + second_wind_sign + hud_couch + LiveTimer or LiveStats (all off by default). Calculated from `hl_pure.rs` stats_place
     and `swsign_pure.rs` layout, text widths estimated at 0.56 of the font height:
     1920x1080 Large with statistics: won box y 242-402, statistics y 220-289; TV: timer alone too (262-329 against 282-431).
     1280x800 and 640x480: with statistics already at Auto. 16:9 at Auto: no overlap. Without hud_couch: none (the box ends at 0.10).
   - Cure: `crate::second_wind::sw_open() || crate::second_wind::sw_sign_up()` in that line. Keep `sw_open()`: it also covers Sign=0.
   - Test: a line in `test_wind_couch_static.py` that badass.rs asks `sw_sign_up()`.

2. **make_pool sends 47 a message without the project's own check.** PROVEN that the check is missing, GUESS that a player can meet it, ammo-film
   - Where: `plugins/c47menu/src/ammo_take.rs:76-78`. The rule at `checkpoint.rs` hero_ids_ok: while a load's restart is between two scenes, the
     message table is another one, and an item message then reached 47 as a different message and ended the game. `inventory()` refuses in
     that case and gives 0 items, but `ammo_only` (lines 100-104) still adds the items in his hands, so a twin can be found and make_pool goes on.
   - The player would see: a crash if a pickup's grab falls into the start of a load. Very narrow.
   - Cure: first line of make_pool: `if !crate::checkpoint::hero_ids_ok(nv, this) { return; }`. The pool is then missing, the read-back gives 0,
     and the game takes the gun: nothing is lost.

3. **The `--pool` case never runs by itself.** PROVEN, ammo-film
   - Where: `tools/tests/test_ammo_take.py` (`"--pool" in sys.argv`); `tools/owed_games.txt:110` and run_all start it without arguments.
   - So a fault only in the usual case (47 has spare rounds already; e.g. a cure that zeroes the pool every time) would pass the nightly.
   - Cure: a second owed line with `--pool`, or both cases in one run.

4. **The won second is tested only in the plain picture.** PROVEN, wind-third-mark
   - `tools/tests/test_second_wind_sign.py` has no hud_couch and no live box (why point 1 got through). Pause, laptop, load and death inside the
     second are unit rows of `won_up` with ready-made true / false values: they would pass if `won_draw` worked those values out wrongly. Reading
     them, they are right (below). The branch's note says "not played" itself.
   - Cure: one run with HudCouch=1, LiveStats=1; one that kills 47 at about 300 ms and wants `c47menu_sw_test 33` to stop counting.

5. **`arrived()` has no test.** PROVEN, small, ammo-film
   - `ammo_take.rs:83`. It is pure code in a file that is not compiled for the host tests; the "nothing arrived" way (counter 9) has never run.
     By reading it is right: the clip and the pickup's item are untouched before `return false`.

## Checked, no fault found

Second wind
- New mission, restart, load: `sw_draw` clears SW_WON_T when the state is not 2 or the mission copy changed; `won_draw` also ends it while loading.
- Pause: the box goes after 250 ms without a mission frame and does not come back. In those 250 ms it can stand over the pause menu, as the
  open window's box already does.
- `sw_draw` not called for a while (curtain, Alt-Tab): `sw_sign_up()` stays true meanwhile, but the next call ends it by age.
- 47 dies in that second: the box goes, the death is a normal one. Saving is allowed again at once, with his health already given back.
- Beat mode: the song's state is 2 before the box is drawn, so no beat light is left in it. No pop, no flash (age = FLASH_MS).
- Seven or eight heads: all are marked, the counts agree.

Ammo (engine functions read by address; the vtable slots read from the clean DLL agree with the brief: 0fd9fdf0, 0fd9fed0, 0fd9ff80, item
0x464 = 0fdac8d0, weapon group 0x4b4 = 0fdaf860, 0x4cc = 0fdaf8a0; the argument counts in test_signatures were not run)
- A pool with rounds of its own: a new ammo item's count is set to 0 where it is made (0fdab130), and make_pool sets 0 again.
- A pool with a top limit: there is none. The setter (0fdade10) stores the number as it is, so all rounds arrive or none.
- Pool already there: make_pool returns at once. The engine's own add (0fcf4540) also joins a second ammo item to the first, so no double pool.
- Two guns or one in each hand: both use the one pool of their ammo; the rounds are added once.
- An item without a weapon group (0x464 gives 0): no pool, reserve reads 0, nothing arrives, the game takes the gun. No crash.
- A gun that uses no ammo, or the infinite ammo cheat: the reserve reads 999 and the floor gun is emptied; 47's own gun is endless then, so
  nothing is missed. The cheat has no "off" in the engine.
- "Give all" really sets 999: 999 + clip is stored and counted right.
- Save and load after it: a save reads the reserve through the gun, and the load already makes missing pools (checkpoint.rs ammo_pool).
- NOT PROVEN: pistols, rifles, shotguns in the game (the test has only the Uzi).

## Merge check (git merge-tree, no branch written)

Tips: b9-prep 331d3220f, wind-third-mark cf9db8b8a, ammo-film 8ac1b6b42, limo-play 0909e9ad2, died-home 33d6af56e, basement-film 85910a4e8.

- b9-prep with each of the five: clean.
- The five with one another, all ten pairs: one clash.
  - **ammo-film + limo-play: `tasks/notes/limo-quiet.md`** (both added it). Take limo-play's whole file: ammo-film has the first version,
    limo-play the same one carried on with the game proof.
- All five one after the other onto b9-prep, in the order asked: the same single clash, at limo-play; died-home and basement-film clean after it.
- In the joined tree every changed .py file parses, and features.ini, build_mod.py and the installer labels hold limo_driver_quiet once each
  (both branches bring it). Not built, no tests run on it.
- Point 1's cure is in badass.rs, which none of the five branches changes: no new clash.
