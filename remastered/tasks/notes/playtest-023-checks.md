# Playtest 023 full checks (main 18b3262, 2026-12-10 night)

53 tests, each run twice, one game at a time (tools/test-results/checks-023/run.sh; logs and results.tsv there).

- 49 pass both runs.
- keys_page: FAIL x2. The cause was the test, not the game: the Mod & controller page has 3 more rows
  (live timer, live stats, slow-mo meter), so the "All mod keys >" button moved down. The test's click is moved; it PASSES now.
- elevator_knife_exit: FAIL x2 on main. The test sometimes followed the wrong knife (the game was fine). Fixed by elevator-knife-fix 72a51b3 (merged): passes 3/3; knife_flight and throw_hits pass.
- saves_respawn: run 1 failed with "remote call timed out" (test harness), run 2 PASSED. Flaky; watch it.
- garrote_camera: FAIL x2, known from before the merge (47 ends turned ~101 deg vs the camera's ~77). Not a 023 blocker; after 023.

## Ship for 023 (2026-12-11 midday): failures found by make_playtest quick, rerun ALONE
- Installer left out LoadScreen/Silverballer.c47tt: fixed a78868e (package_nexus + build_mod ASSETS).
- Pass alone (load flukes): first_person_pitch, loadscreen, rating_targets.
- Known env/flaky, on 022's --known-fail too: eax_variants (no wave device), graphics_resolution (crash history).
- Real, routed:
  - controller_menus: B in Options no longer goes back -> A2.
  - options_ingame (dot off), pause_difficulty (label drawn): pixel checks, CRT on HUD suspected -> A2.
  - menu_overlap (page mod rows 32/99 overlap), options_menus (hang/timeout): the 3 new Options rows -> badass session.
  - pickup_head_follow: head stays turned after a pickup; HeadFollow=1 is the 023 default, test likely outdated -> movement session.
- test_loadscreen (2026-12-11 afternoon): flaky alone, ~1 in 3. Two causes: (a) the turntable runs on the wall clock and
  lockstep can pass 0.5 s game time inside one turntable frame - the test now also waits 0.5 s real time (fixed);
  (b) in the failing runs the curtain is no longer active when checked ("active 0, curtain frames 10"): ls_show called
  mid-level, something (likely the play-started fade/hide added 2026-12-10, 16bdcc6/b73d4d1) takes it down again. Real
  loads call ls_show during a load, so probably test-only; on --known-fail for 023 with this cause; owner of the load lane
  to confirm (task: make the test show the curtain the way a load does, or find what hides it).
- test_first_person_run: failed under ship load, passes alone.
- Ship 023f (2026-12-11 ~15:30): options_pad, playtest_debug, rating_targets failed under ship load, PASS alone.
  respawns (47 not found after Enter on the respawn) and saves_all_levels (C4_1 bodies > 1 m; C4_3 save fail + hang)
  fail alone -> saves session.
- Ship 023g: checkpoint failed under ship load, PASS alone (also PASS twice in the full checks) -> --known-fail for this ship.
- Ship 023h: menu_overlap failed under ship load, PASS alone (after options-rows-fix) -> --known-fail for this ship.
- Ship 023i: native_gfx_rows, options_pad, rating_targets, saves_alert failed under ship load; all PASS alone -> --known-fail for this ship.
- Ship 023j: saves_c1_4 FAILS alone (the Madam offers Talk after a load; load error 128) -> saves session. 023 waits for it.

- 027 ship: test_death_reload FAIL 70 s, "remote call timed out" (inject.py) mid-run; passes ALONE (exit 0, all 6 checks). Load flake -> --known-fail for the 027 rebuild.
- 027 ship #2: test_menu_keys FAIL (Shadows ini unchanged). Alone: 2 of 6 pass with the HEAD c47menu.asi; the 020/022/023/026 plugins passed 4 of 4 (same ini). Failure shape: after Options opens the MousePointer sits at (0,0) and Down x2 is lost (Right then lands on Sound & Music). Listed flaky before (ship-speed.md). -> --known-fail for 027; investigating (plugin diff since 026 = Armory sword row + NICE name only).
- menu_keys cause found: c47menu PTR_CACHE handed out the freed MousePointer of the previous screen. Fixed in 18e3407 (merged 85c0fd5, after the 027 build): 5 of 5 alone. Take test_menu_keys off --known-fail from 028.
- 028 ship: test_badass_rating FAIL 343 s, "remote call timed out" mid-run; passes ALONE. Load flake -> --known-fail for 028.
- 028 ship #2: controller_menus, controller_rebind, first_launch FAIL in the run, all PASS alone (flakes). test_dual_quickkeys FAIL alone too: it hard-codes GunDerringer2 as the second pistol; with the playtest preset (armory) the menu order differs and it picks Beretta SD (menu order, correct). Test brittle -> --known-fail; A2 to read the menu row list like test_quick_items.
- 028 ship #3: test_hud_toggle FAIL x2 alone = real: hud_edges re-placed the F4-hidden HUD on screen. Fixed (hud-toggle-fix), PASS x2.
- 028 ship #4: alpha_coverage (A2 flagged noise, PASS x2 alone) + checkpoint ("remote call timed out", PASS alone) -> --known-fail.
- 028 boot check: first run 12/13 "game exited during startup" (likely another game overlapping, A2 was just freed); re-run alone 4 jobs: all OK (2 retries on load).
- 028 first boot-check crash: A2 ran no game 09:50-09:56, saves session idle -> cause unknown (first boot of a fresh copy?). Watch the next --check.
