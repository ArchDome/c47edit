# Known-fail triage, 2026-12-19 / 20 (helper, branch worktree-agent-add8682c81c038330)

Goal: no test is a "known fail" without a written cause. 22 tests were on the playtest build's list. Each was run alone
(`C47_LOW_PRIO=1 C47_REMOTE=0`, hidden desktop, no real input, the hitman gate before every run), cause read from the
failing check, then classed: A = test bug (fixed here), B = real mod bug (written up; one obvious mod fix made for
test_cinematic_cursor), C = environment.

Build used: this worktree after `build_mod.py` + `build_plugins.py` (c47load link failure expected) + `lint_plugins.py` clean.

**Disclosure:** `test_filter_all`, `test_stencil` and `test_alpha_coverage` start the game through `gfx_common.start_early`,
which uses `sound=True` (ASI loader). I ran them (1, 1 and 3 runs) before noticing; the harness mutes the game's own audio
session (test_mute_audio), so nothing should have been audible, but a short blip before the muter attaches is possible. I
did not run them again after that. They are class C "sound check pending" where they still fail.

## Table

| test | class | cause | evidence | status after this work | PASS counts (before fix -> after) |
|---|---|---|---|---|---|
| test_camera_keys | A (already fixed on main: headless warm-up) | none now; was c47menu's wall-clock setup (FIXES 029 triage) | all 7 checks ok | PASS: off the list | 2/2 |
| test_checkpoint | none | passes alone (was load-sensitive in the ship batch) | F5/F9 4 cm, health kept | off the list | 3/3 |
| test_controller_menus | A | `Pad.tap` held the fake pad for a fixed 3 steps + sleeps, then waited for the plugin's action: on a slow PC the hold outlived the 400 ms repeat delay and sent a 4th D-pad Right (pointer 589 instead of 497, Options not opened). Same mistake as test_native_keys. | run 3: "pointer after D-pad Right x3 (589, 410), A opened Options False" | FIXED: one step, wait for the plugin's action, 2 more steps, release | 2/3 -> 4/4 |
| test_filter_all | none (RUN_ALONE) | passes alone (parallel load turned the camera) | mean diff 0.98, luminance 61 | off the list, **but 1 run only and sound=True: sound check pending** | 1/1 |
| test_first_launch | none | passes alone | 2/2 first launches ALIVE | off the list | 3/3 |
| test_foot_stance | B (WIP feature, off by default) | FootStance=1 (feet.rs) is parked: the engine re-places held feet on some frames, the held feet shimmer 0.4-16 cm over 10 frames; written up in tasks/notes/movement-020.md section 2 | "shaky stops" 16 stops, BAD stops none, FAIL | stays known: feature off in the shipped ini | 0/1 |
| test_fov | none | passes alone | 8 checks ok | off the list | 3/3 |
| test_fp_always_aim | A | guard idle-turn spread: the two runs' guard warning times differ 0.1-1.5 s run to run (4.9 vs 5.0, 5.5 vs 5.0, 4.9 vs 6.4); the test allowed 1.0 s. Same cause as test_suspicion's limit. | warning/alarm "4.90 vs 6.40" | FIXED: 2.0 s | 2/3 -> 3/3 |
| test_garrote_camera | B | after the strangle 47 turns to face the camera but ends 24.8 deg past it (47 turned -101.6, camera -76.8); frame-exact lockstep, so it is the mod, not timing. The camera hold, 171-frame strangle and drag all pass. FIXES (garrote section) expected -76.8 = camera; 47's drag pick-up probably adds a turn. | "at the end 47 turned -101.6 deg vs the camera's -76.8 (off by 24.8)" | stays known; not looked into (backburner end turn) | 0/1 |
| test_guard_patch_stack | A | `c47mesh.uv2_overruns` was a pure-python O(n^2) pair loop: C4_1's patch_level alone took > 25 min (killed by timeout twice, 1198 s CPU), so the 13-level test never fit run_all's 900 s | faulthandler dump: `c47mesh.py uv2_overruns` called from `c47_transplant.py:187` | FIXED: numpy masks (same messages, same order; C4_1 139 s, whole test 637 s at Idle priority) + RUN_ALL_SPLIT (one job per level, own output folder). Also speeds up build_mod | 0/2 (timeout) -> 1/1 (all 13 levels) |
| test_lean_wall_shot | B (not resolved) | lean gate never refuses: "gate reads 126, refusals 0" although the setup's own `c47menu_lean_ray` finds the wall 156 cm away and the step-out shots are fired. Known since 12/05 (commit 7ca4e12, first-person camera change). Not found in 20 min; suspects: the gate's ray (`lean_gate`, +0x8ec + 120 cm, side row picked from the camera's right row) vs the test's chest-height ray, or the camera row age check. | log: refusals +0, 47's shots 6, G dead False | stays known | 0/1 |
| test_playthrough_messy | B (saves lane) | game-side checks after F9: world items change count across a load (C1_2 Uzi 4 -> 1, C1_4 AK47 26 -> 27, R93 3 -> 2 five times, C5_1 HKMP5 15 -> 16), C1_4 step 13 "47 is gone from the object table during a kill", C5_1 step 21: a load left 47 6210 cm from the saved spot with the inventory lost and the dead alive again. No test errors (0). Per-level jobs finish in 7-9 min, so the old "30-min timeout" cause is gone. | tools/test-results/soak/seed47_C1_2 / _C1_4 / _C5_1 summary.txt | stays known; hand to the saves lane | 0/3 levels |
| test_saves_respawn | B (flaky) | after dying and Enter the respawn stalls on the failed-mission laptop ("Pop Scene, Push C1_2_Laptop", no "Prescene push C1_HongKong" for 80 s game time, "load phase 2"), so 47 never appears. Passes the other times. | 2 of 6 runs; log "the test stopped early: 47 not found" | stays known (flaky 4/6); a real respawn hang candidate, saves lane | 4/6 |
| test_stencil | C (sound check pending) + probably A | only the `vol_d4` run fails: 0.83 % of pixels brighter than the plain run (limit 0.5 %). The difference image shows 47's own head / shoulders shifted: that run's 47 stands in a slightly different idle pose than the plain run's (4 silhouette segments instead of 5), not a brightening volume. d5-d7 equal plain to 0.03 %. Fix idea: judge brightening outside 47's silhouette or compare to a second plain frame. | brighter px 0.829 % (7638 px) | stays known until re-run with sound allowed | 0/1 |
| test_street_civilians | B (WIP feature, `street_civilians = no`) | civilians exist and walk at 96-136 cm/s but jump 477-825 cm in one second and civilian 4 strays up to 1398 cm off its route (the old route-snapping problem the test describes). | "biggest 1 s step 552 / 825 / 694 / 477 cm" | stays known: feature off in features.ini | 0/1 |
| test_subtitle_clear | none | passes alone | line shown, down after the kill | off the list | 3/3 |
| test_strafe_pose | B | strafe RIGHT (RR_Walk_Strafe_Right_Mir) pops: mean joint error 11.8 cm (max 5), worst ankle step 27 cm (max 16); strafe left ok. tasks/notes/walk-compare.md 4b: slot data clean, no mirror-phase shift keeps both pace and pose | numbers in the log | stays known | 0/1 |
| test_crouch_pose | B | all 6 crouch directions: mean joint error 12-18 cm (max 8), legs 1.4-1.8 x the clip cycle; the Contracts clip is a half-kneel our foot IK pins (walk-compare.md 4c, CrouchSteps off by default); hips are fine | log | stays known | 0/1 |
| test_hitman_oneliners | A (partly) | 47's line fires only when a guard's AttackTarget picks 47 (the dinner fight picks targets at random): it came at 50-62 s in most runs, at 125 and 136 s in two, and never in 150 s in one. The test read only 90 s. | quips lists per run | window raised to 150 s; still ~1 in 5 runs sees no attack at all, so stays known unless the test forces a guard to target 47 | 4/7 (90 s) -> 4/5 (150 s) |
| test_alpha_coverage | C (sound check pending) + unexplained flake | identical runs differ: A2C polygons 80993 / 0 / 14398, whole-frame median pair change off 7412-29019, on 36279-147. One run failed "no new noise", the others "a2c drew" / "on <= half of off". I tried game-frame waits instead of wall-clock waits: no better (reverted). Cause not found. | 3 logs | stays known | 0/3 |
| test_cinematic_cursor | B (real mod bug, fixed, one small change) | `cursor_aim.rs` `CA_TBL` maps a projectile's address to its redirected direction and is never cleared: when the engine recycles a projectile object for the next click, the new bullet gets the OLD shot's direction and no redirect is counted ("shots redirected 1 / 1 / 0", bullet == previous bullet). The player would see a shot go to the previous target now and then. Fix: a table hit whose projectile is not launched yet (`+0xcc == 0`) is a new shot: forget the entry. | 5/10 before; same failure signature every time | FIXED in plugins/c47menu/src/cursor_aim.rs (7 lines) | 5/10 -> 10/10 (6 with two test tweaks, then 4 with the original test) |
| test_water_walls | A (river) + B (sea) | river: the 6 s + 2 s walk ended on dry land; the walk now continues until dead, max 30 s (river PASS 3/3, garden 3/3). Sea: 47 wades down to y -691 and stands on a floor there, alive, never drowns (the level has a sea bed at about -690, the notes said there is none; the old PASS was the inverted-47 artefact) | "C1_4 sea: bank -31, lowest -694, end -691, alive True, drowned x0" | partly FIXED; sea stays failing, so the test stays known | river 0/1 -> 3/3, sea 0/3 |

## Proposed known-fail list (12, was 22)

test_foot_stance, test_playthrough_messy,
test_street_civilians, test_strafe_pose, test_crouch_pose, test_hitman_oneliners
(residual 1-in-5), and the two sound-pending graphics tests test_stencil, test_alpha_coverage.
That is 12 names; test_hitman_oneliners could come off if the test is made to force an attack on 47.

Off the list (passing, or fixed here): test_camera_keys, test_checkpoint, test_controller_menus, test_filter_all (1 run,
sound=True, re-check), test_first_launch, test_fov, test_fp_always_aim, test_guard_patch_stack, test_subtitle_clear,
test_cinematic_cursor.

Every test on the proposed list has a cause written above. The unresolved ones (lean_wall_shot, alpha_coverage, the
saves_respawn stall, the garrote end turn) say what was tried.

## Other notes

- Tests that only pass alone (RUN_ALONE) did pass alone here; the ship-batch failures noted in FIXES (cinematic_cursor
  "passes alone") were not load at all: it is the recycled-projectile bug, ~50 % per run.
- Memory: the C4 patch_level jobs reach 2.5 GB each; RUN_ALL_SPLIT lets run_all start up to 4 at once.

## 2026-12-20 follow-up (coordinator)
- test_garrote_camera: FIXED in the mod (d7049f7): the engine turns 47's body with the mouse during the strangle further than
  the camera; the 22 deg left sat in HeadFollow's dead zone. Strangle end starts the body catch-up. PASS (2.6 deg off).
- test_lean_wall_shot: the GATE was right, the TEST set-up was wrong: its spots had the wall end before the gate's side ray
  (lean into open space past the wall's end; even stock step-out shots never reached G). The set-up now needs the side ray
  to meet the wall. PASS (refusals +101 on the wall side). New exports c47menu_lean_why (gate exits) and c47menu_lean_last.
- test_saves_respawn: FIXED by the saves merge 67eb76f (lost OK click re-clicked): 7/7 on the branch + 1/1 on main.
- test_water_walls: FIXED (f49ed8c): C1_4's OceanWater sheet (NoWalk 1) held 47 at the water line; NoWalk 0 -> he sinks and drowns. PASS garden/sea/river on main.
- List is now 8.
