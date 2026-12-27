# Flake audit, 2026-12-20 04:00 .. 12-23 03:00 (account 3, J10)

Data: tools/test-results/history.jsonl (63 runs, 1553 rows: 75 FAIL, 54 FLAKY, 22 NORUN), nightly_20261221.txt,
nightly_20261222.txt + _full.txt, the last failing output per test in test-results/failed/ (only the LATEST failure is
kept: older reasons come from the nightly files), QUEUE.md, the tests' git history. Full runs: nightly 12-21 (412 jobs,
20 F / 26 K), nightly 12-22 (414, 9 F / 12 K), ship runs 12-22 10:58 / 11:33 / 11:50. The 58 partial runs are mostly
branch work (dirty commits like f63967d+), so a failure seen only there counts as evidence, not as a flake.
No game was run for this audit; "open" items need one run after 08:00.

Categories: SLOT = slot / timeout (J7 / J7b fix it), REAL = plugin or game bug, DRIFT = golden / reference drift
(machine or an intentional change), DISPLAY = monitors asleep, TEST = test or harness bug, LAPTOP = the laptop lane
(missing input files, machine differences).

## Ranked by runs wasted (bad rows, then time)

| # | cause | cat | bad rows | state |
|---|---|---|---|---|
| 1 | RUN_ALONE tests killed while queued at the slot gate | SLOT | 10 (~3 h of game time) | fixed by J7 (unmerged) |
| 2 | laptop-only failures, passed alone on the PC | LAPTOP / DRIFT | ~17 | most now LOCAL_ONLY; 4 tests still go |
| 3 | laptop missing inputs (12-21 nightly) | LAPTOP | 10 | fixed 8b592846 + LOCAL_ONLY |
| 4 | start-up page-protection race (Q28) | REAL | ~9 | fixed 025f549c |
| 5 | Hitman.cfg item-key leak from test_options_menus | TEST | 7-8 | fixed 1ec0ef5 |
| 6 | crouch-walk right toe slide (Q16) | REAL | 5 | fixed 7075a76a |
| 7 | other test-side fixes Q12 Q13 Q14 Q15 Q17 Q21 | TEST | ~11 | fixed (QUEUE) |
| 8 | laptop 270 s / 900 s timeouts of long tests | SLOT | 4 | J7b + a budget line |
| 9 | test_foot_stance: red on every full run | REAL (parked) | 2 of 2 | owner decision 19 |
| 10 | test_saves_poison_dinner: Tzun not dead after the load | REAL? | 3 | OPEN |
| 11 | subtitle line replaced / cleared early | REAL (Q55) | 3 | likely fixed 7fbdda45 + a3-wrap |
| 12 | LOG_DENY "could not" matching a PASS line | TEST | 2 | fixed (both pass since) |
| 13 | graphics menu sizes with the wide monitor asleep (Q22) | DISPLAY | 1-3 | fixed (SKIP) |
| 14 | singles, explained | various | ~10 | see below |
| 15 | test_bino_distance: no readout after Q31 | ? | 1 | OPEN |
| 16 | test_playthrough_messy C1_4: health 111 after a load (Q18) | REAL | 1 | OPEN (Q18) |

## Details, with evidence and a one-line fix

1. **Slot-gate kills (SLOT, 10 rows).** rating_level_tag (12-23 01:24), key_presets, snapshot_hud, native_keys
   (01:24 run), menu_keys, freelook_run, menu_pointer_scan, bino_distance's wait (02:45 run), walk_directions (12-22
   22:00), crouch_toggle (20:22). All 10 are RUN_ALONE. Each failed/ file carries 7-21 "headless: still waiting for the
   slot gate (N s; another session's game holds it)" lines up to 840-900 s, then "TIMEOUT after 900 s (hung test ended;
   0 s of it queued for game slots)". So none of them hung: they never got a slot. native_keys and crouch_toggle had one
   wait credited ("waited 292 / 426 s"), then queued again for their next game.
   Fix: merge a3-queue-timeout (J7 + J7b). The timeout then counts the test's own time; the cap is 3 h.

2. **Laptop-only (LAPTOP / DRIFT, ~17 rows).** "failed on the laptop, passed alone here" for extra_sounds, feature_load,
   hunt_ai, msaa, post_bloom, post_fx, post_grade_match, saves_load_theme, startlog, subtitle_clear, weapon_sounds,
   leehong_voice (12-21); pixfmt, post_ao_bands, subtitle_hold (12-22); disarm (12-22 10:58, "refusal: no clip -> no
   drop ... RRNODISARM FAIL"), pixfmt again (11:33). remote.py LOCAL_ONLY now holds weapon_sounds, msaa, post_bloom,
   post_fx, post_grade_match, subtitle_clear, saves_load_theme, leehong_voice, extra_sounds (added after 12-21).
   Still sent to the laptop and failed there: **pixfmt (2 of 2 laptop runs), post_ao_bands, subtitle_hold (2),
   disarm (1)**.
   Fix: add pixfmt and post_ao_bands to LOCAL_ONLY as picture tests, like post_bloom. Re-check subtitle_hold after
   item 11's fix before excluding it. Leave disarm for now (1 of 5).

3. **Laptop missing inputs (LAPTOP, 10 rows, 12-21 nightly only).** FileNotFoundError on the laptop copy for
   eax_tuning.ini, handmade C1_4.zip (guard_patch_stack C0_1), plugins/.../lib.rs (loader_ready), tools/training-tips.md
   (training_tips, second_pistol_names), laptop_texture_ids. Also "No module named 'scipy'" (female_guard_slide,
   levelmap) and "Mellow Fighting.wav not found" (fight_music).
   Fixed: 8b592846 "Laptop test gaps" (12-21 04:38, after that nightly had started), LOCAL_ONLY for scipy / voices, and
   FROM_MAIN for the music preview. All of them pass on 12-22. Nothing to do.

4. **Start-up race, Q28 (REAL, ~9 rows).** Game dead at start, seen as "OSError: read failed at 1d10d0 (VirtualQueryEx
   failed; read error 299)", "game exited during startup (exit code 0xc0000005, system.dll loaded)" or "OSError: write
   failed" (WriteProcessMemory on a dying process). Tests: first_launch (12-22 nightly, 11:33 ship "round 1: first
   launch DIED"), perf_overlay, rebased_hooks (2), saves_f9_early (12-22 10:15 and 10:22: "mission not up after 90 s"
   then the read error), post_bloom (12-22 pc), post_fxaa (10:15).
   Fixed: 025f549c (merged 12-22 ~15:00; test_vp_race mutate proven), plus Q41 (headless no longer restores page
   protection from outside). first_launch has passed 6 of 6 since. Watch only: a new "read error 299" at start means a
   regression.

5. **Hitman.cfg item-key leak (TEST, 7-8 rows, 12-21 nightly).** quick_items ("ValueError: min() iterable argument is
   empty"), real_loader ("quick key 2 + click -> -"), wheel_items, shop_fill ("filled through '+'": False),
   syringe_sleep_saves ("item bar works after the load": False), weapon_sounds_live (wrong gun in hand),
   saves_many_items ("knife in hand at the save FAIL"). Probably also menu_overlap ("sound / graphics / keys screen did
   not open"; that one is unproven).
   Fixed: 1ec0ef5 (test_options_menus restores Hitman.cfg; quick_items binds its own spare key). All pass on 12-22.
   run_all's LEAK guard now catches this class. Nothing to do.

6. **Q16 crouch-walk right (REAL, 5 rows of walk_feet).** "planted toe slide median 0.27 (limit 0.2)" on crouch_d
   (tools/test-results/triage_walk_feet_1222.txt). Fixed: 7075a76a (95 % slide 0.57 -> 0.07). Nothing to do.

7. **Test-side fixes already merged (TEST, ~11 rows).**
   - keys_page: clicked the wrong row after the 31-row layout (Q13, f1e4a905).
   - pause_difficulty: own_profile patch not applied (Q12, 475da0a4).
   - take_menu_lock: camera set-up (Q14).
   - soft_shadows part A measured an off-screen texture (Q15, 62015ad2; 3 rows).
   - ingame_graphics left ShadowDetail 0 in Hitman.cfg (Q17).
   - rating_level_tag 0 slow-mo frames (Q21, 12-22 10:15 / 10:18).
   - exit_vs_crash judged a handled IsBadReadPtr fault as a crash (4c554a49, 2 rows).
   - suspicion's arrow screenshot under load (now RUN_ALONE, ca476acb).
   - body_blame followed the guard-memory rule change (049ef370).
   - casing_life: a plugin bug, really. CasingLife stayed off when HitmanDlc was rebased (fixed in 1ec0ef5).
   - crouch_pose: joint error 16-19 cm vs 8 after the 12-21 Contracts half-kneel. That is DRIFT from an intentional
     change, re-judged at 7f99b19f.
   Nothing to do.

8. **Laptop timeouts of long tests (SLOT, 4 rows).** hunt_move and jungle_chase (12-21, "TIMEOUT after 270 s in the
   laptop's signed-in session"), guard_patch_stack C4_1 (12-22 nightly, same message; 12-22 10:58 laptop FAIL, reason
   no longer kept). The laptop's limit is min(900, REMOTE_TIMEOUT 300) - 30 = 270 s of wall time, slot waits included.
   Fix: J7b. Then, if one still times out on its own time, add `REMOTE_TIMEOUT = 600` to that test (remote.test_budget
   reads it).

9. **test_foot_stance (REAL, parked; 2 of 2 full runs).** Laptop and the PC re-run both fail: "BAD stops: [(3, 30,
   28)]", toe moved while standing. Feature FootStance has been parked since 12-09. Each nightly spends ~300 s on the
   laptop plus ~300 s on the PC re-run. tasks/notes/owner-decisions-1224.md #19 recommends removing the switch + test.
   Fix: until Thursday's decision, put it in tests/QUARANTINE.txt (0 of 4 lines used).

10. **test_saves_poison_dinner (REAL?, OPEN, 3 rows).** "Tzun poisoned (dead) FAIL" in the 12-21 and 12-22 nightlies. In
    the sw-saves branch run (12-22 08:31, FLAKY) "seated / posted characters in their places FAIL" and "Unable to locate
    actor A/B". PASS at 12-22 10:15 (b2f497b) and not run since. Not in QUEUE.md.
    Fix: run it 3 times on main after 08:00. If any run is red, queue it as a saves bug (the poison script after a load).

11. **Subtitle replaced / cleared early (REAL, likely Q55; 3 rows).** subtitle_hold "a new line replaces FAIL" (laptop
    12-22 nightly, 12-22 10:58), subtitle_clear (laptop 12-21). Matches the even-tick `now | 1` wrap: a line hidden
    ~10 ms after it shows. That wrap was fixed in 7fbdda45 (Q55) and the stamp in a3-wrap.
    Fix: none, if the next nightly's subtitle_hold passes on the laptop. Otherwise send it to the PC only (item 2).

12. **LOG_DENY false hits (TEST, 2 rows).** level_journal 12-21 "FAIL(log) ... could not convert string to float: 'x'"
    (a refusal it tests) and saves_load_fail 12-22 08:28 "That save could not be loaded" (the message it checks for).
    Both pass since (LOG_OK lines).
    Fix: a test that checks for a message containing "could not" must declare it in LOG_OK when it is written. One
    sentence for tools/tests/README; no code.

13. **Display (DISPLAY).** graphics_menu "all sizes incl. widescreen FAIL" 12-22 10:15, when the 2560x1440 monitor was
    asleep (Q22). graphics_resolution's 2 partial-run FAILs on 12-21 are probably the same (unproven). Fixed with
    a SKIP when no wide display is attached (0e2f921e). Nothing to do.

14. **Singles.**
    - playthrough_messy C5_1 (12-21): 47 at y -1e6 after a load. A real bug, fixed before 041 (041 item 178).
    - throw_repeat, filter_all (12-21): not kept in detail, pass since.
    - garrote_camera: 1 of 27.
    - door_guard, remote_agent (12-21): FLAKY, pass since.
    - options_pointer "keys screen not up" (12-22 nightly; RUN_ALONE): menu input under load. 2 of 9 runs; watch.
    - wheel_items (12-22 nightly, FLAKY): RUN_ALONE "timing", so it runs beside normal tests. 2 of 3 runs bad. If it
      fails again, make it True.
    - saves_c1_4 (12-22, FLAKY): no detail kept.
    - gate_lines (12-23 02:45): the Q49 test on its branch before the merge (18/18 after).
    - The gfx-sweep partial runs of 12-21 (alpha_coverage, stencil, fog_grade, grade_keys, menu_grade, screen_sway,
      sprint_modifier, strafe_pose, crouch_turn, options_menus/pages, lockstep): branch work, all pass in the 12-22
      nightly.

15. **test_bino_distance (OPEN, 1 row).** 12-23 02:45, after a 475 s gate wait: "binoculars up: reading 0 cm, 0
    readouts". The test turns BinoDistance=1 on in its own ini (Q31 made the default 0 at efb3219b), so the switch is
    not the cause. That run's checkout is not recorded (empty commit field).
    Fix: run it once on main after 08:00. If red, look at the binoculars readout path changed since 12-22 (Q44 bar /
    fp-lookdown / native keys).

16. **test_playthrough_messy C1_4 (REAL, Q18, OPEN).** "C1_4 step 24 47 health: 111 after the load, saved [147, 147]"
    (12-22 nightly). Already a queue item. Nothing new.

## What is left to do (in order)
1. Merge J7 + J7b: removes the biggest class (10 rows, ~3 h in two nights) and the laptop timeouts.
2. QUARANTINE.txt: test_foot_stance until owner decision 19.
3. remote.py LOCAL_ONLY: test_pixfmt, test_post_ao_bands (picture tests; 3 laptop failures, all pass on the PC).
4. After 08:00, game runs on main: saves_poison_dinner x3, bino_distance x1, subtitle_hold x1 on the laptop.
5. Watch: options_pointer, wheel_items. A third failure -> wheel_items RUN_ALONE = True; options_pointer to the flake card.
6. history.jsonl: also record the failure's first line (the reason). Today it lives only in failed/<test>.txt, which keeps
   just the latest failure, so most 12-21 reasons in this audit had to come from the nightly summary. One field in
   run_all's ledger write.
