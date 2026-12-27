# saves-fix (2026-12-23): coordinator review of the merged saves menu

Branch saves-fix from main adf886bb. Commits by ArchDome.

1. **A refused main-menu load changed the profile.** saves.rs `sv_menu_load` set the save's difficulty and zeroed
   SV_USED / SV_RESP_USED before `sv_load_from`. Now it does both only after the load is accepted. sv_load_from
   with how >= 2 only arms the menu route (checkpoint.rs ck_menu_start), so the mission hasn't started yet.
2. **Old saves (041 and older) listed as "????".** They stay "????" for 042, by the coordinator's fallback.
   - A save's fingerprint is not one per mission: 041 has m8ceb25a8 and meec63c8b, both C1_4.
   - b33f8a0a read the mission from the save file instead (the most common "Cx_y_" prefix in its first 32 KB).
     The second review showed that is wrong for C4_2 (its people are named C4_1_), C5_2 (no C5_2_ names at all),
     C0_1 and C1_1, because every level pack carries a common C3_1 / C5_1 / C2_2 block.
   - The scan is removed. A scan that works would count only the Live section and map those levels by a name of
     their own. Not done: a later branch.
   - Instead:
     - (a) a guard, by MISSION, not by fingerprint. A mission's fingerprint changes as it runs: 041's
       m8ceb25a8 (12:03) and meec63c8b (20:51) are both C1_4, same build, both diff=1 in the header, and
       m8ceb25a8 is also the tests' C1_4 start autosave (_00). The first guard (2c48087e) compared prints and
       would have refused correct loads (re-review 12-23).
       - checkpoint.rs phase 2, right before the replay, for a load that came through the menu route:
         CK_MENU_LOAD = the row the route went for. If level_row of the reached mission differs, it gives up
         with CK_END_LEVEL (9).
       - saves.rs checks CK_END_LEVEL FIRST (before the LoadDoneCheck=0 pass-through), then says "Unknown
         mission" and sets sv_err 0x90a.
       - levels.ini's key is removed only when the reached mission's fingerprint IS the save's
         (CK_NAME_WRONG: the name was wrong). A route that went wrong keeps the name.
     - (b) at every fresh mission start (WM_SV 6, the scene baseline, game thread) levels.ini learns the
       current fingerprint -> mission. It skips the write when the value is unchanged.
     - (c) "cache unknown" is not needed without the scan: the list only reads levels.ini.
     - Every failed main-menu load (CK_END_LEVEL, other replay give-ups, the load budget, step 4 timeout)
       puts back SV_DIFF, SV_USED and SV_RESP_USED as they were before sv_menu_load (sv_menu_undo). The
       profile's difficulty (rp_set_difficulty) is only set when the load is done, so it never changed.
3. **Level-list row.** menu_screen needs >= 12 shown rows and clicks row mission+1 sorted by height.
   test_saves_all_levels notes that the test profile shows C5_1 greyed out (the keyboard skips it), so the list
   keeps 13 rows. F9 inside a mission uses the game's own restart, not this list, so the all-levels C5_2 passes
   prove nothing here. test_saves_main_menu_load_c5 (C5_2, the last row, under the greyed C5_1) does.
   If a save's mission is greyed out on this profile, the route clicks a dead row. The guard stops a wrong mission.
4. **Game over.** No wiring: sv_open_load_list needs DH_HELD, so the game-over screen keeps sv_gameover_load.
   Gameover session told.

Tests:
- test_saves_main_menu_load is now main(level, guard=False).
- New: test_saves_main_menu_load_c5 (item 3).
- New: test_saves_main_menu_load_guard: c47menu_sv_skip 2048 makes the route click the row below (C1_3 for
  the C1_2 save). Expects sv_err 0x90a, levels.ini still "=C1_2", the plugin's difficulty back to 1 (the save's
  is 0), and the game alive.

## Test run 12-23 08:17-09:40: the main-menu route starts the profile's highlighted mission (NOT fixed)
- run_all saves_main_menu_load: guard PASS; C1_2 and C5_2 FAIL (both also failed alone).
- First cause found: the worktree's fresh build_mod install has the clean profile (mod/test-setup/Hitman.sav),
  whose current mission is C1_1. Main's install profile was rewritten at 07:12 by some test game; its current
  mission is C1_2. With main's profile C1_2 PASSES (4 cm, hp 70, Uzi) and C5_2 still lands in C1_2.
- Real cause (button log every 0.4 s during the route, probe in the scratchpad): only 3 clicks happen.
  Start game; the profile-row click opens the list at once; the mission-row click starts the HIGHLIGHTED mission at
  once. Ok is never reached. Headless menu_click (cursor walked there by posted WM_MOUSEMOVEs) DOES select a row
  (probe: click on C1_4 highlights C1_4, nothing starts).
- So main's Q52 load (main menu) only ever reached the profile's current mission. The guard (CK_END_LEVEL) turned
  that into a refusal; without saves-fix a save replays in the wrong mission.
- Tried (b7c41d05, reverted): one posted 1 px WM_MOUSEMOVE after put_cursor via lk_post, with load_lock letting
  the plugin's own moves through. No change: still 3 clicks, clean profile still starts C1_1. Next: read the
  game's cursor (menu root +0xd6/+0xde) and the list's selected entry around each route click; compare with a
  headless menu_click; or a bigger walk-in move (0.32 px of cursor travel may be below what the game acts on).
- Lint: the C5_2 / guard wrappers now exit with main()'s verdict (lint_tests no-fail-path).
- Test env note: main's test passes only because of its drifted profile. Fresh worktrees fail it without the fix.

## Follow-up (not in this branch)
- The fingerprint drifts during a mission (above). In-mission lists (F6/F9) find saves by the CURRENT print
  (saves.rs sv_list(level_print)), so a save made after a drift may not show, or F9 may not find it, until the
  print is back. Not checked which scripted events change it. Needs a probe: c47menu_ck_prints over a
  playthrough in C1_4, a C4 level and C5_1.

## FOR PLAYTEST (eyes-on)
- Main menu -> Load game: your saves from 041 still show "????" (their mission is unknown). Play that mission once
  in 042 and they should get their name, if the fingerprint is unchanged.
- 041 saves load into 042's levels: if build_mod added actors, a level's fingerprint can differ between builds.
  An old save whose print 042 never produces keeps showing "????" even after its mission is played.
